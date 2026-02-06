from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_password_hash
from app.models.base import Base
from app.models.entities import Admin, Profile
from app.services.profiles_seed import PRESET_PROFILES
from app.services.rbac import ensure_rbac_seed


def init_db(engine) -> None:
    Base.metadata.create_all(bind=engine)
    settings = get_settings()
    db = Session(bind=engine)
    try:
        admin = db.scalar(select(Admin).where(Admin.username == settings.admin_username))
        if not admin:
            db.add(
                Admin(
                    username=settings.admin_username,
                    password_hash=get_password_hash(settings.admin_password),
                    totp_secret=settings.admin_totp_secret,
                )
            )

        existing_profiles = set(db.scalars(select(Profile.preset_key)).all())
        for profile in PRESET_PROFILES:
            if profile["preset_key"] not in existing_profiles:
                db.add(Profile(**profile))

        ensure_rbac_seed(db, settings.admin_username)
        db.commit()
    finally:
        db.close()

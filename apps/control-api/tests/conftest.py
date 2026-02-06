from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.security import get_password_hash
from app.db.init_db import init_db
from app.main import app
from app.models.base import Base
from app.models.entities import Admin, Profile
from app.services.rbac import ensure_rbac_seed

TEST_DATABASE_URL = "sqlite:///./test_control_api.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture(scope="session", autouse=True)
def prepare_db() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    db.add(Admin(username="admin", password_hash=get_password_hash("admin123"), totp_secret=None))
    db.add(
        Profile(
            name="VLESS TCP Reality",
            core_type="xray",
            protocol="vless",
            preset_key="vless-tcp-reality",
            capabilities={"transport": ["tcp"], "tls": ["reality"]},
            template={"flow": "xtls-rprx-vision"},
        )
    )
    db.add(
        Profile(
            name="WireGuard",
            core_type="singbox",
            protocol="wireguard",
            preset_key="wireguard-default",
            capabilities={"transport": ["udp"], "tls": ["none"]},
            template={"mtu": 1420},
        )
    )
    ensure_rbac_seed(db, "admin")
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

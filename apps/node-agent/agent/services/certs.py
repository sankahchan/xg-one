from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from agent.core.config import get_settings

_CERT_FILENAME = "agent-cert.pem"
_KEY_FILENAME = "agent-key.pem"


def _store_dir() -> Path:
    settings = get_settings()
    path = Path(settings.cert_store_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _cert_path() -> Path:
    return _store_dir() / _CERT_FILENAME


def _key_path() -> Path:
    return _store_dir() / _KEY_FILENAME


def _serialize_certificate(cert: x509.Certificate) -> str:
    return cert.public_bytes(serialization.Encoding.PEM).decode()


def _fingerprint(cert: x509.Certificate) -> str:
    return cert.fingerprint(hashes.SHA256()).hex()


def _to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _certificate_info(cert: x509.Certificate) -> dict:
    if hasattr(cert, "not_valid_before_utc"):
        not_before = cert.not_valid_before_utc
    else:
        not_before = cert.not_valid_before

    if hasattr(cert, "not_valid_after_utc"):
        not_after = cert.not_valid_after_utc
    else:
        not_after = cert.not_valid_after
    return {
        "fingerprint": _fingerprint(cert),
        "serial": str(cert.serial_number),
        "not_before": _to_utc(not_before),
        "not_after": _to_utc(not_after),
        "certificate_pem": _serialize_certificate(cert),
    }


def _load_certificate() -> x509.Certificate:
    return x509.load_pem_x509_certificate(_cert_path().read_bytes())


def _write_material(key: ec.EllipticCurvePrivateKey, cert: x509.Certificate) -> None:
    _key_path().write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    _cert_path().write_bytes(cert.public_bytes(serialization.Encoding.PEM))


def _generate_certificate(validity_days: int) -> dict:
    settings = get_settings()
    key = ec.generate_private_key(ec.SECP256R1())
    now = datetime.now(UTC)
    subject = x509.Name(
        [
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "XG-One"),
            x509.NameAttribute(NameOID.COMMON_NAME, settings.cert_common_name),
        ]
    )

    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=validity_days))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(private_key=key, algorithm=hashes.SHA256())
    )

    _write_material(key, certificate)
    return _certificate_info(certificate)


def ensure_certificate() -> dict:
    cert_file = _cert_path()
    key_file = _key_path()
    if cert_file.exists() and key_file.exists():
        return _certificate_info(_load_certificate())
    return _generate_certificate(get_settings().cert_validity_days)


def get_certificate_info() -> dict:
    return ensure_certificate()


def rotate_certificate(validity_days: int | None = None) -> dict:
    days = validity_days or get_settings().cert_validity_days
    return _generate_certificate(days)

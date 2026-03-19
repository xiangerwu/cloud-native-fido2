import base64
import hashlib
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

# 加入 shared 目錄以便匯入設定
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from shared.config import (  # noqa: E402
    JWT_DEFAULT_LOGIN_LEVEL,
    JWT_DEFAULT_ROLE,
    JWT_EXPIRATION_MINUTES,
    JWT_ISSUER,
    ORIGIN,
    SSL_CERT_COMMON_NAME,
    SSL_CRT_PATH,
    SSL_KEY_PATH,
)

AUDIENCE = os.getenv("JWT_AUDIENCE", "fido2-microservices")
ALGORITHM = "RS256"


# 函式名稱: _b64url_uint
# 作用: 將整數轉為 Base64URL（無填充）字串。
# 參數: value (int) - 函式輸入參數
# 回傳: str

def _b64url_uint(value: int) -> str:
    size = (value.bit_length() + 7) // 8
    raw = value.to_bytes(size, "big")
    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


# 函式名稱: _ensure_rsa_material
# 作用: 確認 RSA 金鑰與憑證存在，缺少時自動產生。
# 參數: 無
# 回傳: None

def _ensure_rsa_material() -> None:
    key_path = Path(SSL_KEY_PATH)
    cert_path = Path(SSL_CRT_PATH)

    if key_path.exists() and cert_path.exists():
        return

    key_path.parent.mkdir(parents=True, exist_ok=True)
    cert_path.parent.mkdir(parents=True, exist_ok=True)

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    private_key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    key_path.write_bytes(private_key_pem)

    subject = issuer = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, SSL_CERT_COMMON_NAME)]
    )
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=3650))
        .sign(private_key, hashes.SHA256())
    )
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))


# 函式名稱: _load_private_key_pem
# 作用: 載入私鑰 PEM 內容供簽章使用。
# 參數: 無
# 回傳: bytes

def _load_private_key_pem() -> bytes:
    _ensure_rsa_material()
    return Path(SSL_KEY_PATH).read_bytes()


# 函式名稱: _load_public_key_pem
# 作用: 載入公鑰 PEM 內容供驗章使用。
# 參數: 無
# 回傳: bytes

def _load_public_key_pem() -> bytes:
    _ensure_rsa_material()
    cert = x509.load_pem_x509_certificate(Path(SSL_CRT_PATH).read_bytes())
    return cert.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )


# 函式名稱: _get_current_kid
# 作用: 建立並簽發 JWT Token。
# 參數: 無
# 回傳: str

def _get_current_kid() -> str:
    _ensure_rsa_material()
    cert_bytes = Path(SSL_CRT_PATH).read_bytes()
    return (
        base64.urlsafe_b64encode(hashlib.sha256(cert_bytes).digest())
        .decode("utf-8")
        .rstrip("=")
    )


# 函式名稱: generate_token
# 作用: 建立並簽發 JWT Token。
# 參數: username (str) - 函式輸入參數
#      source (str | None) - 函式輸入參數
#      destination (str | None) - 函式輸入參數
#      role (str | None) - 函式輸入參數
#      login_level (int | None) - 函式輸入參數
#      aaguid (str | None) - 函式輸入參數
#      sign_count (int | None) - 函式輸入參數
#      expires_minutes (int | None) - 函式輸入參數
# 回傳: str
# 函式名稱: generate_token
# 作用: 建立並簽發 JWT Token。
# 參數: username/source/destination/role/login_level/aaguid/sign_count/expires_minutes
# 回傳: str

def generate_token(
    username: str,
    source: str | None = None,
    destination: str | None = None,
    role: str | None = None,
    login_level: int | None = None,
    aaguid: str | None = None,
    sign_count: int | None = None,
    expires_minutes: int | None = None,
) -> str:
    now = int(time.time())
    ttl_minutes = expires_minutes or JWT_EXPIRATION_MINUTES
    exp = now + (ttl_minutes * 60)

    payload = {
        "sub": username,
        "role": role or JWT_DEFAULT_ROLE,
        "iat": now,
        "exp": exp,
        "src": source or ORIGIN,
        "aud": destination or AUDIENCE,
        "iss": JWT_ISSUER,
        "login_level": login_level if login_level is not None else JWT_DEFAULT_LOGIN_LEVEL,
    }

    if aaguid:
        payload["aaguid"] = aaguid
    if sign_count is not None:
        payload["signCount"] = sign_count

    private_key_pem = _load_private_key_pem()
    return jwt.encode(
        payload,
        private_key_pem,
        algorithm=ALGORITHM,
        headers={"kid": _get_current_kid()},
    )


# 函式名稱: generate_demo_token
# 作用: 驗證 JWT 並解析 payload。
# 參數: username (str) - 函式輸入參數
# 回傳: str

def generate_demo_token(username: str) -> str:
    """舊名稱相容：產生 access token。"""
    return generate_token(username=username)


# 函式名稱: verify_token
# 作用: 驗證 JWT 並解析 payload。
# 參數: token (str) - 函式輸入參數
#      verify_aud (bool) - 函式輸入參數
# 回傳: dict | None

def verify_token(token: str, verify_aud: bool = False) -> dict | None:
    try:
        public_key_pem = _load_public_key_pem()
        return jwt.decode(
            token,
            public_key_pem,
            algorithms=[ALGORITHM],
            options={"verify_aud": verify_aud},
            audience=AUDIENCE if verify_aud else None,
        )
    except jwt.InvalidTokenError:
        return None


# 函式名稱: decode_token_without_verification
# 作用: 驗證 JWT 並解析 payload。
# 參數: token (str) - 函式輸入參數
# 回傳: dict | None

def decode_token_without_verification(token: str) -> dict | None:
    try:
        return jwt.decode(token, options={"verify_signature": False})
    except Exception:
        return None


# 函式名稱: get_jwks
# 作用: 取得JWKS。
# 參數: 無
# 回傳: dict

def get_jwks() -> dict:
    _ensure_rsa_material()
    cert = x509.load_pem_x509_certificate(Path(SSL_CRT_PATH).read_bytes())
    public_key = cert.public_key().public_numbers()

    return {
        "keys": [
            {
                "kty": "RSA",
                "use": "sig",
                "alg": ALGORITHM,
                "kid": _get_current_kid(),
                "n": _b64url_uint(public_key.n),
                "e": _b64url_uint(public_key.e),
            }
        ]
    }


# 函式名稱: get_demo_jwks
# 作用: 取得JWKS。
# 參數: 無
# 回傳: dict

def get_demo_jwks() -> dict:
    """舊名稱相容：取得 JWKS。"""
    return get_jwks()

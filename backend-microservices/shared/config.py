"""
共享設定模組
所有微服務都可以匯入這些設定
"""

import html
import os

_SHARED_DIR = os.path.dirname(os.path.abspath(__file__))
_BACKEND_ROOT = os.path.dirname(_SHARED_DIR)
_PROJECT_ROOT = os.path.dirname(_BACKEND_ROOT)


# 函式名稱: _get_bool_env
# 作用: 讀取布林型環境變數並回傳結果。
# 參數: name (str) - 函式輸入參數
#      default (bool) - 函式輸入參數
# 回傳: bool

def _get_bool_env(name: str, default: bool = False) -> bool:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


# 函式名稱: _parse_origins
# 作用: 解析來源字串為可用的 origin 清單。
# 參數: raw_value (str | None) - 函式輸入參數
#      fallback (str) - 函式輸入參數
# 回傳: list[str]

def _parse_origins(raw_value: str | None, fallback: str) -> list[str]:
    value = (raw_value or fallback).strip()
    if not value:
        return [fallback]

    parts = [item.strip().rstrip("/") for item in value.split(",") if item.strip()]
    return parts or [fallback]


# 函式名稱: _default_ssl_path
# 作用: 組合 SSL 檔案預設路徑。
# 參數: filename (str) - 函式輸入參數
# 回傳: str

def _default_ssl_path(filename: str) -> str:
    candidates = [
        os.path.join(_PROJECT_ROOT, "SSL", filename),
        os.path.join(_BACKEND_ROOT, "token-service", "ssl", filename),
        os.path.join("ssl", filename),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return candidates[0]


# ========== FIDO2 / RP 設定 ==========
RP_ID = os.getenv("RP_ID", "localhost")
RP_NAME = os.getenv("RP_NAME", "Microservice FIDO2")
ORIGIN = os.getenv("ORIGIN", "http://localhost:5500,http://localhost:5000,http://localhost:5003").split(",")[0].strip().rstrip("/")
ALLOWED_ORIGINS = _parse_origins(
    os.getenv("ORIGIN"),
    fallback="http://localhost:5500,http://localhost:5000,http://localhost:5003",
)

# ========== 服務 URLs ==========
IDENTITY_SERVICE_URL = os.getenv("IDENTITY_SERVICE_URL", "http://localhost:5001")
WEBAUTHN_SERVICE_URL = os.getenv("WEBAUTHN_SERVICE_URL", "http://localhost:5002")
TOKEN_SERVICE_URL = os.getenv("TOKEN_SERVICE_URL", "http://localhost:5003")
LDAP_SERVICE_URL = os.getenv("LDAP_SERVICE_URL", "http://localhost:5004")

# ========== JWT 設定 ==========
JWT_SECRET = os.getenv("JWT_SECRET", "demo-token-service-secret-change-in-production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "RS256")
JWT_EXPIRATION_MINUTES = int(os.getenv("JWT_EXPIRATION_MINUTES", "60"))
JWT_ISSUER = os.getenv("JWT_ISSUER", ORIGIN)
JWT_DEFAULT_ROLE = os.getenv("JWT_DEFAULT_ROLE", "user")
JWT_DEFAULT_LOGIN_LEVEL = int(os.getenv("JWT_DEFAULT_LOGIN_LEVEL", "1"))

# ========== SSL/TLS 設定 ==========
SSL_KEY_PATH = os.getenv("SSL_KEY_PATH", _default_ssl_path("private.key"))
SSL_CRT_PATH = os.getenv("SSL_CRT_PATH", _default_ssl_path("certificate.crt"))
SSL_CERT_COMMON_NAME = os.getenv("SSL_CERT_COMMON_NAME", "localhost")

# ========== Cookie 設定 ==========
TOKEN_COOKIE_NAME = os.getenv("TOKEN_COOKIE_NAME", "fido2_token")
TOKEN_COOKIE_MAX_AGE = int(os.getenv("TOKEN_COOKIE_MAX_AGE", "3600"))
TOKEN_COOKIE_SECURE = _get_bool_env("TOKEN_COOKIE_SECURE", default=False)
TOKEN_COOKIE_SAMESITE = os.getenv("TOKEN_COOKIE_SAMESITE", "Lax")
TOKEN_COOKIE_PATH = os.getenv("TOKEN_COOKIE_PATH", "/")

# ========== 資料庫路徑 ==========
DB_PATH = os.getenv("DB_PATH", "Database/fido2_user.db")

# ========== 清除資料密碼設定 ==========
CLEAR_PASSWORD = os.getenv("CLEAR_PASSWORD", "1145141919810")

# ========== 通用工具函式 ==========


# 函式名稱: sanitize_username
# 作用: 轉為 HTML 安全格式使用者名稱。
# 參數: username (str) - 函式輸入參數
# 回傳: str

def sanitize_username(username: str) -> str:
    """清理使用者名稱，避免 HTML 注入"""
    return html.escape((username or "").strip())


# 函式名稱: unsanitize_username
# 作用: 還原 HTML 實體編碼使用者名稱。
# 參數: safe_username (str) - 函式輸入參數
# 回傳: str

def unsanitize_username(safe_username: str) -> str:
    """還原清理過的使用者名稱"""
    return html.unescape(safe_username or "")


# 函式名稱: is_origin_allowed
# 作用: 檢查目前來源是否在允許清單中。
# 參數: origin (str | None) - 函式輸入參數
# 回傳: bool

def is_origin_allowed(origin: str | None) -> bool:
    """檢查來源是否在允許清單內。"""
    if not origin:
        return False

    normalized_origin = origin.strip().rstrip("/")
    return "*" in ALLOWED_ORIGINS or normalized_origin in ALLOWED_ORIGINS

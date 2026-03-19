import base64
import json
import os
import sys

import requests
from fido2.server import Fido2Server
from fido2.webauthn import (
    AttestationObject,
    AttestedCredentialData,
    AuthenticationResponse,
    AuthenticatorData,
    CollectedClientData,
    PublicKeyCredentialRpEntity,
    PublicKeyCredentialUserEntity,
    ResidentKeyRequirement,
    UserVerificationRequirement,
    webauthn_json_mapping,
)

# 加入 shared 目錄到 path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from shared.config import (  # noqa: E402
    ALLOWED_ORIGINS,
    IDENTITY_SERVICE_URL,
    LDAP_SERVICE_URL,
    RP_ID,
    RP_NAME,
    TOKEN_SERVICE_URL,
    sanitize_username,
)

webauthn_json_mapping.enabled = True


# 函式名稱: build_fido2_server
# 作用: 建立 FIDO2 Server 並設定 RP 與來源驗證。
# 參數: 無
# 回傳: any

def build_fido2_server():
    rp = PublicKeyCredentialRpEntity(id=RP_ID, name=RP_NAME)

    # 函式名稱: verify_origin
    # 作用: 檢查請求來源是否在允許清單內。
    # 參數: origin (str) - 函式輸入參數
    # 回傳: bool

    def verify_origin(origin: str) -> bool:
        normalized_origin = (origin or "").strip().rstrip("/")
        if "*" in ALLOWED_ORIGINS:
            return True
        return normalized_origin in {item.rstrip("/") for item in ALLOWED_ORIGINS}

    return Fido2Server(rp, attestation="direct", verify_origin=verify_origin)


app_server = build_fido2_server()


# 函式名稱: _b64url_encode
# 作用: 將 bytes 轉為無 padding 的 Base64URL 字串。
# 參數: data (bytes) - 函式輸入參數
# 回傳: str

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


# 函式名稱: _b64_decode
# 作用: 將 Base64 或 Base64URL 字串解碼為 bytes。
# 參數: data (str) - 函式輸入參數
# 回傳: bytes

def _b64_decode(data: str) -> bytes:
    """
    解碼 base64 字串（同時支援標準 base64 與 base64url）。
    """
    if "+" in data or "/" in data:
        padding = "=" * (-len(data) % 4)
        return base64.b64decode(data + padding)

    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


# 函式名稱: encode_bytes_to_base64
# 作用: 遞迴轉換巢狀物件中的 bytes，讓資料可序列化為 JSON。
# 參數: obj (any) - 函式輸入參數
# 回傳: any

def encode_bytes_to_base64(obj):
    if isinstance(obj, bytes):
        return _b64url_encode(obj)
    if isinstance(obj, dict):
        return {k: encode_bytes_to_base64(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [encode_bytes_to_base64(v) for v in obj]
    if isinstance(obj, tuple):
        return [encode_bytes_to_base64(v) for v in obj]
    return obj


# 函式名稱: get_users_from_identity
# 作用: 從 identity-service 讀取全部使用者資料。
# 參數: 無
# 回傳: any

def get_users_from_identity():
    response = requests.get(f"{IDENTITY_SERVICE_URL}/internal/users", timeout=10)
    response.raise_for_status()
    return response.json()


# 函式名稱: get_user_from_identity
# 作用: 從 identity-service 讀取指定使用者資料。
# 參數: username (str) - 函式輸入參數
# 回傳: any

def get_user_from_identity(username: str):
    response = requests.get(
        f"{IDENTITY_SERVICE_URL}/internal/users/{username}",
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: get_credential_from_identity
# 作用: 從 identity-service 取得指定使用者的憑證資訊。
# 參數: username (str) - 函式輸入參數
# 回傳: any

def get_credential_from_identity(username: str):
    response = requests.get(
        f"{IDENTITY_SERVICE_URL}/internal/credentials/{username}", timeout=10
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: get_session_from_identity
# 作用: 從 identity-service 讀取使用者暫存 session。
# 參數: username (str) - 函式輸入參數
# 回傳: any

def get_session_from_identity(username: str):
    response = requests.get(
        f"{IDENTITY_SERVICE_URL}/internal/sessions/{username}", timeout=10
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: save_session_to_identity
# 作用: 將 WebAuthn 狀態寫入 identity-service 的 session 儲存區。
# 參數: username (str) - 函式輸入參數
#      session_value (str) - 函式輸入參數
# 回傳: any

def save_session_to_identity(username: str, session_value: str):
    response = requests.post(
        f"{IDENTITY_SERVICE_URL}/internal/sessions",
        json={"username": username, "session": session_value},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: delete_session_from_identity
# 作用: 刪除 identity-service 中指定使用者的 session。
# 參數: username (str) - 函式輸入參數
# 回傳: any

def delete_session_from_identity(username: str):
    response = requests.delete(
        f"{IDENTITY_SERVICE_URL}/internal/sessions/{username}",
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: save_credential_to_identity
# 作用: 將註冊完成的 WebAuthn 憑證寫入 identity-service。
# 參數: username (str) - 函式輸入參數
#      credential_value (str) - 函式輸入參數
#      level (int | None) - 函式輸入參數
# 回傳: any

def save_credential_to_identity(
    username: str,
    credential_value: str,
    level: int | None = None,
):
    payload = {"username": username, "credential": credential_value}
    if level is not None:
        payload["level"] = int(level)

    response = requests.post(
        f"{IDENTITY_SERVICE_URL}/internal/credentials",
        json=payload,
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: delete_user_from_identity
# 作用: 刪除 identity-service 中指定使用者資料。
# 參數: username (str) - 函式輸入參數
# 回傳: any

def delete_user_from_identity(username: str):
    response = requests.delete(
        f"{IDENTITY_SERVICE_URL}/internal/users/{username}",
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: get_login_logs_from_identity
# 作用: 從 identity-service 讀取指定使用者登入紀錄。
# 參數: username (str) - 函式輸入參數
# 回傳: any

def get_login_logs_from_identity(username: str):
    response = requests.get(
        f"{IDENTITY_SERVICE_URL}/internal/login-logs/{username}", timeout=10
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: save_login_log_to_identity
# 作用: 將登入成功事件寫入 identity-service 的登入紀錄表。
# 參數: username (str) - 函式輸入參數
#      authenticator (str) - 函式輸入參數
#      ip (str) - 函式輸入參數
#      os_name (str) - 函式輸入參數
#      device (str) - 函式輸入參數
#      browser (str) - 函式輸入參數
#      login_status (int) - 函式輸入參數
# 回傳: any

def save_login_log_to_identity(
    username: str,
    authenticator: str,
    ip: str,
    os_name: str,
    device: str,
    browser: str,
    login_status: int = 1,
):
    response = requests.post(
        f"{IDENTITY_SERVICE_URL}/internal/login-logs",
        json={
            "username": username,
            "authenticator": authenticator,
            "ip": ip,
            "os": os_name,
            "device": device,
            "browser": browser,
            "login_status": login_status,
        },
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: _is_exists_error_text
# 作用: 判斷錯誤內容是否屬於「資料已存在」情境。
# 參數: text (str) - 函式輸入參數
# 回傳: bool

def _is_exists_error_text(text: str) -> bool:
    normalized = (text or "").strip().lower()
    return (
        "already exists" in normalized
        or "user already exists" in normalized
        or "使用者已存在" in normalized
        or "已存在" in normalized
    )


# 函式名稱: sync_user_to_ldap
# 作用: 呼叫 ldap-service 建立使用者並同步登入等級。
# 參數: username (str) - 函式輸入參數
#      level (int) - 函式輸入參數
# 回傳: any

def sync_user_to_ldap(username: str, level: int = 1):
    ldap_base_url = (LDAP_SERVICE_URL or "").strip().rstrip("/")
    if not ldap_base_url:
        return {"message": "ldap sync skipped"}

    response = requests.post(
        f"{ldap_base_url}/ldap-api",
        json={"action": "create", "username": username, "level": level},
        timeout=10,
    )

    payload: dict = {}
    try:
        payload = response.json()
        if not isinstance(payload, dict):
            payload = {"result": payload}
    except ValueError:
        payload = {"error": response.text or "ldap service returned non-json"}

    if response.status_code == 200:
        return payload

    message_text = str(payload.get("error") or payload.get("message") or "").strip()
    if _is_exists_error_text(message_text):
        return {"message": "user already exists in ldap"}

    raise ValueError(message_text or f"ldap sync failed ({response.status_code})")


# 函式名稱: exchange_token_with_token_service
# 作用: 向 token-service 交換登入後可用的 JWT。
# 參數: username (str) - 函式輸入參數
#      source (str | None) - 函式輸入參數
#      destination (str | None) - 函式輸入參數
#      role (str) - 函式輸入參數
#      login_level (int) - 函式輸入參數
#      aaguid (str | None) - 函式輸入參數
#      sign_count (int | None) - 函式輸入參數
# 回傳: any

def exchange_token_with_token_service(
    username: str,
    source: str | None = None,
    destination: str | None = None,
    role: str = "user",
    login_level: int = 1,
    aaguid: str | None = None,
    sign_count: int | None = None,
):
    response = requests.post(
        f"{TOKEN_SERVICE_URL}/token/fido2/exchange",
        json={
            "username": username,
            "authenticated": True,
            "source": source,
            "dist": destination,
            "role": role,
            "login_level": login_level,
            "aaguid": aaguid,
            "signCount": sign_count,
        },
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


# 函式名稱: get_user_from_token_service
# 作用: 向 token-service 驗證 token 並取得使用者資訊。
# 參數: token (str) - 函式輸入參數
# 回傳: dict | None

def get_user_from_token_service(token: str) -> dict | None:
    if not token:
        return None

    try:
        response = requests.get(
            f"{TOKEN_SERVICE_URL}/oauth2/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
    except requests.RequestException:
        return None

    if response.status_code != 200:
        return None

    payload = response.json()
    if not isinstance(payload, dict):
        return None

    user = payload.get("user")
    if not isinstance(user, dict):
        return None

    return user


# 函式名稱: _extract_existing_usernames
# 作用: 從 API 回應中提取已存在的使用者名稱集合。
# 參數: users_payload (dict) - 函式輸入參數
# 回傳: set[str]

def _extract_existing_usernames(users_payload: dict) -> set[str]:
    usernames: set[str] = set()

    for item in users_payload.get("users", []):
        if isinstance(item, dict):
            name = item.get("username")
        elif isinstance(item, list) and len(item) > 1:
            name = item[1]
        else:
            name = None
        if name:
            usernames.add(str(name))

    for item in users_payload.get("rows", []):
        if isinstance(item, list) and len(item) > 1 and item[1]:
            usernames.add(str(item[1]))

    return usernames


# 函式名稱: normalize_login_logs
# 作用: 統一登入紀錄欄位格式，兼容舊版與新版欄位命名。
# 參數: log_payload (dict) - 函式輸入參數
# 回傳: list[dict]

def normalize_login_logs(log_payload: dict) -> list[dict]:
    normalized = []
    logs = log_payload.get("logs", [])

    if logs and isinstance(logs[0], dict):
        for log in logs:
            normalized.append(
                {
                    "username": log.get("username"),
                    "authenticator": log.get("authenticator"),
                    "ip": log.get("ip"),
                    "os": log.get("os"),
                    "device": log.get("device"),
                    "browser": log.get("browser"),
                    "loginTime": log.get("login_time"),
                    "loginStatus": log.get("login_status"),
                    "login_time": log.get("login_time"),
                    "login_status": log.get("login_status"),
                }
            )
        return normalized

    rows = log_payload.get("rows", logs)
    for row in rows:
        if not isinstance(row, list):
            continue
        normalized.append(
            {
                "username": row[1] if len(row) > 1 else None,
                "authenticator": row[2] if len(row) > 2 else None,
                "ip": row[3] if len(row) > 3 else None,
                "os": row[4] if len(row) > 4 else None,
                "device": row[5] if len(row) > 5 else None,
                "browser": row[6] if len(row) > 6 else None,
                "loginTime": row[7] if len(row) > 7 else None,
                "loginStatus": row[8] if len(row) > 8 else 0,
                "login_time": row[7] if len(row) > 7 else None,
                "login_status": row[8] if len(row) > 8 else 0,
            }
        )
    return normalized


# 函式名稱: _parse_user_agent
# 作用: 解析 user-agent 字串並回傳裝置與瀏覽器資訊。
# 參數: user_agent_string (str) - 函式輸入參數
# 回傳: dict

def _parse_user_agent(user_agent_string: str) -> dict:
    result = {"os": "Unknown", "device": "Unknown", "browser": "Unknown"}

    if not user_agent_string:
        return result

    ua = user_agent_string.lower()

    if "iphone" in ua:
        result["os"] = "iOS"
    elif "android" in ua:
        result["os"] = "Android"
    elif "windows" in ua:
        result["os"] = "Windows"
    elif "mac" in ua:
        result["os"] = "macOS"
    elif "linux" in ua:
        result["os"] = "Linux"

    if "mobile" in ua or "iphone" in ua or "android" in ua:
        result["device"] = "Mobile"
    elif "ipad" in ua or "tablet" in ua:
        result["device"] = "Tablet"
    else:
        result["device"] = "PC"

    if "edg/" in ua or "edge" in ua:
        result["browser"] = "Edge"
    elif "chrome" in ua:
        result["browser"] = "Chrome"
    elif "firefox" in ua:
        result["browser"] = "Firefox"
    elif "safari" in ua:
        result["browser"] = "Safari"

    return result


# 函式名稱: _log_authentication
# 作用: 整理登入事件資訊並寫入登入紀錄。
# 參數: username (str) - 函式輸入參數
#      authenticator_type (str) - 函式輸入參數
#      user_agent_string (str) - 函式輸入參數
#      remote_addr (str) - 函式輸入參數
#      cf_connecting_ip (str | None) - 函式輸入參數
#      login_status (int) - 函式輸入參數
# 回傳: any

def _log_authentication(
    username: str,
    authenticator_type: str,
    user_agent_string: str,
    remote_addr: str,
    cf_connecting_ip: str | None,
    login_status: int = 1,
):
    user_ip = cf_connecting_ip or remote_addr or "0.0.0.0"
    ua_info = _parse_user_agent(user_agent_string)
    save_login_log_to_identity(
        username=username,
        authenticator=authenticator_type,
        ip=user_ip,
        os_name=ua_info["os"],
        device=ua_info["device"],
        browser=ua_info["browser"],
        login_status=login_status,
    )


# 函式名稱: register_begin_with_fido2
# 作用: 產生註冊 challenge/options 並暫存 session 狀態。
# 參數: username (str) - 函式輸入參數
# 回傳: any

def register_begin_with_fido2(username: str):
    username = sanitize_username(username)
    if not username:
        raise ValueError("username is required")

    users_payload = get_users_from_identity()
    existing_usernames = _extract_existing_usernames(users_payload)
    if username in existing_usernames:
        raise ValueError("user already exists")

    user_id = os.urandom(16)
    options, state = app_server.register_begin(
        user=PublicKeyCredentialUserEntity(
            id=user_id,
            name=username,
            display_name=username,
        ),
        user_verification=UserVerificationRequirement.REQUIRED,
        resident_key_requirement=ResidentKeyRequirement.REQUIRED,
    )

    options_json = encode_bytes_to_base64(dict(options))
    save_session_to_identity(username, json.dumps(state))
    return options_json


# 函式名稱: register_finish_with_fido2
# 作用: 驗證註冊回應、儲存憑證並同步使用者到 LDAP。
# 參數: username (str) - 函式輸入參數
#      credential (dict) - 函式輸入參數
# 回傳: any

def register_finish_with_fido2(username: str, credential: dict):
    username = sanitize_username(username)
    if not username:
        raise ValueError("username is required")
    if not credential:
        raise ValueError("credential is required")

    session_data = get_session_from_identity(username)
    state = json.loads(session_data["session"])
    client_response = credential["response"]

    collected_client_data = CollectedClientData(
        _b64_decode(client_response["clientDataJSON"])
    )
    attestation_object = AttestationObject(
        _b64_decode(client_response["attestationObject"])
    )

    server_credential_data = app_server.register_complete(
        state=state,
        client_data=collected_client_data,
        attestation_object=attestation_object,
    )

    credential_b64 = _b64url_encode(bytes(server_credential_data))
    save_credential_to_identity(username, credential_b64, level=1)

    try:
        sync_user_to_ldap(username=username, level=1)
    except Exception as e:
        try:
            delete_user_from_identity(username)
        except Exception as rollback_error:
            print(f"Warning: failed to rollback identity user after ldap sync failure: {rollback_error}")
        raise ValueError(f"ldap sync failed: {e}")

    return server_credential_data


# 函式名稱: authentication_begin_with_fido2
# 作用: 產生登入 challenge/options 並暫存驗證狀態。
# 參數: username (str) - 函式輸入參數
# 回傳: any

def authentication_begin_with_fido2(username: str):
    username = sanitize_username(username)
    if not username:
        raise ValueError("username is required")

    credential_data = get_credential_from_identity(username)
    credential_value = credential_data.get("credential")
    if not credential_value:
        raise ValueError("credential not found")

    restored_server_credential_data = AuthenticatorData(_b64_decode(credential_value))
    attested_data = restored_server_credential_data.credential_data
    if attested_data is None:
        raise ValueError("credential_data missing")

    credentials = [
        AttestedCredentialData.create(
            aaguid=bytes(attested_data.aaguid),
            credential_id=attested_data.credential_id,
            public_key=attested_data.public_key,
        )
    ]

    options, state = app_server.authenticate_begin(
        credentials=credentials,
        user_verification=UserVerificationRequirement.REQUIRED,
    )

    options_json = encode_bytes_to_base64(dict(options))
    save_session_to_identity(username, json.dumps(state))
    return options_json


# 函式名稱: authentication_finish_with_fido2
# 作用: 驗證 assertion、寫入登入紀錄並交換登入 token。
# 參數: username (str) - 函式輸入參數
#      credential (dict) - 函式輸入參數
#      authenticator_type (str) - 函式輸入參數
#      user_agent_string (str) - 函式輸入參數
#      remote_addr (str) - 函式輸入參數
#      cf_connecting_ip (str | None) - 函式輸入參數
#      source (str | None) - 函式輸入參數
#      destination (str | None) - 函式輸入參數
#      role (str) - 函式輸入參數
#      login_level (int | None) - 函式輸入參數
# 回傳: any

def authentication_finish_with_fido2(
    username: str,
    credential: dict,
    authenticator_type: str = "unknown",
    user_agent_string: str = "",
    remote_addr: str = "0.0.0.0",
    cf_connecting_ip: str | None = None,
    source: str | None = None,
    destination: str | None = None,
    role: str = "user",
    login_level: int | None = None,
):
    username = sanitize_username(username)
    if not username:
        raise ValueError("username is required")
    if not credential:
        raise ValueError("credential is required")

    credential_data = get_credential_from_identity(username)
    credential_value = credential_data.get("credential")
    if not credential_value:
        raise ValueError("credential not found")

    restored_server_credential_data = AuthenticatorData(_b64_decode(credential_value))
    attested_data = restored_server_credential_data.credential_data
    if attested_data is None:
        raise ValueError("credential_data missing")

    server_credentials = [
        AttestedCredentialData.create(
            aaguid=bytes(attested_data.aaguid),
            credential_id=attested_data.credential_id,
            public_key=attested_data.public_key,
        )
    ]

    client_response = credential["response"]
    authenticator_data_b64 = client_response.get("authenticatorData")
    client_data_json_b64 = client_response.get("clientDataJSON")
    signature_b64 = client_response.get("signature")

    if not authenticator_data_b64 or not client_data_json_b64 or not signature_b64:
        raise ValueError("invalid credential.response payload")

    parsed_auth_data = AuthenticatorData(_b64_decode(authenticator_data_b64))
    raw_id = credential.get("rawId") or credential.get("id")
    if not raw_id:
        raise ValueError("rawId is required")

    auth_response_payload = {
        "id": raw_id,
        "type": credential.get("type", "public-key"),
        "response": {
            "clientDataJSON": client_data_json_b64,
            "authenticatorData": authenticator_data_b64,
            "signature": signature_b64,
        },
        "clientExtensionResults": credential.get("clientExtensionResults") or {},
    }
    if credential.get("authenticatorAttachment"):
        auth_response_payload["authenticatorAttachment"] = credential[
            "authenticatorAttachment"
        ]
    if client_response.get("userHandle"):
        auth_response_payload["response"]["userHandle"] = client_response["userHandle"]

    client_response_obj = AuthenticationResponse.from_dict(auth_response_payload)

    session_data = get_session_from_identity(username)
    user_session = json.loads(session_data["session"])
    if not user_session:
        raise ValueError("session not found")

    auth_result = app_server.authenticate_complete(
        state=user_session,
        credentials=server_credentials,
        response=client_response_obj,
    )

    if not auth_result:
        try:
            _log_authentication(
                username=username,
                authenticator_type=authenticator_type,
                user_agent_string=user_agent_string,
                remote_addr=remote_addr,
                cf_connecting_ip=cf_connecting_ip,
                login_status=0,
            )
        except Exception:
            pass
        raise ValueError("authentication failed")

    try:
        _log_authentication(
            username=username,
            authenticator_type=authenticator_type,
            user_agent_string=user_agent_string,
            remote_addr=remote_addr,
            cf_connecting_ip=cf_connecting_ip,
            login_status=1,
        )
    except Exception as e:
        print(f"Warning: failed to save login log: {e}")

    try:
        delete_session_from_identity(username)
    except Exception as e:
        print(f"Warning: failed to delete session: {e}")

    effective_login_level = login_level
    if effective_login_level is None:
        try:
            user_payload = get_user_from_identity(username)
            user_obj = user_payload.get("user") if isinstance(user_payload, dict) else {}
            db_level = user_obj.get("level") if isinstance(user_obj, dict) else None
            if db_level is not None:
                effective_login_level = int(db_level)
        except Exception:
            effective_login_level = None

    if effective_login_level is None:
        effective_login_level = 1

    token_data = exchange_token_with_token_service(
        username=username,
        source=source,
        destination=destination,
        role=role,
        login_level=effective_login_level,
        aaguid=attested_data.aaguid.hex(),
        sign_count=parsed_auth_data.counter,
    )

    sign_count = parsed_auth_data.counter
    return {
        "sign_count": sign_count,
        "signCount": sign_count,
        "token_type": token_data.get("token_type"),
        "access_token": token_data.get("access_token"),
        "token": token_data.get("access_token"),
        "login_level": effective_login_level,
    }

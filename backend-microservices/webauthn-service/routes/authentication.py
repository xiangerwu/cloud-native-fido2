import os
import sys

from flask import Blueprint, make_response, request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from shared.config import (  # noqa: E402
    TOKEN_COOKIE_MAX_AGE,
    TOKEN_COOKIE_NAME,
    TOKEN_COOKIE_PATH,
    TOKEN_COOKIE_SAMESITE,
    TOKEN_COOKIE_SECURE,
)
from services.fido_service import (  # noqa: E402
    authentication_begin_with_fido2,
    authentication_finish_with_fido2,
    get_user_from_token_service,
    get_login_logs_from_identity,
    normalize_login_logs,
)

authentication_bp = Blueprint("authentication", __name__)


# 函式名稱: _set_token_cookie
# 作用: 設定登入 Cookie 參數並寫入回應。
# 參數: response (any) - 函式輸入參數
#      token (str) - 函式輸入參數
#      max_age (int) - 函式輸入參數
# 回傳: any

def _set_token_cookie(response, token: str, max_age: int = TOKEN_COOKIE_MAX_AGE):
    response.set_cookie(
        key=TOKEN_COOKIE_NAME,
        value=token,
        max_age=max_age,
        secure=TOKEN_COOKIE_SECURE,
        samesite=TOKEN_COOKIE_SAMESITE,
        path=TOKEN_COOKIE_PATH,
    )
    return response


# 函式名稱: _extract_token_from_request
# 作用: 從 header 或 cookie 提取登入 token。
# 參數: 無
# 回傳: str | None

def _extract_token_from_request() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return request.cookies.get(TOKEN_COOKIE_NAME)


# 函式名稱: _do_authentication_begin
# 作用: 處理登入 begin 並回傳 WebAuthn options。
# 參數: 無
# 回傳: any

def _do_authentication_begin():
    data = request.get_json(silent=True) or {}
    username = data.get("username")

    try:
        options_json = authentication_begin_with_fido2(username)
        return options_json, 200
    except ValueError as e:
        return {"error": str(e)}, 400
    except Exception as e:
        return {"error": str(e)}, 500


# 函式名稱: _do_authentication_finish
# 作用: 處理登入 finish 並回傳驗證結果。
# 參數: 無
# 回傳: any

def _do_authentication_finish():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    credential = data.get("credential")

    authenticator_type = credential.get("type", "unknown") if credential else "unknown"
    user_agent_string = request.headers.get("User-Agent", "")
    source = data.get("source")
    destination = data.get("dist") or data.get("destination")
    role = data.get("role", "user")
    login_level_raw = data.get("login_level")
    login_level = None
    if login_level_raw is not None and login_level_raw != "":
        try:
            login_level = int(login_level_raw)
        except (TypeError, ValueError):
            login_level = None

    try:
        result = authentication_finish_with_fido2(
            username=username,
            credential=credential,
            authenticator_type=authenticator_type,
            user_agent_string=user_agent_string,
            remote_addr=request.remote_addr,
            cf_connecting_ip=request.headers.get("CF-Connecting-IP"),
            source=source,
            destination=destination,
            role=role,
            login_level=login_level,
        )

        payload = {
            "message": "authentication finish ok",
            "username": username,
            "sign_count": result["sign_count"],
            "signCount": result["signCount"],
            "token_type": result["token_type"],
            "access_token": result["access_token"],
            "token": result["access_token"],
            "status": "ok",
        }

        response = make_response(payload, 200)
        if result.get("access_token"):
            _set_token_cookie(response, result["access_token"])
        return response
    except ValueError as e:
        return {"error": str(e)}, 400
    except Exception as e:
        return {"error": str(e)}, 500


# 函式名稱: authentication_begin
# 作用: 處理登入開始端點並回傳 assertion options。
# 參數: 無
# 回傳: any

@authentication_bp.post("/authentication/begin")
def authentication_begin():
    return _do_authentication_begin()


# 函式名稱: authentication_begin_legacy
# 作用: 提供舊版登入開始端點相容行為。
# 參數: 無
# 回傳: any

@authentication_bp.post("/authentication")
def authentication_begin_legacy():
    return _do_authentication_begin()


# 函式名稱: authentication_begin_legacy_verify_username
# 作用: 提供舊版 verify-username 端點相容行為。
# 參數: 無
# 回傳: any

@authentication_bp.post("/authentication/verify-username")
def authentication_begin_legacy_verify_username():
    return _do_authentication_begin()


# 函式名稱: authentication_finish
# 作用: 處理登入完成端點並回傳驗證結果。
# 參數: 無
# 回傳: any

@authentication_bp.post("/authentication/finish")
def authentication_finish():
    return _do_authentication_finish()


# 函式名稱: authentication_finish_legacy
# 作用: 提供舊版登入完成端點相容行為。
# 參數: 無
# 回傳: any

@authentication_bp.post("/authentication/verify-credential")
def authentication_finish_legacy():
    return _do_authentication_finish()


# 函式名稱: get_user_login_log
# 作用: 取得使用者、日誌。
# 參數: 無
# 回傳: any

@authentication_bp.post("/authentication/user-log")
def get_user_login_log():
    token = _extract_token_from_request()
    if not token:
        return {"error": "unauthorized"}, 401

    user_payload = get_user_from_token_service(token)
    if not user_payload:
        return {"error": "invalid token"}, 401

    token_username = user_payload.get("sub")
    if not token_username:
        return {"error": "invalid token payload"}, 401

    data = request.get_json(silent=True) or {}
    requested_username = data.get("username")
    if requested_username and requested_username != token_username:
        return {"error": "forbidden"}, 403

    try:
        payload = get_login_logs_from_identity(token_username)
        return normalize_login_logs(payload), 200
    except Exception as e:
        return {"error": str(e)}, 500

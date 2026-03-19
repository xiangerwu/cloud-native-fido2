import os
import sys
from urllib.parse import urlparse

from flask import Blueprint, jsonify, make_response, render_template, request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from shared.config import (  # noqa: E402
    ORIGIN,
    TOKEN_COOKIE_MAX_AGE,
    TOKEN_COOKIE_NAME,
    TOKEN_COOKIE_PATH,
    TOKEN_COOKIE_SAMESITE,
    TOKEN_COOKIE_SECURE,
    is_origin_allowed,
)
from services.jwt_service import (  # noqa: E402
    decode_token_without_verification,
    generate_token,
    get_demo_jwks,
    verify_token,
)

oauth2_bp = Blueprint("oauth2", __name__)


# 函式名稱: _normalize_origin
# 作用: 正規化來源。
# 參數: value (str) - 函式輸入參數
# 回傳: str

def _normalize_origin(value: str) -> str:
    return (value or "").strip().rstrip("/")


# 函式名稱: _extract_origin
# 作用: 從請求參數與 header 解析實際來源 origin。
# 參數: value (str) - 函式輸入參數
# 回傳: str | None

def _extract_origin(value: str) -> str | None:
    try:
        parsed = urlparse((value or "").strip())
    except ValueError:
        return None

    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")


# 函式名稱: _resolve_redirect_uri
# 作用: 驗證並正規化 OAuth redirect_uri。
# 參數: redirect_uri (str) - 函式輸入參數
#      source_origin (str | None) - 函式輸入參數
# 回傳: str | None

def _resolve_redirect_uri(redirect_uri: str, source_origin: str | None) -> str | None:
    redirect_uri = (redirect_uri or "").strip()
    if not redirect_uri:
        return None

    if redirect_uri.startswith("/"):
        if not source_origin:
            return None
        return f"{source_origin}{redirect_uri}"

    parsed_origin = _extract_origin(redirect_uri)
    if not parsed_origin:
        return None
    return redirect_uri


# 函式名稱: _validate_authorize_query
# 作用: 驗證 authorize 請求必要參數與格式。
# 參數: 無
# 回傳: tuple[dict, tuple[str, int] | None]

def _validate_authorize_query() -> tuple[dict, tuple[str, int] | None]:
    source = (request.args.get("source") or "").strip()
    dist = (request.args.get("dist") or "").strip()
    redirect_uri = (request.args.get("redirect_uri") or "").strip()
    raw_response_type = (request.args.get("response_type") or "").strip()
    response_type = raw_response_type or "JWT"
    state = (request.args.get("state") or "").strip()

    # 舊版 OAuth 認證模式：只要帶查詢參數就視為 OAuth 授權請求
    oauth_mode = bool(request.args)
    if oauth_mode:
        required_params = {
            "source": source,
            "dist": dist,
            "redirect_uri": redirect_uri,
            "response_type": response_type,
            "state": state,
        }
        missing = [name for name, val in required_params.items() if not val]
        if missing:
            return {}, (f"❌ [authorize] 缺少必要參數：{' '.join(missing)}", 400)

    if response_type != "JWT":
        return {}, ("❌ [authorize] 不支援的 response_type", 400)

    source_origin = _extract_origin(source) if source else None
    dist_origin = _extract_origin(dist) if dist else None
    if source and not source_origin:
        return {}, ("❌ [authorize] source 必須是合法 URL", 400)
    if dist and not dist_origin:
        return {}, ("❌ [authorize] dist 必須是合法 URL", 400)

    if source_origin and not is_origin_allowed(source_origin):
        return {}, ("❌ [authorize] 不允許的 source 來源", 403)
    if dist_origin and not is_origin_allowed(dist_origin):
        return {}, ("❌ [authorize] 不允許的 dist 來源", 403)

    normalized_redirect_uri = _resolve_redirect_uri(redirect_uri, source_origin)
    if redirect_uri and not normalized_redirect_uri:
        return {}, ("❌ [authorize] redirect_uri 格式錯誤", 400)

    redirect_origin = _extract_origin(normalized_redirect_uri) if normalized_redirect_uri else None
    if redirect_origin and not is_origin_allowed(redirect_origin):
        return {}, ("❌ [authorize] 不允許的 redirect_uri 來源", 403)

    if redirect_origin and source_origin and redirect_origin != source_origin:
        return {}, ("❌ [authorize] redirect_uri 與 source 不一致", 400)

    return (
        {
            "source": source,
            "dist": dist,
            "state": state,
            "response_type": response_type,
            "redirect_uri": normalized_redirect_uri or redirect_uri,
            "scope": (request.args.get("scope") or "").strip(),
            "username": (request.args.get("username") or "").strip(),
            "source_origin": source_origin or _normalize_origin(ORIGIN),
            "dist_origin": dist_origin or "",
            "redirect_origin": redirect_origin or "",
        },
        None,
    )


# 函式名稱: _extract_bearer_token
# 作用: 渲染並回傳前端頁面。
# 參數: 無
# 回傳: str | None

def _extract_bearer_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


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


# 函式名稱: authorize_page
# 作用: 渲染並回傳前端頁面。
# 參數: 無
# 回傳: any

@oauth2_bp.get("/oauth2/authorize")
def authorize_page():
    params, validation_error = _validate_authorize_query()
    if validation_error:
        return validation_error

    token = request.cookies.get(TOKEN_COOKIE_NAME)
    payload = verify_token(token) if token else None
    username = params["username"] or (payload.get("sub") if payload else "")
    source_origin = params["source_origin"]
    target_origin = source_origin or params["dist_origin"] or _normalize_origin(ORIGIN)

    # 舊版相容：已登入且明確指定 username 時，直接回授權成功頁
    if payload and params["username"]:
        return render_template(
            "auth_success.html",
            state=params["state"],
            status="login_success",
            token=token,
            source=params["source"],
            dist=params["dist"],
            target_origin=target_origin,
            redirect_uri=params["redirect_uri"],
            redirect_origin=params["redirect_origin"],
        )

    return render_template(
        "oauth_login.html",
        source=params["source"],
        dist=params["dist"],
        redirect_uri=params["redirect_uri"],
        state=params["state"],
        scope=params["scope"],
        response_type=params["response_type"],
        username=username,
        target_origin=target_origin,
        redirect_origin=params["redirect_origin"],
        webauthn_url=os.getenv(
            "WEBAUTHN_PUBLIC_URL",
            os.getenv("WEBAUTHN_SERVICE_URL", "http://localhost:5002"),
        ),
    )


# 函式名稱: oauth_landing
# 作用: 渲染並回傳前端頁面。
# 參數: 無
# 回傳: any

@oauth2_bp.get("/oauth2")
def oauth_landing():
    return authorize_page()


# 函式名稱: auth_success_page
# 作用: 渲染並回傳前端頁面。
# 參數: 無
# 回傳: any

@oauth2_bp.get("/oauth2/auth-success")
def auth_success_page():
    return render_template(
        "auth_success.html",
        state=request.args.get("state", ""),
        status=request.args.get("status", "login_success"),
        token=request.args.get("token", ""),
        source=request.args.get("source", ""),
        dist=request.args.get("dist", ""),
        target_origin=request.args.get("target_origin", _normalize_origin(ORIGIN)),
        redirect_uri=request.args.get("redirect_uri", ""),
        redirect_origin=request.args.get("redirect_origin", ""),
    )


# 函式名稱: authorize
# 作用: 處理 OAuth authorize 請求並回傳授權結果。
# 參數: 無
# 回傳: any

@oauth2_bp.post("/oauth2/authorize")
def authorize():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "demo-user")

    return (
        jsonify(
            {
                "message": "authorize ok",
                "username": username,
                "authorization_code": "demo-auth-code",
            }
        ),
        200,
    )


# 函式名稱: token
# 作用: 簽發或交換 OAuth token。
# 參數: 無
# 回傳: any

@oauth2_bp.post("/oauth2/token")
def token():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "demo-user")
    access_token = generate_token(
        username=username,
        source=data.get("source"),
        destination=data.get("dist") or data.get("destination"),
        role=data.get("role"),
        login_level=data.get("login_level"),
    )

    return (
        jsonify(
            {"token_type": "Bearer", "access_token": access_token, "expires_in": 3600}
        ),
        200,
    )


# 函式名稱: token_legacy
# 作用: 提供舊版 token 端點相容行為。
# 參數: 無
# 回傳: any

@oauth2_bp.post("/oauth2/Code2Token")
def token_legacy():
    return token()


# 函式名稱: jwks
# 作用: 回傳目前可用的 JWKS 公鑰集合。
# 參數: 無
# 回傳: any

@oauth2_bp.get("/.well-known/jwks.json")
def jwks():
    return jsonify(get_demo_jwks()), 200


# 函式名稱: jwks_legacy
# 作用: 提供舊版 JWKS 端點相容行為。
# 參數: 無
# 回傳: any

@oauth2_bp.get("/oauth2/jwks.json")
def jwks_legacy():
    return jsonify(get_demo_jwks()), 200


# 函式名稱: jwks_root_legacy
# 作用: 提供根路徑 JWKS 舊版相容回應。
# 參數: 無
# 回傳: any

@oauth2_bp.get("/jwks.json")
def jwks_root_legacy():
    return jsonify(get_demo_jwks()), 200


# 函式名稱: exchange_fido2_token
# 作用: 將 FIDO2 token 交換為 OAuth 相容 token。
# 參數: 無
# 回傳: any

@oauth2_bp.post("/token/fido2/exchange")
def exchange_fido2_token():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "demo-user")
    authenticated = data.get("authenticated", True)

    if not authenticated:
        return jsonify({"error": "fido2 authentication failed"}), 401

    access_token = generate_token(
        username=username,
        source=data.get("source"),
        destination=data.get("dist") or data.get("destination"),
        role=data.get("role"),
        login_level=data.get("login_level"),
        aaguid=data.get("aaguid"),
        sign_count=data.get("signCount") or data.get("sign_count"),
    )

    return (
        jsonify(
            {
                "message": "fido2 exchange ok",
                "token_type": "Bearer",
                "access_token": access_token,
                "expires_in": 3600,
            }
        ),
        200,
    )


# 函式名稱: me
# 作用: 驗證 token 後回傳目前登入者資訊。
# 參數: 無
# 回傳: any

@oauth2_bp.get("/oauth2/me")
def me():
    bearer = _extract_bearer_token()
    cookie_token = request.cookies.get(TOKEN_COOKIE_NAME)
    token = bearer or cookie_token

    if not token:
        return jsonify({"error": "missing token"}), 401

    payload = verify_token(token)
    if not payload:
        return jsonify({"error": "invalid token"}), 401

    return jsonify({"status": "ok", "user": payload}), 200


# 函式名稱: set_session_cookie
# 作用: 將 token 寫入 session cookie 並回傳結果。
# 參數: 無
# 回傳: any

@oauth2_bp.post("/oauth2/session")
def set_session_cookie():
    data = request.get_json(silent=True) or {}
    access_token = data.get("access_token")

    if not access_token:
        return jsonify({"error": "access_token is required"}), 400

    payload = verify_token(access_token)
    if not payload:
        payload = decode_token_without_verification(access_token)
    if not payload:
        return jsonify({"error": "invalid token"}), 400

    response = jsonify({"status": "ok", "message": "session established"})
    return _set_token_cookie(response, access_token), 200


# 函式名稱: logout
# 作用: 清除登入 cookie 並結束目前 session。
# 參數: 無
# 回傳: any

@oauth2_bp.post("/logout")
def logout():
    response = make_response(jsonify({"status": "ok", "message": "已登出"}))
    response.set_cookie(
        key=TOKEN_COOKIE_NAME,
        value="",
        max_age=0,
        secure=TOKEN_COOKIE_SECURE,
        samesite=TOKEN_COOKIE_SAMESITE,
        path=TOKEN_COOKIE_PATH,
    )
    return response, 200


# 函式名稱: logout_legacy
# 作用: 提供舊版 logout 端點相容行為。
# 參數: 無
# 回傳: any

@oauth2_bp.post("/oauth2/logout")
def logout_legacy():
    return logout()

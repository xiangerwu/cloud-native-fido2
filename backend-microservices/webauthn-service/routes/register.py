from flask import Blueprint, request
from services.fido_service import (
    register_begin_with_fido2,
    register_finish_with_fido2,
)

register_bp = Blueprint("register", __name__)


# 函式名稱: _do_register_begin
# 作用: 處理註冊 begin 並回傳 WebAuthn options。
# 參數: 無
# 回傳: any

def _do_register_begin():
    data = request.get_json(silent=True) or {}
    username = data.get("username")

    try:
        options_json = register_begin_with_fido2(username)
        return options_json, 200
    except ValueError as e:
        return {"error": str(e)}, 400
    except Exception as e:
        return {"error": str(e)}, 500


# 函式名稱: _do_register_finish
# 作用: 處理註冊 finish 並儲存憑證。
# 參數: 無
# 回傳: any

def _do_register_finish():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    credential = data.get("credential")

    try:
        auth_data = register_finish_with_fido2(username, credential)
        return {
            "message": "register finish ok",
            "username": username,
            "sign_count": auth_data.counter,
            "signCount": auth_data.counter,
        }, 200
    except ValueError as e:
        return {"error": str(e)}, 400
    except Exception as e:
        return {"error": str(e)}, 500
    finally:
        # 無論如何都要嘗試清理 session
        if username:
            from services.fido_service import delete_session_from_identity

            try:
                delete_session_from_identity(username)
            except Exception:
                pass


# 函式名稱: register_begin
# 作用: 處理註冊 begin 請求並回傳 WebAuthn options。
# 參數: 無
# 回傳: any

@register_bp.post("/register/begin")
def register_begin():
    return _do_register_begin()


# 函式名稱: register_begin_legacy
# 作用: 提供舊版註冊開始端點相容行為。
# 參數: 無
# 回傳: any

@register_bp.post("/register")
def register_begin_legacy():
    return _do_register_begin()


# 函式名稱: register_finish
# 作用: 處理註冊完成端點並儲存憑證。
# 參數: 無
# 回傳: any

@register_bp.post("/register/finish")
def register_finish():
    return _do_register_finish()


# 函式名稱: register_finish_legacy
# 作用: 提供舊版註冊完成端點相容行為。
# 參數: 無
# 回傳: any

@register_bp.post("/register/store-credential")
def register_finish_legacy():
    return _do_register_finish()

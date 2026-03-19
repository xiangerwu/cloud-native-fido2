import base64
from flask import Blueprint, request
from Database.db_manager import DatabaseManager, db_users

credentials_bp = Blueprint("credentials", __name__)


# 函式名稱: _b64url_encode
# 作用: 將資料編碼為 Base64 字串格式。
# 參數: data (bytes) - 函式輸入參數
# 回傳: str

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


# 函式名稱: _b64url_decode
# 作用: 將 Base64 字串解碼為可用格式。
# 參數: data (str) - 函式輸入參數
# 回傳: bytes

def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


# 函式名稱: get_credential
# 作用: 執行資料庫查詢或更新作業。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@credentials_bp.get("/internal/credentials/<username>")
def get_credential(username):
    with DatabaseManager(db_users) as db:
        row = db.get_credential(username)

    if not row:
        return {"error": "user not found"}, 404

    value = row[0]

    # 舊版 DB 存的是 bytes；API 對外才轉 base64url
    if isinstance(value, bytes):
        value = _b64url_encode(value)

    return {"username": username, "credential": value}, 200


# 函式名稱: save_credential
# 作用: 執行資料庫查詢或更新作業。
# 參數: 無
# 回傳: any

@credentials_bp.post("/internal/credentials")
def save_credential():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    credential = data.get("credential")
    level_raw = data.get("level", data.get("login_level"))

    if not username or credential is None:
        return {"error": "username and credential are required"}, 400

    # API 收 base64url，寫回 DB 前要還原成 bytes
    if isinstance(credential, str):
        credential = _b64url_decode(credential)

    level = None
    if level_raw is not None and level_raw != "":
        try:
            level = int(level_raw)
        except (TypeError, ValueError):
            return {"error": "level must be an integer"}, 400

    with DatabaseManager(db_users) as db:
        existing = db.get_user_name(username)
        if existing:
            db.update_credential(username, credential)
            if level is not None:
                db.update_user_level(username, level)
        else:
            db.insert_user(username, credential, level=level if level is not None else 1)

    return {"message": "credential saved", "username": username}, 200

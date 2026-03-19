import hashlib
import html
import os

from flask import Blueprint, request
from Database.db_manager import DatabaseManager, db_users

users_bp = Blueprint("users", __name__)


# 函式名稱: _decode_cell
# 作用: 執行資料庫查詢或更新作業。
# 參數: value (any) - 函式輸入參數
# 回傳: any

def _decode_cell(value):
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="ignore")
    return value


# 函式名稱: _serialize_user_row
# 作用: 執行資料庫查詢或更新作業。
# 參數: row (any) - 函式輸入參數
# 回傳: any

def _serialize_user_row(row):
    decoded = [_decode_cell(item) for item in row]
    username = decoded[1] if len(decoded) > 1 else ""
    level_value = decoded[4] if len(decoded) > 4 else 1
    try:
        level = int(level_value)
    except (TypeError, ValueError):
        level = 1
    return {
        "id": decoded[0] if len(decoded) > 0 else None,
        "username": html.unescape(str(username or "")),
        "registeredAt": decoded[3] if len(decoded) > 3 else None,
        "level": level,
        "login_level": level,
    }, decoded


# 函式名稱: get_users
# 作用: 執行資料庫查詢或更新作業。
# 參數: 無
# 回傳: any

@users_bp.get("/internal/users")
def get_users():
    with DatabaseManager(db_users) as db:
        rows = db.get_all_users()

    users = []
    legacy_rows = []
    for row in rows:
        user_obj, legacy = _serialize_user_row(row)
        users.append(user_obj)
        legacy_rows.append(legacy)

    return {"users": users, "rows": legacy_rows}, 200


# 函式名稱: get_users_legacy
# 作用: 執行資料庫查詢或更新作業。
# 參數: 無
# 回傳: any

@users_bp.get("/users")
def get_users_legacy():
    with DatabaseManager(db_users) as db:
        rows = db.get_all_users()

    users = []
    for row in rows:
        user_obj, _ = _serialize_user_row(row)
        users.append(user_obj)

    return users, 200


# 函式名稱: get_user_internal
# 作用: 執行資料庫查詢或更新作業。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@users_bp.get("/internal/users/<username>")
def get_user_internal(username):
    if not username:
        return {"error": "username is required"}, 400

    with DatabaseManager(db_users) as db:
        row = db.get_user(username)

    if not row:
        return {"error": "user not found"}, 404

    user_obj, legacy = _serialize_user_row(row)
    return {"user": user_obj, "row": legacy}, 200


# 函式名稱: sync_user_level_internal
# 作用: 執行資料庫查詢或更新作業。
# 參數: 無
# 回傳: any

@users_bp.post("/internal/users/sync-level")
def sync_user_level_internal():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    level_raw = data.get("level", data.get("login_level", 1))

    if not username:
        return {"error": "username is required"}, 400

    try:
        level = int(level_raw)
    except (TypeError, ValueError):
        return {"error": "level must be an integer"}, 400

    with DatabaseManager(db_users) as db:
        action = db.upsert_user_level(username, level)

    return {
        "message": "user level synced",
        "username": username,
        "level": level,
        "action": action,
    }, 200


# 函式名稱: delete_user_internal
# 作用: 執行資料庫查詢或更新作業。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@users_bp.delete("/internal/users/<username>")
def delete_user_internal(username):
    if not username:
        return {"error": "username is required"}, 400

    try:
        with DatabaseManager(db_users) as db:
            db.delete_user(username)
            db.delete_session(username)
        return {"message": "user deleted", "username": username}, 200
    except Exception as e:
        return {"error": str(e)}, 500


# 函式名稱: clear_all_data
# 作用: 執行資料庫查詢或更新作業。
# 參數: 無
# 回傳: any

@users_bp.post("/clear")
def clear_all_data():
    data = request.get_json(silent=True)
    if isinstance(data, str):
        hashed_password = data
    elif isinstance(data, dict):
        hashed_password = data.get("password") or data.get("hashedPassword")
    else:
        body_text = request.get_data(as_text=True).strip().strip('"')
        hashed_password = body_text or None

    clear_password = os.getenv("CLEAR_PASSWORD", "1145141919810")
    expected_hash = hashlib.sha256(clear_password.encode("utf-8")).hexdigest()

    if hashed_password != expected_hash:
        return {"status": "error", "error": "密碼錯誤"}, 403

    try:
        with DatabaseManager(db_users) as db:
            db.delete_all()
        return {"status": "ok", "message": "使用者資料已清除"}, 200
    except Exception as e:
        return {"status": "error", "error": f"清除失敗: {e}"}, 500

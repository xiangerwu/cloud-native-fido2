from flask import Blueprint, request
from Database.db_manager import DatabaseManager, db_users

sessions_bp = Blueprint("sessions", __name__)


# 函式名稱: get_session
# 作用: 執行資料庫查詢或更新作業。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@sessions_bp.get("/internal/sessions/<username>")
def get_session(username):
    with DatabaseManager(db_users) as db:
        row = db.get_session(username)

    if not row:
        return {"error": "session not found"}, 404

    value = row[0]
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="ignore")

    return {"username": username, "session": value}, 200


# 函式名稱: create_or_update_session
# 作用: 執行資料庫查詢或更新作業。
# 參數: 無
# 回傳: any

@sessions_bp.post("/internal/sessions")
def create_or_update_session():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    session_value = data.get("session")

    if not username or session_value is None:
        return {"error": "username and session are required"}, 400

    with DatabaseManager(db_users) as db:
        existing = db.get_session(username)
        if existing:
            db.update_session(username, session_value)
        else:
            db.insert_session(username, session_value)

    return {"message": "session saved", "username": username}, 200


# 函式名稱: delete_session
# 作用: 執行資料庫查詢或更新作業。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@sessions_bp.delete("/internal/sessions/<username>")
def delete_session(username):
    with DatabaseManager(db_users) as db:
        db.delete_session(username)

    return {"message": "session deleted", "username": username}, 200

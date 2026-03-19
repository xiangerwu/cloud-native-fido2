from flask import Blueprint, request

from Database.db_manager import DatabaseManager, db_users

logs_bp = Blueprint("logs", __name__)


# 函式名稱: _decode_cell
# 作用: 執行資料庫查詢或更新作業。
# 參數: value (any) - 函式輸入參數
# 回傳: any

def _decode_cell(value):
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="ignore")
    return value


# 函式名稱: _serialize_log_row
# 作用: 執行資料庫查詢或更新作業。
# 參數: row (any) - 函式輸入參數
# 回傳: any

def _serialize_log_row(row):
    decoded = [_decode_cell(item) for item in row]
    payload = {
        "username": decoded[1] if len(decoded) > 1 else None,
        "authenticator": decoded[2] if len(decoded) > 2 else None,
        "ip": decoded[3] if len(decoded) > 3 else None,
        "os": decoded[4] if len(decoded) > 4 else None,
        "device": decoded[5] if len(decoded) > 5 else None,
        "browser": decoded[6] if len(decoded) > 6 else None,
        "login_time": decoded[7] if len(decoded) > 7 else None,
        "login_status": decoded[8] if len(decoded) > 8 else 0,
    }
    return payload, decoded


# 函式名稱: get_login_logs
# 作用: 執行資料庫查詢或更新作業。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@logs_bp.get("/internal/login-logs/<username>")
def get_login_logs(username):
    with DatabaseManager(db_users) as db:
        rows = db.get_user_log(username)

    logs = []
    legacy_rows = []
    for row in rows:
        payload, legacy = _serialize_log_row(row)
        logs.append(payload)
        legacy_rows.append(legacy)

    return {"username": username, "logs": logs, "rows": legacy_rows}, 200


# 函式名稱: create_login_log
# 作用: 執行資料庫查詢或更新作業。
# 參數: 無
# 回傳: any

@logs_bp.post("/internal/login-logs")
def create_login_log():
    """
    記錄使用者登入資訊

    Request body:
    {
        "username": "user123",
        "authenticator": "platform",
        "ip": "192.168.0.1",
        "os": "Windows 10",
        "device": "PC",
        "browser": "Chrome",
        "login_status": 1
    }
    """
    data = request.get_json(silent=True) or {}

    username = data.get("username")
    authenticator = data.get("authenticator")
    ip = data.get("ip")
    os_name = data.get("os")
    device = data.get("device")
    browser = data.get("browser")
    login_status = data.get("login_status", data.get("loginStatus", 0))

    if not username:
        return {"error": "username is required"}, 400

    try:
        with DatabaseManager(db_users) as db:
            db.log_user_login(
                username=username,
                authenticator=authenticator,
                ip=ip,
                os_name=os_name,
                device=device,
                browser=browser,
                user_status=login_status,
            )
        return {"message": "login log recorded", "username": username}, 200
    except Exception as e:
        return {"error": str(e)}, 500

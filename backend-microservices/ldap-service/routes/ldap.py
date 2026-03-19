import os

import requests
from flask import Blueprint, jsonify, request

from services.ldap_directory import LDAPDirectory

ldap_bp = Blueprint("ldap", __name__)
directory = LDAPDirectory()
IDENTITY_SERVICE_URL = (os.getenv("IDENTITY_SERVICE_URL", "http://identity-service:5001") or "").strip().rstrip("/")
IDENTITY_SYNC_TIMEOUT = float(os.getenv("IDENTITY_SYNC_TIMEOUT", "8"))


# 函式名稱: _parse_level
# 作用: 解析並驗證 level 參數。
# 參數: raw_value (any) - 函式輸入參數
#      default (int | None) - 函式輸入參數
# 回傳: any

def _parse_level(raw_value, default: int | None = None):
    if raw_value is None or raw_value == "":
        return default, None
    try:
        return int(raw_value), None
    except (TypeError, ValueError):
        return None, {"error": "level 必須是整數"}, 400


# 函式名稱: _error_response
# 作用: 依錯誤內容決定狀態碼並回傳 JSON。
# 參數: payload (dict) - 函式輸入參數
#      fallback_status (int) - 函式輸入參數
# 回傳: any

def _error_response(payload: dict, fallback_status: int = 400):
    error = str((payload or {}).get("error", "")).strip()
    lower_error = error.lower()
    status = fallback_status
    if "not found" in lower_error:
        status = 404
    elif "required" in lower_error:
        status = 400
    elif "exists" in lower_error:
        status = 400
    elif "ldap" in lower_error and ("failed" in lower_error or "error" in lower_error):
        status = 502
    return jsonify(payload), status


# 函式名稱: _sync_identity_user_level
# 作用: 同步 LDAP 使用者等級到 identity-service。
# 參數: username (str) - 函式輸入參數
#      level (int) - 函式輸入參數
# 回傳: tuple[bool, dict]

def _sync_identity_user_level(username: str, level: int) -> tuple[bool, dict]:
    if not IDENTITY_SERVICE_URL:
        return True, {"message": "identity sync skipped"}

    try:
        response = requests.post(
            f"{IDENTITY_SERVICE_URL}/internal/users/sync-level",
            json={"username": username, "level": int(level)},
            timeout=IDENTITY_SYNC_TIMEOUT,
        )
    except Exception as e:
        return False, {"error": f"identity sync failed: {e}"}

    try:
        payload = response.json()
        if not isinstance(payload, dict):
            payload = {"result": payload}
    except ValueError:
        payload = {"error": response.text or "identity sync returned non-json"}

    if response.status_code >= 400:
        return False, {
            "error": payload.get("error") or f"identity sync failed ({response.status_code})"
        }
    return True, payload


# 函式名稱: _delete_identity_user
# 作用: 刪除 identity-service 中對應使用者。
# 參數: username (str) - 函式輸入參數
# 回傳: tuple[bool, dict]

def _delete_identity_user(username: str) -> tuple[bool, dict]:
    if not IDENTITY_SERVICE_URL:
        return True, {"message": "identity sync skipped"}

    try:
        response = requests.delete(
            f"{IDENTITY_SERVICE_URL}/internal/users/{username}",
            timeout=IDENTITY_SYNC_TIMEOUT,
        )
    except Exception as e:
        return False, {"error": f"identity delete failed: {e}"}

    if response.status_code == 404:
        return True, {"message": "identity user not found, skip"}

    try:
        payload = response.json()
        if not isinstance(payload, dict):
            payload = {"result": payload}
    except ValueError:
        payload = {"error": response.text or "identity delete returned non-json"}

    if response.status_code >= 400:
        return False, {
            "error": payload.get("error") or f"identity delete failed ({response.status_code})"
        }
    return True, payload


# 函式名稱: ldap_api
# 作用: 處理舊版 LDAP action API 並同步 identity 資料。
# 參數: 無
# 回傳: any

@ldap_bp.post("/ldap-api")
def ldap_api():
    data = request.get_json(silent=True) or {}
    action = str(data.get("action", "")).strip().lower()
    username = (data.get("username") or "").strip()
    level_raw = data.get("level")

    if action == "search":
        ok, result = directory.search(username)
        if not ok:
            return _error_response({"message": "找不到該使用者", **result}, fallback_status=404)
        return (
            jsonify(
                {
                    "message": "使用者存在，已取得權限等級",
                    "username": result["username"],
                    "level": str(result["level"]),
                    "source": result.get("source", "ldap"),
                }
            ),
            200,
        )

    if action == "create":
        level, level_error, *rest = _parse_level(level_raw, default=1)
        if level_error:
            return jsonify(level_error), rest[0]
        ok, result = directory.create(username=username, level=level)
        if not ok:
            return _error_response({"message": result.get("error", "建立使用者失敗"), **result})
        sync_ok, sync_payload = _sync_identity_user_level(username=username, level=level)
        if not sync_ok:
            rollback_ok, rollback_payload = directory.delete(username=username)
            if not rollback_ok:
                return (
                    jsonify(
                        {
                            "error": f"{sync_payload.get('error')}；且 LDAP 回滾失敗：{rollback_payload.get('error')}",
                        }
                    ),
                    502,
                )
            return jsonify({"error": sync_payload.get("error")}), 502
        return (
            jsonify(
                {
                    "message": f"成功新增使用者（level={result['level']}）",
                    "username": result["username"],
                    "level": str(result["level"]),
                }
            ),
            200,
        )

    if action == "change":
        level, level_error, *rest = _parse_level(level_raw)
        if level_error:
            return jsonify(level_error), rest[0]
        if level is None:
            return jsonify({"error": "請提供等級 level"}), 400

        previous_level = None
        exists, search_result = directory.search(username)
        if exists:
            try:
                previous_level = int(search_result.get("level"))
            except (TypeError, ValueError):
                previous_level = None

        ok, result = directory.change(username=username, level=level)
        if not ok:
            return _error_response({"message": result.get("error", "變更權限失敗"), **result})

        sync_ok, sync_payload = _sync_identity_user_level(username=username, level=level)
        if not sync_ok:
            if previous_level is not None and previous_level != level:
                directory.change(username=username, level=previous_level)
            return jsonify({"error": sync_payload.get("error")}), 502

        return (
            jsonify(
                {
                    "message": f"{result['username']} 的權限已更新為 {result['level']}",
                    "username": result["username"],
                    "level": str(result["level"]),
                }
            ),
            200,
        )

    if action == "delete":
        ok, result = directory.delete(username=username)
        if not ok:
            return _error_response({"message": result.get("error", "刪除使用者失敗"), **result})
        sync_ok, sync_payload = _delete_identity_user(username=username)
        if not sync_ok:
            return jsonify({"error": sync_payload.get("error")}), 502
        return jsonify(result), 200

    if action == "list":
        ok, result = directory.list_users()
        if not ok:
            return _error_response(result, fallback_status=500)
        return jsonify({"users": result}), 200

    return jsonify({"error": "未知的操作"}), 400


# 函式名稱: list_users
# 作用: 回傳 LDAP 使用者清單。
# 參數: 無
# 回傳: any

@ldap_bp.get("/users")
def list_users():
    ok, result = directory.list_users()
    if not ok:
        return _error_response(result, fallback_status=500)
    return jsonify({"users": result}), 200


# 函式名稱: get_user
# 作用: 回傳指定 LDAP 使用者資訊。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@ldap_bp.get("/users/<username>")
def get_user(username):
    ok, result = directory.search(username)
    if not ok:
        return _error_response(result, fallback_status=404)
    return (
        jsonify(
            {
                "username": result["username"],
                "level": int(result["level"]),
                "source": result.get("source", "ldap"),
            }
        ),
        200,
    )


# 函式名稱: create_user
# 作用: 建立 LDAP 使用者並同步到 identity-service。
# 參數: 無
# 回傳: any

@ldap_bp.post("/users")
def create_user():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    level, level_error, *rest = _parse_level(data.get("level"), default=1)
    if level_error:
        return jsonify(level_error), rest[0]

    ok, result = directory.create(username=username, level=level)
    if not ok:
        return _error_response(result)

    sync_ok, sync_payload = _sync_identity_user_level(username=username, level=level)
    if not sync_ok:
        rollback_ok, rollback_payload = directory.delete(username=username)
        if not rollback_ok:
            return (
                jsonify(
                    {
                        "error": f"{sync_payload.get('error')}；且 LDAP 回滾失敗：{rollback_payload.get('error')}",
                    }
                ),
                502,
            )
        return jsonify({"error": sync_payload.get("error")}), 502

    return jsonify(result), 201


# 函式名稱: update_user_level
# 作用: 更新 LDAP 使用者權限並同步 identity-service。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@ldap_bp.patch("/users/<username>")
def update_user_level(username):
    data = request.get_json(silent=True) or {}
    level, level_error, *rest = _parse_level(data.get("level"))
    if level_error:
        return jsonify(level_error), rest[0]
    if level is None:
        return jsonify({"error": "請提供等級 level"}), 400

    previous_level = None
    exists, search_result = directory.search(username)
    if exists:
        try:
            previous_level = int(search_result.get("level"))
        except (TypeError, ValueError):
            previous_level = None

    ok, result = directory.change(username=username, level=level)
    if not ok:
        return _error_response(result)

    sync_ok, sync_payload = _sync_identity_user_level(username=username, level=level)
    if not sync_ok:
        if previous_level is not None and previous_level != level:
            directory.change(username=username, level=previous_level)
        return jsonify({"error": sync_payload.get("error")}), 502

    return jsonify(result), 200


# 函式名稱: delete_user
# 作用: 刪除 LDAP 使用者並同步 identity-service。
# 參數: username (any) - 函式輸入參數
# 回傳: any

@ldap_bp.delete("/users/<username>")
def delete_user(username):
    ok, result = directory.delete(username=username)
    if not ok:
        return _error_response(result)

    sync_ok, sync_payload = _delete_identity_user(username=username)
    if not sync_ok:
        return jsonify({"error": sync_payload.get("error")}), 502

    return jsonify(result), 200

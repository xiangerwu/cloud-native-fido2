import os
import requests
from ldap3 import Server, Connection, ALL, SUBTREE, MODIFY_REPLACE
from ldap3.utils.conv import escape_filter_chars
from datetime import datetime, timezone, timedelta


# LDAPManager 類別用於管理 LDAP 使用者，包括搜尋、建立、修改和列出使用者資訊
# 類別名稱: LDAPManager
# 作用: 封裝 LDAPManager 相關資料與行為邏輯。
# 參數: 無
# 回傳: 類別實例

class LDAPManager:
    # 初始化 LDAP 連線
    # 函式名稱: __init__
    # 作用: 初始化必要設定、連線參數與物件狀態。
    # 參數: 無
    # 回傳: any

    def __init__(self):
        # 從環境變數取得 LDAP 設定，便於開發環境覆寫
        ldap_host = os.getenv("LDAP_HOST", "192.168.50.213")
        ldap_port = int(os.getenv("LDAP_PORT", 389))
        ldap_user = os.getenv("LDAP_USER", "cn=admin,dc=example,dc=org")
        ldap_password = os.getenv("LDAP_PASSWORD", "admin")
        self.base_dn = os.getenv(
            "LDAP_BASE_DN", "cn=employee,ou=employee,dc=example,dc=org"
        )

        ldap_url = f"ldap://{ldap_host}:{ldap_port}"

        # 是否啟用開發用的 mock fallback（若 LDAP 無法連線時使用）
        self.mock = os.getenv("LDAP_MOCK", "true").lower() in ("1", "true", "yes")
        self.force_connect = os.getenv("LDAP_FORCE_CONNECT", "false").lower() in (
            "1",
            "true",
            "yes",
        )

        # 開發測試模式：啟用 mock 且未強制連線時，直接走 mock 不連真 LDAP
        if self.mock and not self.force_connect:
            self.conn = None
            return

        try:
            server = Server(ldap_url, get_info=ALL)
            self.conn = Connection(
                server, user=ldap_user, password=ldap_password, auto_bind=True
            )
        except Exception as e:
            # 連線失敗時記錄並依設定決定是否啟用 mock
            print(f"LDAP 連線失敗: {e}. mock={self.mock}")
            self.conn = None

    # 取得使用者條目
    # 函式名稱: _get_user_entry
    # 作用: 取得使用者。
    # 參數: username (any) - 函式輸入參數
    #      attributes (any) - 函式輸入參數
    # 回傳: any

    def _get_user_entry(self, username, attributes=None):
        if not username or not isinstance(username, str):
            return None
        try:
            # 若沒有實際連線但啟用了 mock，回傳一個簡易假資料
            if self.conn is None and self.mock:
                # mock 回傳為 dict-like 結構，讓呼叫端不需依賴 ldap3 Entry 的特殊行為
                return {
                    "uid": username,
                    "employeeType": {"value": "1"},
                    "entry_dn": f"cn={username},{self.base_dn}",
                }

            safe_username = escape_filter_chars(username)
            self.conn.search(
                search_base=self.base_dn,
                search_filter=f"(uid={safe_username})",
                search_scope=SUBTREE,
                attributes=attributes or ["*"],
            )
            if self.conn.entries:
                return self.conn.entries[0]
            return None
        except Exception as e:
            print(f"LDAP 查詢錯誤: {e}")
            return None

    # 搜尋使用者權限
    # 函式名稱: search
    # 作用: 查詢指定使用者並回傳目前權限資訊。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def search(self, username):
        entry = self._get_user_entry(username, attributes=["employeeType"])
        if not entry:
            return False, {"message": "找不到該使用者"}

        # 支援 ldap3 Entry 與我們的 mock dict
        try:
            if isinstance(entry, dict):
                emp = entry.get("employeeType")
                if emp:
                    return True, {
                        "level": emp.get("value"),
                        "message": "使用者存在，已取得權限等級",
                    }
                else:
                    return False, {"message": "沒有 employeeType 權限屬性"}
            else:
                # ldap3 Entry 支援成員測試與屬性存取
                if "employeeType" in entry:
                    return True, {
                        "level": entry.employeeType.value,
                        "message": "使用者存在，已取得權限等級",
                    }
                else:
                    return False, {"message": "沒有 employeeType 權限屬性"}
        except Exception as e:
            print(f"LDAP search parse error: {e}")
            return False, {"message": "LDAP 解析錯誤"}

    # 取得下一個可用的 uidNumber
    # 函式名稱: get_next_uid_number
    # 作用: 計算下一個可用的 LDAP uidNumber。
    # 參數: 無
    # 回傳: any

    def get_next_uid_number(self):
        # 若使用 mock，回傳一個固定的 uidNumber
        if self.conn is None and self.mock:
            return 1000

        self.conn.search(
            search_base=self.base_dn,
            search_filter="(objectClass=posixAccount)",
            search_scope=SUBTREE,
            attributes=["uidNumber"],
        )
        uid_numbers = []
        for entry in self.conn.entries:
            try:
                if "uidNumber" in entry:
                    val = int(entry.uidNumber.value)
                    uid_numbers.append(val)
            except (ValueError, TypeError):
                continue

        if uid_numbers:
            return max(uid_numbers) + 1
        return None  # 明確回傳 None 表示抓不到 UID

    # 新增使用者
    # 函式名稱: create
    # 作用: 建立新使用者並寫入預設權限資料。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def create(self, username):
        if self._get_user_entry(username, attributes=["uid"]):
            return False, {"message": "使用者已存在"}

        next_uid = self.get_next_uid_number()
        if next_uid is None:
            return False, {"message": "無法取得可用的 uidNumber，建立失敗"}

        uid = str(next_uid)
        dn = f"cn={username},{self.base_dn}"
        attrs = {
            "objectClass": ["inetOrgPerson", "posixAccount", "top"],
            "cn": username,
            "sn": username,
            "uid": username,
            "uidNumber": uid,
            "gidNumber": "500",
            "homeDirectory": f"/home/users/{username}",
            "employeeType": "1",
        }

        # 若使用 mock，模擬建立成功
        if self.conn is None and self.mock:
            return True, {"message": f"成功新增使用者（uidNumber={uid}，mock）"}

        result = self.conn.add(dn, attributes=attrs)
        if result:
            return True, {"message": f"成功新增使用者（uidNumber={uid}）"}
        else:
            return False, {"message": self.conn.result.get("description", "新增失敗")}

    # 修改使用者權限
    # 函式名稱: change
    # 作用: 調整既有使用者權限等級並回傳結果。
    # 參數: username (any) - 函式輸入參數
    #      new_type_value (any) - 函式輸入參數
    # 回傳: any

    def change(self, username, new_type_value):
        entry = self._get_user_entry(username, attributes=["employeeType"])
        if not entry:
            return False, {"message": f"找不到使用者：{username}"}

        changes = {"employeeType": [(MODIFY_REPLACE, [str(new_type_value)])]}
        # 若使用 mock，模擬修改成功
        if self.conn is None and self.mock:
            return True, {
                "message": f"{username} 的權限已更新為 {new_type_value} (mock)"
            }

        result = self.conn.modify(dn=entry.entry_dn, changes=changes)

        if result:
            return True, {"message": f"{username} 的權限已更新為 {new_type_value}"}
        else:
            return False, {"message": self.conn.result.get("description", "修改失敗")}

    # 列出所有帳號資訊（uid 與 employeeType）
    # 函式名稱: list_all_users
    # 作用: 呼叫 LDAP 相關服務並處理回應資料。
    # 參數: 無
    # 回傳: any

    def list_all_users(self):
        try:
            self.conn.search(
                search_base=self.base_dn,
                search_filter="(objectClass=posixAccount)",
                search_scope=SUBTREE,
                attributes=["uid", "employeeType"],
            )
            result = []
            for entry in self.conn.entries:
                uid = entry.uid.value if "uid" in entry else None
                emp_type = entry.employeeType.value if "employeeType" in entry else None
                if uid:
                    result.append(
                        {"username": uid, "employeeType": emp_type or "未設定"}
                    )
            return True, result
        except Exception as e:
            return False, {"message": f"LDAP 查詢錯誤: {e}"}


""" 控制 LDAP 使用者管理操作 """


# 函式名稱: _remote_ldap_api_url
# 作用: 呼叫 LDAP 相關服務並處理回應資料。
# 參數: 無
# 回傳: any

def _remote_ldap_api_url():
    raw = os.getenv("LDAP_SERVICE_URL", "").strip()
    if not raw:
        return None
    return f"{raw.rstrip('/')}/ldap-api"


# 函式名稱: _call_remote_ldap
# 作用: 呼叫 LDAP 相關服務並處理回應資料。
# 參數: action (any) - 函式輸入參數
#      username (any) - 函式輸入參數
#      level (any) - 函式輸入參數
# 回傳: any

def _call_remote_ldap(action, username=None, level=None):
    url = _remote_ldap_api_url()
    if not url:
        return None

    payload = {"action": action}
    if username is not None:
        payload["username"] = username
    if level is not None:
        payload["level"] = level

    timeout = float(os.getenv("LDAP_SERVICE_TIMEOUT", "8"))
    response = requests.post(url, json=payload, timeout=timeout)
    try:
        body = response.json()
    except Exception:
        body = {"error": response.text or "LDAP 服務回應格式錯誤"}
    if not isinstance(body, dict):
        body = {"result": body}
    if "message" not in body and "error" in body:
        body["message"] = str(body.get("error"))
    return body, response.status_code


# 函式名稱: LDAP_ManagerControl
# 作用: 統一處理 LDAP 各類 action 請求分派。
# 參數: action (any) - 函式輸入參數
#      username (any) - 函式輸入參數
#      level (any) - 函式輸入參數
# 回傳: any

def LDAP_ManagerControl(action, username=None, level=None):
    log(f"🔧 執行 LDAP 操作：{action}，使用者：{username}，等級：{level}")

    remote_url = _remote_ldap_api_url()
    if remote_url:
        try:
            remote_result = _call_remote_ldap(action, username=username, level=level)
            if remote_result is not None:
                return remote_result
        except requests.RequestException as e:
            log(f"⚠️ 無法連線 LDAP 微服務，退回本地流程：{e}")

    manager = LDAPManager()
    if action == "search":
        if not username:
            return {"error": "請提供使用者名稱"}, 400
        ok, result = manager.search(username)
        return result, 200 if ok else 404

    elif action == "create":
        if not username:
            return {"error": "請提供使用者名稱"}, 400
        ok, result = manager.create(username)
        return result, 200 if ok else 400

    elif action == "change":
        if not username or not level:
            return {"error": "請提供使用者名稱與等級"}, 400
        ok, result = manager.change(username, level)
        return result, 200 if ok else 400

    elif action == "list":
        ok, result = manager.list_all_users()
        return (
            ({"users": result}, 200) if ok else ({"error": result.get("message")}, 500)
        )

    else:
        return {"error": "未知的操作"}, 400


#  函式：記錄訊息
# 函式名稱: log
# 作用: 輸出具時間戳的服務日誌。
# 參數: *args (any) - 函式輸入參數
# 回傳: any

def log(*args):
    now = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    print(now, *args)

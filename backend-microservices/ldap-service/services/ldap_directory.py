import os

from ldap3 import ALL, MODIFY_REPLACE, SUBTREE, Connection, Server
from ldap3.utils.conv import escape_filter_chars


# 類別名稱: LDAPDirectory
# 作用: 封裝 LDAPDirectory 相關資料與行為邏輯。
# 參數: 無
# 回傳: 類別實例

class LDAPDirectory:
    # 函式名稱: __init__
    # 作用: 初始化必要設定、連線參數與物件狀態。
    # 參數: 無
    # 回傳: any

    def __init__(self):
        self.ldap_host = os.getenv("LDAP_HOST", "192.168.50.213")
        self.ldap_port = int(os.getenv("LDAP_PORT", 389))
        self.ldap_user = os.getenv("LDAP_USER", "cn=admin,dc=example,dc=org")
        self.ldap_password = os.getenv("LDAP_PASSWORD", "admin")
        self.base_dn = os.getenv(
            "LDAP_BASE_DN", "cn=employee,ou=employee,dc=example,dc=org"
        )

        self.mock = os.getenv("LDAP_MOCK", "true").lower() in {"1", "true", "yes"}
        self.force_connect = os.getenv("LDAP_FORCE_CONNECT", "false").lower() in {
            "1",
            "true",
            "yes",
        }
        self.conn = None
        self._mock_users: dict[str, dict] = {}
        self._load_mock_users()

        if self.mock and not self.force_connect:
            return

        ldap_url = f"ldap://{self.ldap_host}:{self.ldap_port}"
        try:
            server = Server(ldap_url, get_info=ALL)
            self.conn = Connection(
                server,
                user=self.ldap_user,
                password=self.ldap_password,
                auto_bind=True,
            )
        except Exception:
            if not self.mock:
                raise
            self.conn = None

    # 函式名稱: _load_mock_users
    # 作用: 載入使用者清單。
    # 參數: 無
    # 回傳: any

    def _load_mock_users(self):
        self._mock_users = {
            "demo-user": {"username": "demo-user", "level": "1", "uid_number": 1000}
        }

        raw = os.getenv("LDAP_MOCK_USERS", "").strip()
        if not raw:
            return

        for item in raw.split(","):
            pair = item.strip()
            if not pair:
                continue
            if ":" in pair:
                username, level = pair.split(":", 1)
            else:
                username, level = pair, "1"
            username = username.strip()
            level = level.strip() or "1"
            if not username:
                continue
            self._mock_users[username] = {
                "username": username,
                "level": str(level),
                "uid_number": self._next_mock_uid(),
            }

    # 函式名稱: _next_mock_uid
    # 作用: 計算 mock LDAP 使用者的下一個 uid。
    # 參數: 無
    # 回傳: int

    def _next_mock_uid(self) -> int:
        if not self._mock_users:
            return 1000
        return max(item["uid_number"] for item in self._mock_users.values()) + 1

    # 函式名稱: search
    # 作用: 查詢指定使用者並回傳目前權限資訊。
    # 參數: username (str) - 函式輸入參數
    # 回傳: tuple[bool, dict]

    def search(self, username: str) -> tuple[bool, dict]:
        username = (username or "").strip()
        if not username:
            return False, {"error": "username is required"}

        if self.conn is None and self.mock:
            user = self._mock_users.get(username)
            if not user:
                return False, {"error": "user not found"}
            return (
                True,
                {
                    "username": user["username"],
                    "level": int(user["level"]),
                    "source": "mock",
                },
            )

        try:
            safe_username = escape_filter_chars(username)
            self.conn.search(
                search_base=self.base_dn,
                search_filter=f"(uid={safe_username})",
                search_scope=SUBTREE,
                attributes=["uid", "employeeType"],
            )
        except Exception as e:
            return False, {"error": f"ldap query failed: {e}"}

        if not self.conn.entries:
            return False, {"error": "user not found"}

        entry = self.conn.entries[0]
        level = entry.employeeType.value if "employeeType" in entry else "1"
        return (
            True,
            {
                "username": entry.uid.value if "uid" in entry else username,
                "level": int(level),
                "source": "ldap",
            },
        )

    # 函式名稱: list_users
    # 作用: 回傳 LDAP 使用者清單。
    # 參數: 無
    # 回傳: tuple[bool, list | dict]

    def list_users(self) -> tuple[bool, list | dict]:
        if self.conn is None and self.mock:
            users = [
                {"username": user["username"], "level": int(user["level"])}
                for user in sorted(
                    self._mock_users.values(), key=lambda item: item["username"]
                )
            ]
            return True, users

        try:
            self.conn.search(
                search_base=self.base_dn,
                search_filter="(objectClass=posixAccount)",
                search_scope=SUBTREE,
                attributes=["uid", "employeeType"],
            )
        except Exception as e:
            return False, {"error": f"ldap query failed: {e}"}

        users = []
        for entry in self.conn.entries:
            username = entry.uid.value if "uid" in entry else None
            if not username:
                continue
            level = entry.employeeType.value if "employeeType" in entry else "1"
            users.append({"username": username, "level": int(level)})
        return True, users

    # 函式名稱: create
    # 作用: 建立新使用者並寫入預設權限資料。
    # 參數: username (str) - 函式輸入參數
    #      level (int) - 函式輸入參數
    # 回傳: tuple[bool, dict]

    def create(self, username: str, level: int = 1) -> tuple[bool, dict]:
        username = (username or "").strip()
        if not username:
            return False, {"error": "username is required"}

        level = int(level)

        if self.conn is None and self.mock:
            if username in self._mock_users:
                return False, {"error": "user already exists"}
            self._mock_users[username] = {
                "username": username,
                "level": str(level),
                "uid_number": self._next_mock_uid(),
            }
            return True, {"message": "user created", "username": username, "level": level}

        exists, _ = self.search(username)
        if exists:
            return False, {"error": "user already exists"}

        next_uid = self._get_next_uid_number()
        if next_uid is None:
            return False, {"error": "unable to allocate uidNumber"}

        dn = f"cn={username},{self.base_dn}"
        attrs = {
            "objectClass": ["inetOrgPerson", "posixAccount", "top"],
            "cn": username,
            "sn": username,
            "uid": username,
            "uidNumber": str(next_uid),
            "gidNumber": "500",
            "homeDirectory": f"/home/users/{username}",
            "employeeType": str(level),
        }
        try:
            created = self.conn.add(dn, attributes=attrs)
        except Exception as e:
            return False, {"error": f"ldap add failed: {e}"}

        if not created:
            return False, {"error": self.conn.result.get("description", "ldap add failed")}

        return True, {"message": "user created", "username": username, "level": level}

    # 函式名稱: change
    # 作用: 調整既有使用者權限等級並回傳結果。
    # 參數: username (str) - 函式輸入參數
    #      level (int) - 函式輸入參數
    # 回傳: tuple[bool, dict]

    def change(self, username: str, level: int) -> tuple[bool, dict]:
        username = (username or "").strip()
        if not username:
            return False, {"error": "username is required"}

        level = int(level)

        if self.conn is None and self.mock:
            user = self._mock_users.get(username)
            if not user:
                return False, {"error": "user not found"}
            user["level"] = str(level)
            return True, {"message": "user level updated", "username": username, "level": level}

        try:
            safe_username = escape_filter_chars(username)
            self.conn.search(
                search_base=self.base_dn,
                search_filter=f"(uid={safe_username})",
                search_scope=SUBTREE,
                attributes=["uid", "employeeType"],
            )
        except Exception as e:
            return False, {"error": f"ldap query failed: {e}"}

        if not self.conn.entries:
            return False, {"error": "user not found"}

        entry = self.conn.entries[0]
        changes = {"employeeType": [(MODIFY_REPLACE, [str(level)])]}
        try:
            changed = self.conn.modify(dn=entry.entry_dn, changes=changes)
        except Exception as e:
            return False, {"error": f"ldap modify failed: {e}"}

        if not changed:
            return False, {
                "error": self.conn.result.get("description", "ldap modify failed")
            }

        return True, {"message": "user level updated", "username": username, "level": level}

    # 函式名稱: delete
    # 作用: 刪除指定 LDAP 使用者，並回傳刪除結果。
    # 參數: username (str) - 函式輸入參數
    # 回傳: tuple[bool, dict]

    def delete(self, username: str) -> tuple[bool, dict]:
        username = (username or "").strip()
        if not username:
            return False, {"error": "username is required"}

        if self.conn is None and self.mock:
            user = self._mock_users.get(username)
            if not user:
                return False, {"error": "user not found"}
            del self._mock_users[username]
            return True, {"message": "user deleted", "username": username}

        try:
            safe_username = escape_filter_chars(username)
            self.conn.search(
                search_base=self.base_dn,
                search_filter=f"(uid={safe_username})",
                search_scope=SUBTREE,
                attributes=["uid"],
            )
        except Exception as e:
            return False, {"error": f"ldap query failed: {e}"}

        if not self.conn.entries:
            return False, {"error": "user not found"}

        entry = self.conn.entries[0]
        try:
            deleted = self.conn.delete(dn=entry.entry_dn)
        except Exception as e:
            return False, {"error": f"ldap delete failed: {e}"}

        if not deleted:
            return False, {
                "error": self.conn.result.get("description", "ldap delete failed")
            }

        return True, {"message": "user deleted", "username": username}

    # 函式名稱: _get_next_uid_number
    # 作用: 查詢 LDAP 目錄中的下一個可用 uidNumber。
    # 參數: 無
    # 回傳: int | None

    def _get_next_uid_number(self) -> int | None:
        if self.conn is None:
            return None

        try:
            self.conn.search(
                search_base=self.base_dn,
                search_filter="(objectClass=posixAccount)",
                search_scope=SUBTREE,
                attributes=["uidNumber"],
            )
        except Exception:
            return None

        uid_numbers = []
        for entry in self.conn.entries:
            try:
                if "uidNumber" in entry:
                    uid_numbers.append(int(entry.uidNumber.value))
            except (TypeError, ValueError):
                continue
        return (max(uid_numbers) + 1) if uid_numbers else 1000

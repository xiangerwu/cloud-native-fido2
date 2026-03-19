import os
import sqlite3

# 從環境變數讀取資料庫路徑
# 如果沒有設定，預設使用 identity-service 底下的 SQLite 檔案
db_users = os.getenv("DB_PATH", "Database/fido2_user.db")


# 類別名稱: DatabaseManager
# 作用: 封裝 DatabaseManager 相關資料與行為邏輯。
# 參數: 無
# 回傳: 類別實例

class DatabaseManager:
    # 初始化：接收資料庫檔案路徑
    # 函式名稱: __init__
    # 作用: 初始化必要設定、連線參數與物件狀態。
    # 參數: db_file (any) - 函式輸入參數
    # 回傳: any

    def __init__(self, db_file):
        self.db_file = db_file

    # 進入 with 區塊時自動建立連線
    # 函式名稱: __enter__
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: 無
    # 回傳: any

    def __enter__(self):
        self.conn = sqlite3.connect(self.db_file, timeout=10)
        # 啟用 WAL 模式，提升併發讀寫的穩定性
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self._ensure_schema()
        return self

    # 離開 with 區塊時自動關閉連線
    # 函式名稱: __exit__
    # 作用: 離開 context 時安全關閉資料庫連線。
    # 參數: exc_type (any) - 函式輸入參數
    #      exc_val (any) - 函式輸入參數
    #      exc_tb (any) - 函式輸入參數
    # 回傳: any

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.conn.close()

    # 函式名稱: _ensure_schema
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: 無
    # 回傳: any

    def _ensure_schema(self):
        cursor = self.conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Users_List (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                User_name TEXT NOT NULL,
                Credential BLOB,
                RegisteredAt DATETIME DEFAULT CURRENT_TIMESTAMP,
                Level INTEGER NOT NULL DEFAULT 1
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Users_Log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                User_name TEXT NOT NULL,
                authenticator TEXT,
                IP TEXT,
                OS TEXT,
                Device TEXT,
                browser TEXT,
                login_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                login_status INTEGER
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Users_Session (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                User_name TEXT NOT NULL UNIQUE,
                Session BLOB,
                timestamp INTEGER
            );
            """
        )

        columns = cursor.execute("PRAGMA table_info(Users_List);").fetchall()
        column_names = {str(col[1]).lower() for col in columns}
        if "level" not in column_names:
            cursor.execute(
                "ALTER TABLE Users_List ADD COLUMN Level INTEGER NOT NULL DEFAULT 1;"
            )

        cursor.execute("UPDATE Users_List SET Level = 1 WHERE Level IS NULL;")
        self.conn.commit()

    # 通用 SQL 執行函式
    # query: SQL 語句
    # params: SQL 參數
    # fetchone: 是否只取一筆
    # fetchall: 是否取全部
    # commit: 是否提交交易
    # 函式名稱: execute_query
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: query (any) - 函式輸入參數
    #      params (any) - 函式輸入參數
    #      fetchone (any) - 函式輸入參數
    #      fetchall (any) - 函式輸入參數
    #      commit (any) - 函式輸入參數
    # 回傳: any

    def execute_query(
        self, query, params=(), fetchone=False, fetchall=False, commit=False
    ):
        try:
            cursor = self.conn.cursor()
            cursor.execute(query, params)

            # 寫入類操作需要 commit
            if commit:
                self.conn.commit()
                return None

            # 查詢單筆資料
            if fetchone:
                return cursor.fetchone()

            # 查詢多筆資料
            if fetchall:
                return cursor.fetchall()

            return None

        except sqlite3.Error as e:
            print(f"Error executing query: {e}")
            raise Exception(f"Error executing query: {e}")

    # 查詢使用者是否存在
    # 回傳: ('username',) 或 None
    # 函式名稱: get_user_name
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def get_user_name(self, username):
        query = "SELECT User_name FROM Users_List WHERE User_name = ?;"
        return self.execute_query(query, (username,), fetchone=True)

    # 查詢使用者的 Credential
    # 回傳: (credential_json,) 或 None
    # 函式名稱: get_credential
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def get_credential(self, username):
        query = "SELECT Credential FROM Users_List WHERE User_name = ?;"
        return self.execute_query(query, (username,), fetchone=True)

    # 新增使用者與其 Credential
    # 函式名稱: insert_user
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    #      Credential (any) - 函式輸入參數
    #      level (any) - 函式輸入參數
    # 回傳: any

    def insert_user(self, username, Credential, level=1):
        query = """
        INSERT INTO Users_List (User_name, Credential, RegisteredAt, Level)
        VALUES (?, ?, DATETIME('now', 'localtime'), ?);
        """
        return self.execute_query(query, (username, Credential, int(level)), commit=True)

    # 更新既有使用者的 Credential
    # 函式名稱: update_credential
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    #      credential (any) - 函式輸入參數
    # 回傳: any

    def update_credential(self, username, credential):
        query = "UPDATE Users_List SET Credential = ? WHERE User_name = ?;"
        return self.execute_query(query, (credential, username), commit=True)

    # 記錄使用者登入資訊
    # 函式名稱: log_user_login
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    #      authenticator (any) - 函式輸入參數
    #      ip (any) - 函式輸入參數
    #      os_name (any) - 函式輸入參數
    #      device (any) - 函式輸入參數
    #      browser (any) - 函式輸入參數
    #      user_status (any) - 函式輸入參數
    # 回傳: any

    def log_user_login(
        self, username, authenticator, ip, os_name, device, browser, user_status
    ):
        query = """
        INSERT INTO Users_Log
        (User_name, authenticator, IP, OS, Device, browser, login_time, login_status)
        VALUES (?, ?, ?, ?, ?, ?, DATETIME('now', 'localtime'), ?);
        """
        return self.execute_query(
            query,
            (username, authenticator, ip, os_name, device, browser, user_status),
            commit=True,
        )

    # 取得所有使用者
    # 函式名稱: get_all_users
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: 無
    # 回傳: any

    def get_all_users(self):
        query = "SELECT * FROM Users_List;"
        return self.execute_query(query, fetchall=True)

    # 取得單一使用者完整資訊
    # 函式名稱: get_user
    # 作用: 依使用者名稱查詢 Users_List 的完整資料列。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def get_user(self, username):
        query = """
        SELECT id, User_name, Credential, RegisteredAt, Level
        FROM Users_List
        WHERE User_name = ?;
        """
        return self.execute_query(query, (username,), fetchone=True)

    # 取得單一使用者權限等級
    # 函式名稱: get_user_level
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def get_user_level(self, username):
        query = "SELECT Level FROM Users_List WHERE User_name = ?;"
        return self.execute_query(query, (username,), fetchone=True)

    # 更新單一使用者權限等級
    # 函式名稱: update_user_level
    # 作用: 更新 Users_List 內指定使用者的 Level 欄位。
    # 參數: username (any) - 函式輸入參數
    #      level (any) - 函式輸入參數
    # 回傳: any

    def update_user_level(self, username, level):
        query = "UPDATE Users_List SET Level = ? WHERE User_name = ?;"
        return self.execute_query(query, (int(level), username), commit=True)

    # 依照 username 建立或更新權限等級（無 credential 也可建立）
    # 函式名稱: upsert_user_level
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    #      level (any) - 函式輸入參數
    # 回傳: any

    def upsert_user_level(self, username, level):
        exists = self.get_user_name(username)
        if exists:
            self.update_user_level(username, level)
            return "updated"

        query = """
        INSERT INTO Users_List (User_name, Credential, RegisteredAt, Level)
        VALUES (?, NULL, DATETIME('now', 'localtime'), ?);
        """
        self.execute_query(query, (username, int(level)), commit=True)
        return "created"

    # 取得指定使用者的登入紀錄
    # 函式名稱: get_user_log
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def get_user_log(self, username):
        query = """
        SELECT * FROM Users_Log
        WHERE User_name = ?
        ORDER BY login_time DESC;
        """
        return self.execute_query(query, (username,), fetchall=True)

    # 新增使用者 session
    # 函式名稱: insert_session
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    #      session (any) - 函式輸入參數
    # 回傳: any

    def insert_session(self, username, session):
        query = """
        INSERT INTO Users_Session (User_name, Session, timestamp)
        VALUES (?, ?, STRFTIME('%s','now'));
        """
        return self.execute_query(query, (username, session), commit=True)

    # 查詢指定使用者的 session
    # 函式名稱: get_session
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def get_session(self, username):
        query = "SELECT Session FROM Users_Session WHERE User_name = ?;"
        return self.execute_query(query, (username,), fetchone=True)

    # 更新指定使用者的 session
    # 函式名稱: update_session
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    #      session (any) - 函式輸入參數
    # 回傳: any

    def update_session(self, username, session):
        query = "UPDATE Users_Session SET Session = ? WHERE User_name = ?;"
        return self.execute_query(query, (session, username), commit=True)

    # 刪除指定使用者的 session
    # 函式名稱: delete_session
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def delete_session(self, username):
        query = "DELETE FROM Users_Session WHERE User_name = ?;"
        return self.execute_query(query, (username,), commit=True)

    # 清除過期 session
    # expiry_seconds: 保留多久以內的 session，超過則刪除
    # 函式名稱: clear_expired_sessions
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: expiry_seconds (any) - 函式輸入參數
    # 回傳: any

    def clear_expired_sessions(self, expiry_seconds):
        query = """
        DELETE FROM Users_Session
        WHERE timestamp < (STRFTIME('%s','now') - ?);
        """
        return self.execute_query(query, (expiry_seconds,), commit=True)

    # 刪除指定使用者
    # 函式名稱: delete_user
    # 作用: 刪除 Users_List 內指定使用者資料。
    # 參數: username (any) - 函式輸入參數
    # 回傳: any

    def delete_user(self, username):
        query = "DELETE FROM Users_List WHERE User_name = ?;"
        return self.execute_query(query, (username,), commit=True)

    # 清空所有資料表資料
    # 函式名稱: delete_all
    # 作用: 執行資料庫查詢或更新作業。
    # 參數: 無
    # 回傳: any

    def delete_all(self):
        for query in [
            "DELETE FROM Users_Log;",
            "DELETE FROM Users_List;",
            "DELETE FROM Users_Session;",
        ]:
            self.execute_query(query, commit=True)
        return "Database cleared"


# 單獨執行此檔案時，用來測試資料庫是否能成功連線
if __name__ == "__main__":
    with DatabaseManager(db_users) as db:
        print("Database connection OK")

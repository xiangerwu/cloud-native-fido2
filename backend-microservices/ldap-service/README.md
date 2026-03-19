# ldap-service

簡單 LDAP 微服務，提供：

- LDAP / Mock 使用者查詢
- 使用者建立與權限等級更新
- 舊版相容 `POST /ldap-api`（`action` 模式）
- 建立/變更/刪除時同步更新 identity-service 的 `Users_List.Level`

## 主要路由

```http
GET  /
GET  /health
POST /ldap-api

GET  /users
GET  /users/{username}
POST /users
PATCH /users/{username}
DELETE /users/{username}
```

## `POST /ldap-api` 相容格式

Request:

```json
{
  "action": "search|create|change|delete|list",
  "username": "alice",
  "level": 2
}
```

Response（search 成功）：

```json
{
  "message": "使用者存在，已取得權限等級",
  "username": "alice",
  "level": "2",
  "source": "mock"
}
```

## 環境變數

- `ORIGIN`：CORS 白名單（逗號分隔）
- `LDAP_MOCK`：預設 `true`，未連真 LDAP 時使用 mock
- `LDAP_FORCE_CONNECT`：若為 `true`，即使 `LDAP_MOCK=true` 也嘗試連真 LDAP
- `LDAP_MOCK_USERS`：初始化 mock 使用者，例如 `demo-user:1,admin:5`
- `LDAP_HOST`、`LDAP_PORT`、`LDAP_USER`、`LDAP_PASSWORD`、`LDAP_BASE_DN`
- `IDENTITY_SERVICE_URL`：identity-service 位置（預設 `http://identity-service:5001`）
- `IDENTITY_SYNC_TIMEOUT`：同步 identity 的逾時秒數（預設 `8`）

## LDAP 使用者資料實際存放位置

- `LDAP_MOCK=true` 時：存在服務記憶體中的 `_mock_users`（容器重啟後會重置）。
- 連真 LDAP 時：存在外部 LDAP 伺服器的 `LDAP_BASE_DN` 樹下（例如 `cn=employee,ou=employee,dc=example,dc=org`）。

## 啟動

本機：

```bash
pip install -r requirements.txt
python app.py
```

Docker（在專案根目錄）：

```bash
docker compose up -d --build ldap-service
```

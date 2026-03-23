# ldap-service

LDAP 微服務，提供：

- 使用者查詢 / 建立 / 權限調整 / 刪除
- 舊版相容 `POST /ldap-api`（action 模式）
- REST 風格 `/users*` 端點
- 與 identity-service 的等級同步

## 路由

```http
GET    /
GET    /health
POST   /ldap-api

GET    /users
GET    /users/{username}
POST   /users
PATCH  /users/{username}
DELETE /users/{username}
```

## 舊版相容請求格式：`POST /ldap-api`

```json
{
  "action": "search|create|change|delete|list",
  "username": "alice",
  "level": 2
}
```

## 執行模式

- `LDAP_MOCK=true`：使用記憶體 mock（容器重啟後會重置）
- `LDAP_MOCK=false`：連接真 LDAP（依 LDAP_* 參數）

## 常用環境變數

- `ORIGIN`
- `LDAP_MOCK`
- `LDAP_FORCE_CONNECT`
- `LDAP_MOCK_USERS`（例如 `demo-user:1,admin:5`）
- `LDAP_HOST`、`LDAP_PORT`、`LDAP_USER`、`LDAP_PASSWORD`、`LDAP_BASE_DN`
- `IDENTITY_SERVICE_URL`（預設 `http://identity-service:5001`）
- `IDENTITY_SYNC_TIMEOUT`（預設 `8`）

## 同步規則

- create / change / delete 會同步到 identity-service 的 `Users_List.Level`
- 若同步失敗會回報錯誤並嘗試回滾 LDAP 變更，避免資料不一致

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（專案根目錄）

```bash
docker compose up -d --build ldap-service
```

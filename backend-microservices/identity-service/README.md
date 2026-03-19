# identity-service

資料層微服務，負責使用者資料、憑證、session、登入紀錄。

## 主要路由

### 健康檢查

```http
GET /
```

### 服務間路由（internal）

```http
GET    /internal/users
GET    /internal/users/<username>
POST   /internal/users/sync-level
DELETE /internal/users/<username>
GET    /internal/credentials/<username>
POST   /internal/credentials
GET    /internal/sessions/<username>
POST   /internal/sessions
DELETE /internal/sessions/<username>
GET    /internal/login-logs/<username>
POST   /internal/login-logs
```

### 舊版相容路由

```http
GET  /users
POST /clear
```

## 資料庫

- 預設：`Database/fido2_user.db`
- 透過 `DB_PATH` 覆寫
- `Users_List` 會自動補齊 `Level` 欄位（預設 `1`）

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（在專案根目錄）

```bash
docker compose up -d --build identity-service
```

## 備註

- `/internal/*` 屬於服務內部 API，不建議直接暴露給前端。

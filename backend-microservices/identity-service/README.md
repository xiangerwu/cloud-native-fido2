# identity-service

資料層微服務，負責：

- 使用者資料
- WebAuthn 憑證
- Session 暫存
- 登入紀錄

## 路由

### 健康檢查

```http
GET /
```

### 服務間 API（internal）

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

### 舊版相容 API

```http
GET  /users
POST /clear
```

## 資料庫

- 預設路徑：`Database/fido2_user.db`
- 可用 `DB_PATH` 覆寫
- 啟動時會自動檢查並補齊必要欄位（含 `Users_List.Level`）

## 常用環境變數

- `ORIGIN`
- `DB_PATH`
- `SSL_KEY_PATH`
- `SSL_CRT_PATH`

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（專案根目錄）

```bash
docker compose up -d --build identity-service
```

## 安全提醒

- `/internal/*` 僅供服務間呼叫，不應直接暴露給前端。

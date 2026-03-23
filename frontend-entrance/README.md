# frontend-entrance

入口前端服務（Flask），提供：

- 卡片入口頁
- 註冊 / 登入流程轉發
- 授權檢查（對接 PDP）
- LDAP 管理頁（`/ldap-admin`）

## 主要路由

```http
GET  /
GET  /health
POST /register-begin
POST /register-end
POST /login-begin
POST /login-end
GET  /whoami
POST /check_permission
GET  /ldap-admin
POST /ldap-api
GET  /rick-roll
```

## 目錄

- `app.py`：Flask 入口
- `config/global_config.py`：JWT / PDP / 通用設定
- `templates/`：頁面模板
- `static/`：CSS / JS / 圖片 / 卡片資料
- `Dockerfile`：映像建置

## 啟動（Docker Compose）

在專案根目錄執行：

```bash
docker compose up -d --build frontend-entrance
```

入口：`http://localhost:5000/`  
健康檢查：`http://localhost:5000/health`

## 常用環境變數

- `ORIGIN`
- `CORS_ORIGINS`
- `PDP_URL`
- `PDP_TIMEOUT`
- `FIDO2_JWKS`
- `FORCE_HTTPS`

可於本目錄建立 `.env` 覆寫預設值（`.env.example` 可作為範本）。

## 單獨啟動（不經 compose）

```bash
docker build -t frontend-entrance:latest .
docker run -d --name frontend-entrance -p 5000:5000 \
  -e PDP_URL=http://pdp-service:1919/ \
  frontend-entrance:latest
```

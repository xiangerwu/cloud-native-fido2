# frontend-fido2

主線前端頁面，對接 `identity-service`、`webauthn-service`、`token-service`。

## 功能

- WebAuthn 註冊/登入
- 使用者清單顯示
- 登入紀錄顯示（走 `webauthn-service /authentication/user-log`）
- 清除資料（`identity-service /clear`）
- 登出（`token-service /logout`）

> OAuth 入口按鈕目前已隱藏（保留後端相容路由）。
> 若後續啟用，前端會以隨機 `state` 發起請求，並在 `postMessage` 回傳時驗證 `origin/state` 後再建立 session cookie。

## 啟動

### 本機靜態伺服器

```bash
cd frontend-fido2
python -m http.server 5500 --bind 127.0.0.1
```

瀏覽：`http://localhost:5500/templates/index.html`

### Docker

```bash
docker build -t frontend-fido2 .
docker run -p 5500:80 frontend-fido2
```

瀏覽：`http://localhost:5500/`

## API 位址策略

- 若路徑為 `/templates/*`，直接連 `http://localhost:5001~5003`
- 其餘路徑走同源代理：
  - `/api/identity`
  - `/api/webauthn`
  - `/api/token`

## 安全規格

- Nginx 已封鎖 `/api/identity/internal/*` 直連。
- 前端不再直接請求 `identity-service /internal/login-logs/*`。

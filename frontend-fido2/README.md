# frontend-fido2

FIDO2 主前端（Nginx 靜態站），對接以下微服務：

- `identity-service`：使用者清單與資料清除
- `webauthn-service`：WebAuthn 註冊與登入驗證
- `token-service`：登入 Session、JWT 與登出

## 主要功能

- WebAuthn 註冊（`/register/begin`、`/register/finish`）
- WebAuthn 登入（`/authentication/begin`、`/authentication/finish`）
- 使用者清單顯示（`/users`）
- 登入紀錄顯示（`/authentication/user-log`）
- 清除資料（`/clear`）
- 登出（`/logout`）

> OAuth 相容按鈕目前預設隱藏（前端元素為 `d-none`），但相容流程與後端路由仍保留。

## 目錄結構

```text
frontend-fido2/
├─ Dockerfile
├─ nginx.conf
├─ templates/index.html
└─ static/
   ├─ css/style.css
   └─ js/
      ├─ script.js
      └─ web_functions.js
```

## 啟動方式

### Docker（建議）

```bash
docker compose up -d --build frontend-fido2
```

開啟：`http://localhost:5500/`

### 本機靜態伺服器（開發除錯）

```bash
cd frontend-fido2
python -m http.server 5500 --bind 127.0.0.1
```

開啟：`http://localhost:5500/templates/index.html`

## API 路由策略

- 以 Docker 運行時，Nginx 反向代理如下：
  - `/api/identity/*` -> `identity-service:5001`
  - `/api/webauthn/*` -> `webauthn-service:5002`
  - `/api/token/*` -> `token-service:5003`
- Nginx 明確阻擋：`/api/identity/internal/*`

## 注意事項

- 請確保 RP ID 與 Origin 一致，避免 WebAuthn 驗證出現 `Invalid origin in CollectedClientData`。
- 若使用 cookie session（`fido2_token`），前後端 `ORIGIN`、CORS 與 `credentials` 設定需一致。

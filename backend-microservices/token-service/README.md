# token-service

Token / JWT / JWKS / OAuth 相容微服務。

## 主要路由

### 健康檢查

```http
GET /
```

### OAuth / JWT

```http
GET  /oauth2/authorize
POST /oauth2/authorize
POST /oauth2/token
POST /oauth2/Code2Token
GET  /.well-known/jwks.json
GET  /oauth2/jwks.json
GET  /jwks.json
POST /token/fido2/exchange
GET  /oauth2/me
POST /oauth2/session
POST /logout
POST /oauth2/logout
```

### OAuth authorize 相容行為

- `GET /oauth2/authorize` 在 OAuth 模式（有帶 `source/dist/redirect_uri/state/response_type` 相關參數）會檢查必要欄位。
- 僅支援 `response_type=JWT`。
- `source`、`dist`、`redirect_uri` 會做來源白名單檢查（依 `ORIGIN`）。
- 已有有效登入 cookie 且帶 `username` 時，會直接回授權成功頁並回傳 `postMessage`。
- popup 成功回傳格式為 `postMessage({ status, token, state })`，建議 consumer 端驗證 `origin` 與 `state`。

## 金鑰

- 使用 RS256
- 優先讀取：
  - `SSL_KEY_PATH`
  - `SSL_CRT_PATH`
- 金鑰不存在時，啟動自動建立開發用 RSA key/cert

建議 Docker 使用專案根目錄 `SSL/`：

```env
SSL_KEY_PATH=/ssl/private.key
SSL_CRT_PATH=/ssl/certificate.crt
```

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（在專案根目錄）

```bash
docker compose up -d --build token-service
```

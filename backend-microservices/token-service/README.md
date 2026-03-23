# token-service

Token / JWT / JWKS / OAuth 相容微服務。

## 路由

### 健康檢查

```http
GET /
```

### OAuth / JWT 端點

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

## OAuth 相容行為

- `GET /oauth2/authorize` 會驗證必要參數（`source`、`dist`、`redirect_uri`、`state`、`response_type`）。
- 目前僅支援 `response_type=JWT`。
- popup 成功回傳：`postMessage({ status, token, state })`。
- 建議呼叫端驗證 `event.origin` 與 `state` 再接收 token。

## JWT / 金鑰

- 演算法：RS256
- 主要 claims：`sub`、`role`、`iat`、`exp`、`src`、`aud`、`iss`、`login_level`
- 可選 claims：`aaguid`、`signCount`
- 優先讀取：
  - `SSL_KEY_PATH`
  - `SSL_CRT_PATH`
- 若檔案不存在，啟動時可自動產生開發用 RSA key/cert

建議設定：

```env
SSL_KEY_PATH=/ssl/private.key
SSL_CRT_PATH=/ssl/certificate.crt
TOKEN_COOKIE_NAME=fido2_token
```

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（專案根目錄）

```bash
docker compose up -d --build token-service
```

# pdp-service

PDP（Policy Decision Point）服務，負責：

- 封裝入口註冊 / 登入流程（橋接 webauthn-service）
- 權限決策（`/authz-check`）
- LDAP 權限查詢與管理（可接 ldap-service）
- 簽發 PDP 專用 JWT

## 路由

```http
GET  /
GET  /health
POST /register-begin
POST /register-end
POST /login-begin
POST /login-end
POST /authz-check
POST /ldap-api
```

## 流程重點

- 註冊時不要求使用者先存在 LDAP。
- 註冊成功後再寫入 LDAP（已存在視為可接受結果）。
- `authz-check` 會比對目標資源與使用者權限，回傳 allow/deny。
- 權限有變化時可回傳 `reJWT` 供上游更新 cookie。

## 與其他服務關係

- webauthn-service：註冊與登入驗證
- ldap-service：查詢/建立/更新權限（優先走 `LDAP_SERVICE_URL`）
- token-service：JWT 驗證與相容流程配合

## 常用環境變數

- `ORIGIN`
- `CORS_ORIGINS`
- `PDP_TOKEN_ISSUER`
- `JWT_TRUSTED_ISSUERS`
- `FIDO2_URL`
- `OAUTH_URL`
- `LDAP_SERVICE_URL`
- `LDAP_SERVICE_TIMEOUT`
- `LDAP_MOCK`
- `SSL_KEY_PATH`
- `SSL_CRT_PATH`

完整範例見 `.env.example`。

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（專案根目錄）

```bash
docker compose up -d --build pdp-service
```

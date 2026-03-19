# pdp-service

PDP（Policy Decision Point）微服務，整合：

- WebAuthn 驗證流程代理（呼叫 `webauthn-service`）
- LDAP 權限查詢/管理（支援 `LDAP_MOCK=true`）
- 可透過 `LDAP_SERVICE_URL` 對接外部 `ldap-service`（失敗時退回本地 LDAP manager）
- 依登入結果簽發 PDP 專屬 JWT
- 授權決策 API（`/authz-check`）

## 主要路由

```http
GET  /health
POST /register-begin
POST /register-end
POST /login-begin
POST /login-end
POST /authz-check
POST /ldap-api
```

## 註冊流程（目前規格）

- `POST /register-begin`：不再要求使用者先存在於 AD，可直接開始 WebAuthn 註冊。
- `POST /register-end`：WebAuthn 註冊成功後，才寫入 LDAP/AD 名單（若已存在則視為成功）。

## 與現有微服務的關係

- 呼叫 `webauthn-service`：
  - `POST /register`
  - `POST /register/store-credential`
  - `POST /authentication/verify-username`
  - `POST /authentication/verify-credential`
- 驗證上游 JWT 時，允許多個 issuer（`JWT_TRUSTED_ISSUERS`）。
- 簽發 PDP token 的 issuer 可由 `PDP_TOKEN_ISSUER` 控制。

## 重要環境變數

- `ORIGIN`
- `CORS_ORIGINS`
- `PDP_TOKEN_ISSUER`
- `JWT_TRUSTED_ISSUERS`
- `FIDO2_URL`
- `SSL_KEY_PATH`
- `SSL_CRT_PATH`
- `LDAP_MOCK`
- `LDAP_FORCE_CONNECT`
- `LDAP_SERVICE_URL`
- `LDAP_SERVICE_TIMEOUT`

完整範例見 `.env.example`。

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（在專案根目錄）

```bash
docker compose up -d --build pdp-service
```

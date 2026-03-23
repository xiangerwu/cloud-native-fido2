# backend-microservices

此目錄包含後端 5 個微服務與共用模組：

- `identity-service`：使用者 / 憑證 / Session / 登入紀錄資料層
- `webauthn-service`：WebAuthn 註冊與登入驗證流程
- `token-service`：JWT / JWKS / OAuth 相容流程
- `ldap-service`：LDAP 使用者與權限管理（可切 mock）
- `pdp-service`：授權決策與上游流程橋接
- `shared`：共用設定與安全工具

## 啟動方式（僅後端）

在專案根目錄執行：

```bash
docker compose up --build -d identity-service webauthn-service token-service ldap-service pdp-service
```

停止：

```bash
docker compose stop identity-service webauthn-service token-service ldap-service pdp-service
```

## 服務連接埠

- identity-service：`5001`
- webauthn-service：`5002`
- token-service：`5003`
- ldap-service：`5004`
- pdp-service：`1919`

## 共用設定

- 共用模組：`shared/config.py`、`shared/security.py`、`shared/fido_server.py`
- 共用憑證：專案根目錄 `SSL/`（容器內掛載 `/ssl`）
- 常用環境變數：
  - `ORIGIN`
  - `IDENTITY_SERVICE_URL`
  - `TOKEN_SERVICE_URL`
  - `LDAP_SERVICE_URL`
  - `SSL_KEY_PATH`
  - `SSL_CRT_PATH`

## API 相容策略

各服務採「新路徑 + 舊版相容路徑」並行：

- webauthn-service：
  - 新路徑：`/register/begin`、`/register/finish`、`/authentication/begin`、`/authentication/finish`
  - 相容路徑：`/register`、`/register/store-credential`、`/authentication`、`/authentication/verify-username`、`/authentication/verify-credential`、`/authentication/user-log`
- identity-service：
  - 服務間路徑：`/internal/*`
  - 相容路徑：`/users`、`/clear`
- token-service：
  - 主要路徑：`/oauth2/token`、`/.well-known/jwks.json`、`/token/fido2/exchange`
  - 相容路徑：`/oauth2/authorize`、`/oauth2/jwks.json`、`/oauth2/Code2Token`、`/jwks.json`
- ldap-service：
  - 相容路徑：`POST /ldap-api`
  - REST 路徑：`GET /users`、`GET /users/<username>`、`POST /users`、`PATCH /users/<username>`、`DELETE /users/<username>`
- pdp-service：
  - 核心路徑：`/register-begin`、`/register-end`、`/login-begin`、`/login-end`、`/authz-check`、`/ldap-api`

## 安全邊界

- `identity-service /internal/*` 僅供服務間呼叫，不應直接暴露前端。
- 登入紀錄查詢需透過 `webauthn-service /authentication/user-log`，並驗證 `fido2_token`。

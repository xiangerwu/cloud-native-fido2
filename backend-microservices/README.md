# backend-microservices

後端微服務主體，分成五個服務：

- `identity-service`：帳號/憑證/session/登入紀錄資料層
- `webauthn-service`：WebAuthn 註冊/登入流程與舊版相容路由
- `token-service`：JWT/JWKS 與 OAuth 相容流程
- `ldap-service`：LDAP 查詢/建立/權限等級調整（含 mock 模式）
- `pdp-service`：策略決策（授權檢查）與 LDAP 權限橋接

## 啟動（backend-only）

在專案根目錄執行：

```bash
docker compose up --build -d identity-service webauthn-service token-service ldap-service pdp-service
```

停止：

```bash
docker compose stop identity-service webauthn-service token-service ldap-service pdp-service
```

## 服務與連接埠

- identity-service: `5001`
- webauthn-service: `5002`
- token-service: `5003`
- ldap-service: `5004`
- pdp-service: `1919`

## 共用設定

- 共享設定檔：`shared/config.py`
- 共用憑證目錄：專案根目錄 `SSL/`（容器內掛載為 `/ssl`）
- 主要環境變數：
  - `ORIGIN`
  - `IDENTITY_SERVICE_URL`
  - `WEBAUTHN_SERVICE_URL`
- `TOKEN_SERVICE_URL`
- `LDAP_SERVICE_URL`
- `FIDO2_URL`
  - `SSL_KEY_PATH`
  - `SSL_CRT_PATH`

## 相容路徑摘要

- webauthn-service：
  - 新路徑：`/register/begin`、`/register/finish`、`/authentication/begin`、`/authentication/finish`
  - 相容路徑：`/register`、`/register/store-credential`、`/authentication`、`/authentication/verify-username`、`/authentication/verify-credential`、`/authentication/user-log`
- identity-service：
  - 內部路徑：`/internal/*`
  - 相容路徑：`/users`、`/clear`
- token-service：
  - 新路徑：`/oauth2/token`、`/.well-known/jwks.json`、`/token/fido2/exchange`
  - 相容路徑：`/oauth2/authorize`、`/oauth2/jwks.json`、`/oauth2/Code2Token`、`/jwks.json`
- pdp-service：
  - 核心路徑：`/register-begin`、`/register-end`、`/login-begin`、`/login-end`、`/authz-check`、`/ldap-api`
  - 健康檢查：`/health`
- ldap-service：
  - 相容路徑：`POST /ldap-api`（`search/create/change/list`）
  - REST 路徑：`GET /users`、`GET /users/<username>`、`POST /users`、`PATCH /users/<username>`
  - 健康檢查：`/health`

## 安全規範（目前）

- `identity-service /internal/*` 視為服務間 API，不應直接暴露給前端。
- 登入紀錄查詢需經 `webauthn-service /authentication/user-log` 並驗證 token。

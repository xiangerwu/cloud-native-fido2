# ARCHITECTURE

## 系統拓樸

```text
frontend-fido2 (5500)
  ├─ /api/webauthn/*  -> webauthn-service (5002)
  ├─ /api/token/*     -> token-service (5003)
  └─ /api/identity/*  -> identity-service (5001)
                         (前端層已阻擋 /internal/*)

frontend-entrance (5000)
  ├─ /register-begin, /register-end
  ├─ /login-begin, /login-end
  └─ /check_permission, /ldap-api
        ↓
     pdp-service (1919)
        ↓
     ldap-service (5004)

webauthn-service (5002)
  ├─ identity-service (5001)
  ├─ token-service (5003)
  └─ ldap-service (5004)
```

## 服務責任

### identity-service

- 管理使用者、憑證、Session、登入紀錄
- 提供服務間 API：`/internal/*`
- 提供舊版相容 API：`/users`、`/clear`

### webauthn-service

- 負責 WebAuthn 註冊與登入 begin/finish
- 透過 identity-service 儲存 session/credential/log
- 向 token-service 交換登入 token
- 保留舊版相容端點（`/register`、`/authentication/*`）

### token-service

- RS256 JWT 簽發、驗證與 JWKS 提供
- 提供 OAuth 相容頁面與 token 端點
- 支援 popup 回傳 `postMessage({status, token, state})`

### ldap-service

- 管理 LDAP 使用者與等級
- 支援 mock 與真 LDAP 兩種模式
- 提供 `POST /ldap-api` 與 `/users*` REST 端點
- 建立 / 變更 / 刪除時同步 identity 使用者等級

### pdp-service

- 作為入口授權決策層（Policy Decision Point）
- 代理註冊 / 登入流程給 webauthn-service
- 呼叫 ldap-service 做權限判斷並回傳 allow / deny
- 可回傳 `reJWT` 供上游更新 cookie

## 核心流程

### WebAuthn 註冊

1. `frontend-fido2` 呼叫 `POST /api/webauthn/register/begin`
2. `webauthn-service` 建立 challenge 並儲存 session
3. 前端完成憑證建立後呼叫 `POST /api/webauthn/register/finish`
4. `webauthn-service` 驗證成功後儲存憑證，並同步使用者到 LDAP

### WebAuthn 登入

1. 前端呼叫 `POST /api/webauthn/authentication/begin`
2. 前端完成 assertion 後呼叫 `POST /api/webauthn/authentication/finish`
3. `webauthn-service` 驗證 assertion、寫入登入紀錄、向 token-service 交換 JWT
4. 回應寫入 `fido2_token` cookie

### OAuth 相容流程

1. 前端或第三方呼叫 `GET /oauth2/authorize`
2. `token-service` 呈現 OAuth WebAuthn 登入頁
3. 驗證成功後以 popup `postMessage` 回傳 `token/state`
4. 由 `/oauth2/session` 寫入 cookie，或依需求導回 `redirect_uri`

### PDP 授權流程

1. `frontend-entrance` 將 payload 與 target 傳至 `POST /authz-check`
2. `pdp-service` 查 LDAP 等級並比對 `permission.json`
3. 回傳 `allow`、`message`、`redirect_url`（必要時含 `reJWT`）

## 安全邊界

- `identity-service /internal/*` 不應直接暴露給前端。
- 登入紀錄需經 `webauthn-service /authentication/user-log` 且需有效 token。
- `RP_ID`、`ORIGIN`、部署網域必須一致，避免 WebAuthn origin 驗證失敗。

## 憑證與金鑰

- 主機目錄：`SSL/`
- 容器掛載：`/ssl`
- 主要變數：
  - `SSL_KEY_PATH=/ssl/private.key`
  - `SSL_CRT_PATH=/ssl/certificate.crt`

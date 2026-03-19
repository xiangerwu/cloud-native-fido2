# ARCHITECTURE

## 系統分層

```text
frontend-fido2 (5500)
  ├─ /api/webauthn/*  -> webauthn-service (5002)
  ├─ /api/token/*     -> token-service (5003)
  └─ /api/identity/*  -> identity-service (5001)
                         （/internal/* 已在前端層封鎖直連）

frontend-entrance (5000)
  ├─ /register-begin, /register-end
  ├─ /login-begin, /login-end
  └─ /check_permission, /ldap-api
        ↓
     pdp-service (1919)

pdp-service (1919)
  ├─ /register-begin, /register-end
  ├─ /login-begin, /login-end
  └─ /authz-check, /ldap-api
        ↓
     ldap-service (5004)
       ├─ /ldap-api
       └─ /users*
```

## 服務責任

### identity-service

- 使用者資料、憑證、session、登入紀錄的資料存取
- 提供 `internal` 端點給服務間呼叫
- 提供舊版相容端點 `/users`、`/clear`

### webauthn-service

- WebAuthn 註冊/登入 begin/finish
- 呼叫 identity-service 管理 session/credential
- 呼叫 token-service 換發 access token
- 提供相容路徑 `/authentication/user-log`

### token-service

- RS256 JWT 簽發與驗證
- JWKS 對外提供
- OAuth 相容頁面與 token 交換 API
- 啟動時可自動產生開發用 RSA key/cert
- OAuth authorize 參數檢查與來源白名單（`source/dist/redirect_uri/state`）

### pdp-service

- 封裝 WebAuthn 舊版入口（轉呼叫 webauthn-service 相容路徑）
- 依 LDAP 權限簽發 PDP token（優先透過 `LDAP_SERVICE_URL` 呼叫 ldap-service）
- 對外提供授權決策 API（`/authz-check`）
- 開發模式支援 `LDAP_MOCK=true`

### ldap-service

- 獨立 LDAP 微服務（可切換真 LDAP 與 mock）
- 提供舊版 action 介面：`POST /ldap-api`
- 提供簡化 REST 介面：`/users`、`/users/<username>`

## 主要流程

### 註冊

1. 前端呼叫 `POST /api/webauthn/register/begin`
2. webauthn-service 產生 challenge，並把 state 寫到 identity-service session
3. 前端完成 WebAuthn 建立憑證後呼叫 `POST /api/webauthn/register/finish`
4. webauthn-service 驗證並保存 credential 到 identity-service

### 登入

1. 前端呼叫 `POST /api/webauthn/authentication/begin`
2. webauthn-service 產生 assertion challenge
3. 前端完成驗證後呼叫 `POST /api/webauthn/authentication/finish`
4. webauthn-service 驗證 assertion，紀錄登入事件，向 token-service 交換 token
5. token 寫入 `fido2_token` cookie

### 查登入紀錄（安全路徑）

1. 前端呼叫 `POST /api/webauthn/authentication/user-log`
2. webauthn-service 取 cookie/bearer token 並向 token-service 驗證
3. 只允許查詢 token 對應使用者的紀錄

### OAuth（舊版 popup 相容）

1. 呼叫 `GET /api/token/oauth2/authorize`（`source/dist/redirect_uri/response_type=JWT/state`）
2. token-service 顯示 OAuth WebAuthn 登入頁，前端改由 `/api/webauthn/*` 走微服務
3. 驗證成功後由 popup 回傳 `postMessage({status, token, state})` 給 opener
4. token-service 透過 `/oauth2/session` 寫入 `fido2_token` cookie
5. 可選擇導回 `redirect_uri`；若無則直接關閉視窗
6. consumer 端需驗證 `event.origin` 與 `state`，再接受 token

### PDP 授權決策

1. 上游入口服務將使用者 payload 與目標資源傳給 `POST /authz-check`
2. pdp-service 透過 ldap-service 查 LDAP 等級並比對 `config/permission.json`
3. 若權限變更，pdp-service 回傳 `reJWT` 供上游更新 cookie
4. 回傳 `allow/redirect_url/message` 給上游執行導向或拒絕

## 憑證與金鑰

- 主機路徑：`/MicroService_Fido2/SSL`
- 容器掛載路徑：`/ssl`
- 主要環境變數：
  - `SSL_KEY_PATH=/ssl/private.key`
  - `SSL_CRT_PATH=/ssl/certificate.crt`

# webauthn-service

WebAuthn 核心流程服務，負責：

- 註冊 begin / finish
- 登入 begin / finish
- assertion 驗證與登入紀錄整合
- 舊版 API 相容

## 路由

### 健康檢查

```http
GET /
```

### 主路由

```http
POST /register/begin
POST /register/finish
POST /authentication/begin
POST /authentication/finish
```

### 舊版相容路由

```http
POST /register
POST /register/store-credential
POST /authentication
POST /authentication/verify-username
POST /authentication/verify-credential
POST /authentication/user-log
```

## 依賴服務

- identity-service：使用者 / 憑證 / session / 登入紀錄儲存
- ldap-service：註冊後同步使用者與權限
- token-service：交換或驗證 token

## 常用環境變數

- `ORIGIN`
- `RP_ID`
- `IDENTITY_SERVICE_URL`
- `TOKEN_SERVICE_URL`
- `LDAP_SERVICE_URL`
- `TOKEN_COOKIE_NAME`（預設 `fido2_token`）
- `TOKEN_COOKIE_SECURE`
- `TOKEN_COOKIE_SAMESITE`
- `SSL_KEY_PATH`
- `SSL_CRT_PATH`

## 安全重點

- `/authentication/user-log` 需有效 token（cookie 或 bearer）。
- 僅允許查詢 token 對應使用者的登入紀錄。
- 註冊完成若 LDAP 同步失敗，會回滾 identity 資料，避免資料不一致。

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（專案根目錄）

```bash
docker compose up -d --build webauthn-service
```

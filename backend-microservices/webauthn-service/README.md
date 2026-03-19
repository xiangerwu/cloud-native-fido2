# webauthn-service

WebAuthn 流程微服務，負責註冊/登入 challenge 與 assertion 驗證。

## 主要路由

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

## 與其他服務互動

- 呼叫 identity-service：
  - user / credential / session / login log
- 註冊完成後同步呼叫 ldap-service：
  - `POST /ldap-api`（action=`create`）
- 呼叫 token-service：
  - `POST /token/fido2/exchange`
  - `GET /oauth2/me`（`/authentication/user-log` 授權驗證）

## 安全重點

- `/authentication/user-log` 必須帶有效 token（cookie 或 bearer）。
- 使用者只能查詢自己的登入紀錄。
- 註冊完成若 LDAP 同步失敗，會回滾 identity 資料，避免 LDAP/DB 帳號不一致。

## 啟動

### 本機

```bash
pip install -r requirements.txt
python app.py
```

### Docker（在專案根目錄）

```bash
docker compose up -d --build webauthn-service
```

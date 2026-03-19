# MicroService_Fido2

FIDO2 / WebAuthn 微服務專案。  
目前主線包含：

- `frontend-entrance`：入口站（`http://localhost:5000`）
- `frontend-fido2`：前端頁面（`http://localhost:5500`）
- `backend-microservices/identity-service`：使用者與登入紀錄資料存取（`5001`）
- `backend-microservices/webauthn-service`：註冊/登入驗證流程（`5002`）
- `backend-microservices/token-service`：JWT/JWKS/OAuth 相容頁面（`5003`）
- `backend-microservices/ldap-service`：LDAP 查詢/建立/權限調整（`5004`）
- `backend-microservices/pdp-service`：授權決策與 LDAP 權限橋接（`1919`）

## 專案結構

```text
MicroService_Fido2/
├─ docker-compose.yml
├─ QUICK_START.md
├─ SSL/                         # 共用憑證目錄（private.key / certificate.crt）
├─ frontend-fido2/
├─ backend-microservices/
└─ original_project/            # 原始單體專案（保留參考）
```

## 啟動（完整棧）

在專案根目錄執行：

```bash
docker compose up --build -d
```

停止：

```bash
docker compose down
```

## 服務入口

- 前端：`http://localhost:5500/`
- 入口站：`http://localhost:5000/`
- identity：`http://localhost:5001/`
- webauthn：`http://localhost:5002/`
- token：`http://localhost:5003/`
- ldap：`http://localhost:5004/health`
- pdp：`http://localhost:1919/health`

## 安全邊界（目前規格）

- 前端已封鎖直接存取 `identity-service` 的 `/internal/*` 路由。
- 使用者登入紀錄需透過 `webauthn-service /authentication/user-log` 並驗證 token。
- JWT 簽章使用 RS256，金鑰路徑由 `SSL/` 目錄共用。

## 檔案索引

- 快速操作：[QUICK_START.md](/d:/Project/MicroService_Fido2/QUICK_START.md)
- 後端總覽：[backend-microservices/README.md](/d:/Project/MicroService_Fido2/backend-microservices/README.md)
- 架構說明：[backend-microservices/ARCHITECTURE.md](/d:/Project/MicroService_Fido2/backend-microservices/ARCHITECTURE.md)

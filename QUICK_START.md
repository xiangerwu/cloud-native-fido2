# QUICK START

## 1) 必要條件

- Docker Desktop（含 Docker Compose）
- 可用連接埠：`1919`、`5000`、`5001`、`5002`、`5003`、`5004`、`5500`

## 2) 憑證目錄

專案根目錄使用 `SSL/` 作為共用憑證目錄：

```text
SSL/
├─ private.key
└─ certificate.crt
```

- 若你已準備好憑證，請直接放入上述兩個檔案。
- 若缺檔案，`token-service` 啟動時可自動產生開發用 RSA key/cert（僅建議開發環境）。

## 3) 啟動完整系統

在專案根目錄執行：

```bash
docker compose up --build -d
docker compose ps
```

## 4) 主要入口

- 入口站：`http://localhost:5000/`
- FIDO2 前端：`http://localhost:5500/`
- identity-service：`http://localhost:5001/`
- webauthn-service：`http://localhost:5002/`
- token-service：`http://localhost:5003/`
- ldap-service 健康檢查：`http://localhost:5004/health`
- pdp-service 健康檢查：`http://localhost:1919/health`

## 5) 常用指令

```bash
# 查看全部服務日誌
docker compose logs -f

# 查看單一服務日誌
docker compose logs -f frontend-fido2
docker compose logs -f webauthn-service

# 停止並移除容器
docker compose down

# 僅啟動後端服務
docker compose up --build -d identity-service webauthn-service token-service ldap-service pdp-service
```

## 6) 驗收最小流程

1. 開啟 `http://localhost:5500/`
2. 完成一次 WebAuthn 註冊
3. 完成一次登入
4. 確認可讀取使用者清單與登入紀錄
5. 測試登出與清除資料

## 7) 注意事項

- 前端不可直接存取 `identity-service /internal/*`。
- 登入紀錄查詢需走 `POST /api/webauthn/authentication/user-log` 並帶有效 token。
- 正式環境請使用正式憑證、正式網域與 HTTPS。

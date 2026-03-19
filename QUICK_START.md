# QUICK START

## 1) 必要條件

- Docker Desktop（含 Docker Compose）
- 可用的 1919 / 5000 / 5001 / 5002 / 5003 / 5004 / 5500 連接埠

## 2) 憑證目錄

專案根目錄使用 `SSL/` 作為共用金鑰目錄：

```text
SSL/
├─ private.key
└─ certificate.crt
```

若檔案不存在，`token-service` 啟動時會自動產生開發用 RSA key/cert。

## 3) 啟動完整棧

在專案根目錄執行：

```bash
docker compose up --build -d
```

檢查狀態：

```bash
docker compose ps
```

## 4) 開啟系統

- 入口站：`http://localhost:5000/`
- 前端：`http://localhost:5500/`
- identity 健康檢查：`http://localhost:5001/`
- webauthn 健康檢查：`http://localhost:5002/`
- token 健康檢查：`http://localhost:5003/`
- ldap 健康檢查：`http://localhost:5004/health`
- pdp 健康檢查：`http://localhost:1919/health`

## 5) 常用指令

查看日誌：

```bash
docker compose logs -f frontend-fido2
docker compose logs -f frontend-entrance
docker compose logs -f identity-service
docker compose logs -f webauthn-service
docker compose logs -f token-service
docker compose logs -f ldap-service
docker compose logs -f pdp-service
```

停止服務：

```bash
docker compose down
```

## 6) 後端-only 模式（不啟動前端）

在專案根目錄執行：

```bash
docker compose up --build -d identity-service webauthn-service token-service ldap-service pdp-service
```

## 7) 安全重點（目前）

- 前端已阻擋 `GET /api/identity/internal/*`。
- 登入紀錄需走 `POST /api/webauthn/authentication/user-log`，且需有效 token。
- `frontend-test` 已移除，不再作為主線部署。

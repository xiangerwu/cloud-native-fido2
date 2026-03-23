# MicroService_Fido2

FIDO2 / WebAuthn 微服務專案，主線目標為：

- 保留原本專案的核心流程（註冊、登入、登入紀錄、清除資料、登出、OAuth 相容流程）
- 以微服務方式拆分部署
- 提供 Docker Compose 與 Kubernetes 兩種部署模式

## 服務組成

- `frontend-entrance`：入口站（卡片入口與 LDAP 管理頁）
- `frontend-fido2`：FIDO2 主前端
- `identity-service`：使用者、憑證、Session、登入紀錄資料層
- `webauthn-service`：WebAuthn 註冊 / 登入流程
- `token-service`：JWT / JWKS / OAuth 相容端點
- `ldap-service`：LDAP 微服務（含 mock 模式）
- `pdp-service`：授權決策與權限橋接

## 專案結構

```text
MicroService_Fido2/
├─ docker-compose.yml
├─ QUICK_START.md
├─ SSL/                        # 共用憑證目錄（private.key / certificate.crt）
├─ backend-microservices/      # 後端服務
├─ frontend-entrance/          # 入口前端
├─ frontend-fido2/             # FIDO2 前端
├─ k8s/                        # Kubernetes 部署清單
└─ kuma/                       # Kuma service mesh 設定
```

## 本機快速啟動（Docker Compose）

在專案根目錄執行：

```bash
docker compose up --build -d
```

檢查服務狀態：

```bash
docker compose ps
```

停止服務：

```bash
docker compose down
```

## 預設入口

- 入口站：`http://localhost:5000/`
- FIDO2 前端：`http://localhost:5500/`
- identity-service：`http://localhost:5001/`
- webauthn-service：`http://localhost:5002/`
- token-service：`http://localhost:5003/`
- ldap-service：`http://localhost:5004/health`
- pdp-service：`http://localhost:1919/health`

## 安全與憑證

- 共用金鑰放在 `SSL/`，容器內掛載為 `/ssl`
- cookie 名稱為 `fido2_token`
- JWT 使用 RS256
- 前端層已阻擋直接呼叫 `identity-service /internal/*`

注意：

- `SSL/private.key` 與 `SSL/certificate.crt` 屬敏感檔案，請勿上傳公開儲存庫
- 開發環境若缺金鑰，`token-service` 可自動生成開發用 RSA 憑證

## 部署文件

- 快速操作：[QUICK_START.md](./QUICK_START.md)
- 後端總覽：[backend-microservices/README.md](./backend-microservices/README.md)
- 系統架構：[backend-microservices/ARCHITECTURE.md](./backend-microservices/ARCHITECTURE.md)
- Kubernetes 部署：[k8s/README.md](./k8s/README.md)
- Kuma 設定：[kuma/README.md](./kuma/README.md)
- 部署報告：[report.md](./report.md)

## 最新 Kubernetes 狀態（2026-03-23）

- `microservice-fido2` namespace 內 7 個 deployment 皆為 `READY 1/1`
- 7 個服務 Pod 皆為 `Running`
- `identity-db-pvc` 已 `Bound`
- Ingress 已建立：`fido2.local`、`entrance.local`

注意：

- 目前 `k8s/` 清單採用「**可直接啟動**」配置，優先確保服務可運行。
- 由於環境網路限制，現行配置在 namespace 層級將 Kuma sidecar injection 設為 `disabled`。
- 若要重啟完整 Kuma sidecar/mTLS，請先完成網路路徑驗證後再分階段啟用。

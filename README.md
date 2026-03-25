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

## Kubernetes 目前預設（2026-03-24）

- `k8s/` 預設為 **image-based 部署**（GHCR `ghcr.io/xiangerwu/...:main`）。
- namespace `microservice-fido2` 預設啟用 Kuma sidecar injection：
  - `kuma.io/sidecar-injection: enabled`
  - `kuma.io/mesh: default`
- 所有核心服務 deployment 預設都有 `nodeAffinity` 排除 control-plane，避免工作負載落在 master/control-plane 節點。
- `nginx-edge` 為邊界反向代理，對外提供 `80/443` 並轉發到叢集內服務。

建議每次部署後用下列指令取得「當下真實狀態」：

```bash
kubectl get nodes -o wide
kubectl -n microservice-fido2 get deploy,po,svc,ingress -o wide
kubectl -n kuma-system get deploy,po,svc -o wide
```

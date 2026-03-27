# MicroService_Fido2

FIDO2 / WebAuthn 微服務專案。此分支目前以 Kubernetes 部署為主線，結合 Kuma service mesh、GHCR image-based 發佈流程，以及一組可本機開發的 Docker Compose 組態。

最近幾個 `k8s` 分支 commit 已把文件與部署基線往下列方向收斂：

- 改為以 GHCR 映像為主的部署流程
- 補齊 `nginx-edge` 邊界代理與 TLS 入口
- 預設排除 control-plane 節點排程
- 將 Kuma sidecar、gateway 與 mTLS 設定納入 `k8s/`
- 修正 PDP 與 WebAuthn 路徑銜接、入口前端 secure-context 檢查

## 服務組成

- `frontend-entrance`：入口站、流程轉發、LDAP 管理頁
- `frontend-fido2`：FIDO2 主前端（Nginx 靜態站）
- `identity-service`：使用者、憑證、Session、登入紀錄資料層
- `webauthn-service`：WebAuthn 註冊 / 登入流程
- `token-service`：JWT、JWKS、OAuth 相容端點
- `ldap-service`：LDAP 微服務，支援 mock 模式
- `pdp-service`：授權決策與流程橋接

## 專案結構

```text
cloud-native-fido2/
├─ README.md
├─ QUICK_START.md
├─ docker-compose.yml
├─ SSL/                         # 共用憑證
├─ backend-microservices/       # 後端微服務與 shared 模組
├─ frontend-entrance/           # 入口前端
├─ frontend-fido2/              # FIDO2 前端
├─ k8s/                         # Kubernetes 部署清單
├─ kuma/                        # Kuma 基礎配置與說明
├─ scripts/                     # 映像建置 / 打包 / 匯入工具
└─ report.md                    # 近期部署修正與成果摘要
```

## 目前部署主線

`k8s/` 目前是這個分支的主要部署入口，預設基線如下：

- namespace：`microservice-fido2`
- 映像來源：`ghcr.io/xiangerwu/cloud-native-fido2-*:main`
- 套用方式：`kubectl apply -k k8s/`
- Kuma：namespace 預設啟用 sidecar injection
- 邊界入口：`nginx-edge` 以 `hostNetwork + hostPort 80/443` 提供南北向流量入口
- 服務排程：核心 workload 預設排除 `control-plane` 節點
- 儲存：`identity-service` 使用 PVC 掛載 SQLite 資料庫

對外 host 與服務原點目前文件預設為：

- `https://fido2.local`
- `https://entrance.local`
- `https://token.local`

若你修改 host，請同步調整 `RP_ID`、Ingress / edge host、`ORIGIN` 與憑證內容，否則 WebAuthn 會因 origin 驗證不一致失敗。

## Kubernetes 快速路徑

1. 準備可拉取的映像
   使用 GitHub Actions 自動發佈，或執行 `scripts/build-images.sh` / `scripts/build-images.ps1`
2. 建立 namespace 與 TLS / SSL secret
3. 套用清單
4. 驗證 Pod、Service、Ingress 與 Kuma dataplane 狀態

常用指令：

```bash
kubectl create namespace microservice-fido2

kubectl -n microservice-fido2 create secret generic microservice-fido2-ssl \
  --from-file=private.key=SSL/private.key \
  --from-file=certificate.crt=SSL/certificate.crt

kubectl -n microservice-fido2 create secret tls microservice-fido2-tls \
  --key SSL/private.key \
  --cert SSL/certificate.crt

kubectl apply -k k8s/

kubectl -n microservice-fido2 get deploy,po,svc,ingress -o wide
kubectl -n microservice-fido2 get pods
kubectl -n kuma-system get deploy,po,svc -o wide
```

若要進一步啟用或調整 Kuma，請看 `kuma/README.md` 與 `k8s/SIDECAR_CANARY.md`。

## 本機開發路徑

專案仍保留 Docker Compose，適合本機功能驗證或單機開發：

```bash
docker compose up --build -d
docker compose ps
```

預設入口：

- 入口站：`http://localhost:5000/`
- FIDO2 前端：`http://localhost:5500/`
- identity-service：`http://localhost:5001/`
- webauthn-service：`http://localhost:5002/`
- token-service：`http://localhost:5003/`
- ldap-service：`http://localhost:5004/health`
- pdp-service：`http://localhost:1919/health`

## 近期重點修正

根據最近幾個 commit 與 `report.md`，目前已明確處理的問題包含：

- `k8s/deployments.yaml` 改為 GHCR image-based 部署
- `k8s/nginx-edge.yaml` 使用 `nginx:1.27-alpine` 並改走 Service FQDN，避免寫死 ClusterIP
- `frontend-entrance/static/js/script.js` 增加 WebAuthn secure-context 檢查與 HTTP 轉 HTTPS 保護
- `backend-microservices/pdp-service/` 修正 PDP 對 WebAuthn 的路徑轉發
- `k8s/namespace.yaml`、`k8s/kuma-meshtls-strict.yaml`、`k8s/kuma-traffic-permission-allow-namespace.yaml` 對齊目前 Kuma 預設

## 文件索引

- [QUICK_START.md](./QUICK_START.md)
- [backend-microservices/README.md](./backend-microservices/README.md)
- [frontend-entrance/README.md](./frontend-entrance/README.md)
- [frontend-fido2/README.md](./frontend-fido2/README.md)
- [k8s/README.md](./k8s/README.md)
- [k8s/SIDECAR_CANARY.md](./k8s/SIDECAR_CANARY.md)
- [kuma/README.md](./kuma/README.md)
- [report.md](./report.md)

## 注意事項

- `SSL/private.key` 與 `SSL/certificate.crt` 為敏感檔案，不應提交到公開儲存庫
- `identity-service` 目前採 SQLite + PVC，較適合開發或單副本環境
- 正式環境應使用正式 DNS、正式 TLS 憑證與 HTTPS
- 若 GHCR 套件為 private，Kubernetes 需設定 `imagePullSecrets`

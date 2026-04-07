# MicroService_Fido2

FIDO2 / WebAuthn 微服務專案。專案目前以 Kubernetes 部署為主線，結合 Kuma service mesh、GHCR image-based 發佈流程，以及一套可本機驗證的 Docker Compose 組態。

目前 repo 的部署基線已整理為：

- 應用部署集中在 `k8s/`
- Mesh、gateway、policy 與 Kuma GUI 入口集中在 `kuma/`
- 對外 HTTPS 由 `nginx-edge` 提供
- 預設以 `ghcr.io/xiangerwu/cloud-native-fido2-*:main` 作為映像來源
- 保留 `docker compose` 供本機功能驗證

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

`k8s/` 與 `kuma/` 已明確拆分：

- namespace：`microservice-fido2`
- 映像來源：`ghcr.io/xiangerwu/cloud-native-fido2-*:main`
- 應用部署：`kubectl apply -k k8s/`
- Mesh / sidecar / gateway：`kubectl apply -k kuma/`
- 邊界入口：`nginx-edge` 以 `hostNetwork + hostPort 80/443` 提供南北向流量入口
- 服務排程：核心 workload 預設排除 `control-plane` 節點
- 儲存：`identity-service` 使用 PVC 掛載 SQLite 資料庫

對外 host 與服務原點目前文件預設為：

- `https://fido2.local`
- `https://entrance.local`
- `https://token.local`

若你修改 host，請同步調整 `RP_ID`、Ingress / edge host、`ORIGIN` 與憑證內容，否則 WebAuthn 會因 origin 驗證不一致失敗。

## 流量拓樸

目前 repo 內的主要入口分工如下：

- `https://fido2.local` -> `nginx-edge` -> `frontend-fido2`
- `https://entrance.local` -> `nginx-edge` -> `frontend-entrance`
- `https://token.local` -> `nginx-edge` -> `token-service`
- `http://<master-ip>:<ingress-nodeport>/` -> `ingress-nginx` -> `kuma-system/kuma-control-plane:5681`

補充：

- `k8s/nginx-edge.yaml` 內使用 Kubernetes Service FQDN 作為 upstream，避免寫死 ClusterIP
- `kuma/kuma-gui-ingress.yaml` 目前採無 host、直接將 `/` 轉發到 `kuma-control-plane`
- `kuma/kuma-gui-ingress-backup-host.yaml` 是備用方案，改用 `kuma.local` 這類專用 host 對外暴露 GUI/API，但預設不會套用

## Kubernetes 快速路徑

1. 準備可拉取的映像
   使用 GitHub Actions 自動發佈，或執行 `scripts/build-images.sh` / `scripts/build-images.ps1`
2. 建立 namespace 與 TLS / SSL secret
3. 套用應用清單
4. 視需要再套用 Kuma 清單
5. 驗證 Pod、Service、Ingress 與 Kuma dataplane 狀態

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
kubectl apply -k kuma/

kubectl -n microservice-fido2 get deploy,po,svc,ingress -o wide
kubectl -n microservice-fido2 get pods
kubectl -n kuma-system get deploy,po,svc -o wide
kubectl -n kuma-system get ingress kuma-gui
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

根據目前 repo 內容與 `report.md`，已整理完成的部署重點包含：

- `k8s/deployments.yaml` 改為 GHCR image-based 部署
- `k8s/nginx-edge.yaml` 使用 `nginx:1.27-alpine`，以 `hostNetwork + hostPort` 提供 80/443 邊界入口
- `k8s/nginx-edge.yaml` 改走 Service FQDN upstream，避免寫死 ClusterIP
- `frontend-entrance/static/js/script.js` 增加 WebAuthn secure-context 檢查與 HTTP 轉 HTTPS 保護
- `backend-microservices/pdp-service/` 修正 PDP 對 WebAuthn 的路徑轉發
- `kuma/` 目錄已獨立承載 namespace binding、mTLS、traffic policy、gateway 與 GUI ingress 設定

## 建議閱讀順序

若你是第一次接手這個 repo，建議按下面順序看文件：

1. `README.md`：理解整體架構與入口分工
2. `QUICK_START.md`：先在本機用 Docker Compose 跑通
3. `k8s/README.md`：了解 Kubernetes 部署流程與映像準備
4. `kuma/README.md`：了解 Kuma 控制平面、GUI 入口與 mesh policy
5. `report.md`：查看近期修正背景與部署問題摘要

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

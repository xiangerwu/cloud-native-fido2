# Kubernetes 部署說明

本目錄提供 `MicroService_Fido2` 在 Kubernetes 的基礎部署清單，包含：

- Namespace
- ConfigMap
- Deployment / Service
- Ingress
- identity-service PVC

## 1) 前置條件

- 叢集可用 `kubectl` 操作
- 已安裝 Ingress Controller（例如 NGINX Ingress）
- 已可拉取或可存取下列映像（`tag` 預設 `main`）

```text
ghcr.io/xiangerwu/cloud-native-fido2-frontend-entrance:main
ghcr.io/xiangerwu/cloud-native-fido2-frontend-fido2:main
ghcr.io/xiangerwu/cloud-native-fido2-identity-service:main
ghcr.io/xiangerwu/cloud-native-fido2-webauthn-service:main
ghcr.io/xiangerwu/cloud-native-fido2-token-service:main
ghcr.io/xiangerwu/cloud-native-fido2-ldap-service:main
ghcr.io/xiangerwu/cloud-native-fido2-pdp-service:main
```

## 2) 先建立映像（image-based）

可擇一使用：

- GitHub Actions：push 到 `main` 後自動執行 `.github/workflows/publish-images.yml`
- 本機手動建置推送：

```bash
# Linux / macOS
chmod +x scripts/build-images.sh
./scripts/build-images.sh ghcr.io/xiangerwu main push
```

```powershell
# Windows PowerShell
pwsh ./scripts/build-images.ps1 -RegistryPrefix ghcr.io/xiangerwu -Tag main -Mode push
```

若 GHCR 套件是 private，請先建立 pull secret：

```bash
kubectl -n microservice-fido2 create secret docker-registry ghcr-creds \
  --docker-server=ghcr.io \
  --docker-username=<github-user> \
  --docker-password=<github-pat> \
  --docker-email=<email>
```

### DNS 不穩定時（先打包再匯入）

若 VM DNS 不穩，建議在可連網主機先打包映像，再匯入每台 K8s 節點。

```bash
# 先在可連網主機 build（不 push 也可以）
./scripts/build-images.sh ghcr.io/xiangerwu main build

# 打包成單一 tar
./scripts/package-images.sh ghcr.io/xiangerwu main bundles/cloud-native-fido2-images-main.tar
```

把 tar 傳到每台節點後，在每台節點都匯入一次：

```bash
sudo ./scripts/import-images-k8s.sh /tmp/cloud-native-fido2-images-main.tar
```

注意：叢集有多個 worker 時，若只匯入其中一台，排程到其他節點仍可能出現 `ImagePullBackOff`。

## 3) 建立憑證 Secret

先建立 namespace 與憑證 Secret：

```bash
kubectl create namespace microservice-fido2

kubectl -n microservice-fido2 create secret generic microservice-fido2-ssl \
  --from-file=private.key=SSL/private.key \
  --from-file=certificate.crt=SSL/certificate.crt

kubectl -n microservice-fido2 create secret tls microservice-fido2-tls \
  --key SSL/private.key \
  --cert SSL/certificate.crt
```

## 4) 套用清單

```bash
kubectl apply -k k8s/
```

## 5) 驗證部署

```bash
kubectl -n microservice-fido2 get pods
kubectl -n microservice-fido2 get svc
kubectl -n microservice-fido2 get ingress
```

## 6) 常見調整

- 修改 `configmap.yaml` 的 `RP_ID` 與各服務對外網域
- 修改 `ingress.yaml` 的 host 與 TLS secret
- 依你的 registry 與 tag 調整 `deployments.yaml` 的 image
- 若使用 private registry，部署中需加上 `imagePullSecrets`

## 7) Kuma 與排程預設

- `namespace.yaml` 預設已啟用 Kuma 注入（`kuma.io/sidecar-injection=enabled`）
- `kuma-meshtls-strict.yaml` 與 `kuma-traffic-permission-allow-namespace.yaml` 會一起套用，採 `MeshTLS + MeshTrafficPermission` 組合
- `kuma-gateway.yaml` 已納入 `kustomization`，但目前主線入口仍是 `nginx-edge`
- `deployments.yaml` 預設排除 control-plane 節點，確保業務工作負載跑在 worker
- `nginx-edge.yaml`：
  - 使用 `nginx:1.27-alpine`
  - 對外提供 80/443（`hostNetwork + hostPort`）
  - 反向代理 upstream 使用 Kubernetes Service FQDN（避免寫死 ClusterIP）

## 8) DNS 建議（叢集環境）

若你環境指定 CoreDNS 上游為 `192.168.21.2`，建議在 Corefile forward 區塊使用：

```txt
forward . 192.168.21.2 {
    force_tcp
    health_check 5s
}
```

變更後請重啟與檢查：

```bash
kubectl -n kube-system rollout restart deployment coredns
kubectl -n kube-system rollout status deployment coredns
kubectl -n kube-system logs deploy/coredns --tail=100
```

## 9) 重要限制

- 目前 identity-service 使用 SQLite + PVC，建議僅作單副本或開發用途。
- 正式環境建議改為外部資料庫（例如 PostgreSQL）再搭配 migration。
- `RP_ID`、Ingress host、`ORIGIN` 必須一致，否則 WebAuthn 會出現 origin 驗證失敗。

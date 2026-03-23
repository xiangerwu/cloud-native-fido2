# Kubernetes 部署說明

本目錄提供 `MicroService_Fido2` 在 Kubernetes 的可運行部署清單，包含：

- Namespace
- ConfigMap
- Deployment / Service
- Ingress
- identity-service PVC

## 1) 前置條件

- 叢集可用 `kubectl` 操作
- 已安裝 Ingress Controller（例如 NGINX Ingress）
- `k8s-cloud-master` 節點可存取專案程式碼路徑（`hostPath`）：

```text
/home/k8s-cloud-admin/cloud-native-fido2/frontend-entrance
/home/k8s-cloud-admin/cloud-native-fido2/frontend-fido2
/home/k8s-cloud-admin/cloud-native-fido2/backend-microservices/identity-service
/home/k8s-cloud-admin/cloud-native-fido2/backend-microservices/webauthn-service
/home/k8s-cloud-admin/cloud-native-fido2/backend-microservices/token-service
/home/k8s-cloud-admin/cloud-native-fido2/backend-microservices/ldap-service
/home/k8s-cloud-admin/cloud-native-fido2/backend-microservices/pdp-service
/home/k8s-cloud-admin/cloud-native-fido2/backend-microservices/shared
```

- 節點可拉取基底映像：`python:3.11-slim`、`nginx:1.27-alpine`

## 2) 建立憑證 Secret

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

## 3) 套用清單

```bash
kubectl apply -k k8s/
```

目前預設設定：

- namespace 會自動加上 `kuma.io/sidecar-injection=disabled`
- namespace 會自動綁定 `kuma.io/mesh=default`
- 會建立同 namespace 互通的 `TrafficPermission`
- 各服務 Pod 使用官方 PyPI 安裝套件（`https://pypi.org/simple`）

## 4) 驗證部署

```bash
kubectl -n microservice-fido2 get pods
kubectl -n microservice-fido2 get svc
kubectl -n microservice-fido2 get ingress
kubectl -n microservice-fido2 get pvc
```

## 5) 常見調整

- 修改 `configmap.yaml` 的 `RP_ID` 與各服務對外網域
- 修改 `ingress.yaml` 的 host 與 TLS secret
- 若改為自建映像部署，請把 `deployments.yaml` 的 `image` 與 `command/args` 改回 image-based 啟動流程
- 若要恢復 Kuma sidecar，請先確認網路與 DNS 路徑，再把 namespace 的 `kuma.io/sidecar-injection` 改回 `enabled`

## 6) 重要限制

- 目前 identity-service 使用 SQLite + PVC，建議僅作單副本或開發用途。
- 正式環境建議改為外部資料庫（例如 PostgreSQL）再搭配 migration。
- `RP_ID`、Ingress host、`ORIGIN` 必須一致，否則 WebAuthn 會出現 origin 驗證失敗。
- `hostPath` 依賴節點本機路徑，屬開發/驗證配置，不建議直接用於正式環境。

## 7) Kuma Sidecar 單服務測試

若要先用單一服務驗證 sidecar 注入，請參考：

- `k8s/SIDECAR_CANARY.md`

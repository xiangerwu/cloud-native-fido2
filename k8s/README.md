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
- 已可拉取或可存取下列映像

```text
microservice_fido2-frontend-entrance:latest
microservice_fido2-frontend-fido2:latest
microservice_fido2-identity-service:latest
microservice_fido2-webauthn-service:latest
microservice_fido2-token-service:latest
microservice_fido2-ldap-service:latest
microservice_fido2-pdp-service:latest
```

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

## 4) 驗證部署

```bash
kubectl -n microservice-fido2 get pods
kubectl -n microservice-fido2 get svc
kubectl -n microservice-fido2 get ingress
```

## 5) 常見調整

- 修改 `configmap.yaml` 的 `RP_ID` 與各服務對外網域
- 修改 `ingress.yaml` 的 host 與 TLS secret
- 依你的 registry 調整 `deployments.yaml` 的 image

## 6) 重要限制

- 目前 identity-service 使用 SQLite + PVC，建議僅作單副本或開發用途。
- 正式環境建議改為外部資料庫（例如 PostgreSQL）再搭配 migration。
- `RP_ID`、Ingress host、`ORIGIN` 必須一致，否則 WebAuthn 會出現 origin 驗證失敗。

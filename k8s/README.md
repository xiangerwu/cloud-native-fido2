# K8S 部署設定

本資料夾提供 `MicroService_Fido2` 的 Kubernetes 基礎部署設定（Namespace/Deployment/Service/Ingress）。

## 1) 先準備映像

請先把以下映像推到你的 registry，或在叢集節點可直接拉取：

- `microservice_fido2-frontend-entrance:latest`
- `microservice_fido2-frontend-fido2:latest`
- `microservice_fido2-identity-service:latest`
- `microservice_fido2-webauthn-service:latest`
- `microservice_fido2-token-service:latest`
- `microservice_fido2-ldap-service:latest`
- `microservice_fido2-pdp-service:latest`

## 2) 設定憑證與 TLS

專案根目錄已提供共用憑證資料夾 `SSL/`，請先建立 K8S Secret：

```bash
kubectl create namespace microservice-fido2
kubectl -n microservice-fido2 create secret generic microservice-fido2-ssl \
  --from-file=private.key=SSL/private.key \
  --from-file=certificate.crt=SSL/certificate.crt

kubectl -n microservice-fido2 create secret tls microservice-fido2-tls \
  --key SSL/private.key \
  --cert SSL/certificate.crt
```

若你不想直接使用 `SSL/` 檔案，也可以改用 `secret-template.yaml` 手動填值後再 `kubectl apply -f`。

## 3) 套用部署

```bash
kubectl apply -k k8s/
```

## 4) 檢查狀態

```bash
kubectl -n microservice-fido2 get pods
kubectl -n microservice-fido2 get svc
kubectl -n microservice-fido2 get ingress
```

## 5) 重要提醒

- 目前 identity-service 仍使用 SQLite，因此使用 `identity-db-pvc` 單副本模式。
- `RP_ID`、Ingress host、`ORIGIN` 請改成你的正式網域，避免 WebAuthn origin 驗證失敗。

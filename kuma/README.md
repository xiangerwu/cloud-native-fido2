# Kuma 設定說明

本目錄提供 `MicroService_Fido2` 的 Kuma 專用配置。所有 mesh、sidecar injection、mTLS、traffic policy 與 gateway 清單都集中在這裡，和 `k8s/` 的應用部署清單分開管理。

## 1) 安裝 Kuma 控制平面

```bash
helm repo add kuma https://kumahq.github.io/charts
helm repo update
helm upgrade --install kuma kuma/kuma --namespace kuma-system --create-namespace
```

## 2) 套用基礎配置

```bash
kubectl apply -k kuma/
```

會建立或調整：

- `Mesh`：`default`
- `Mesh` mTLS（builtin CA）
- namespace `microservice-fido2` 的 mesh 綁定與 sidecar injection（`default` mesh）
- `MeshTLS` strict policy
- 同 namespace 互通的 `MeshTrafficPermission`（先採寬鬆策略）
- `MeshGateway`、`MeshGatewayInstance`、`MeshHTTPRoute`、`MeshTCPRoute`

## 3) 重新啟動工作負載

```bash
kubectl -n microservice-fido2 rollout restart deploy
```

## 4) 驗證注入狀態

```bash
kubectl -n microservice-fido2 get pods
kubectl -n microservice-fido2 get dataplanes
```

## 5) 下一步建議

- 依服務依賴拆分 `MeshTrafficPermission`（例如 `webauthn -> identity/token/ldap`）
- mTLS 穩定後再逐步收斂跨服務連線白名單
- 保留 Ingress 作為南北向入口，Kuma 專注管理東西向流量

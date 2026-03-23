# Kuma 設定說明

本目錄提供 `MicroService_Fido2` 的 Kuma 初始配置，採兩階段導入：

1. 先完成 sidecar 注入與 mesh 綁定
2. 再逐步開啟 mTLS 與細粒度授權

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
- namespace `microservice-fido2` 的 mesh 綁定與 sidecar injection（`default` mesh）
- 同 namespace 互通的 `TrafficPermission`（先採寬鬆策略）

## 3) 重新啟動工作負載

```bash
kubectl -n microservice-fido2 rollout restart deploy
```

## 4) 驗證注入狀態

```bash
kubectl -n microservice-fido2 get pods
kubectl -n microservice-fido2 get dataplanes
```

## 5) 開啟 mTLS（第二階段）

```bash
kubectl apply -f kuma/mesh-mtls.yaml
```

建議先確認流量正常，再切換到更嚴格策略。

## 6) 下一步建議

- 依服務依賴拆分 `TrafficPermission`（例如 `webauthn -> identity/token/ldap`）
- mTLS 穩定後再逐步收斂跨服務連線白名單
- 保留 Ingress 作為南北向入口，Kuma 專注管理東西向流量

# Kuma 設定

本目錄提供 `MicroService_Fido2` 的 Kuma 基礎配置，目標是先完成 sidecar 注入與 mesh 綁定，再逐步開啟 mTLS。

## 1) 安裝 Kuma 控制平面

```bash
helm repo add kuma https://kumahq.github.io/charts
helm repo update
helm upgrade --install kuma kuma/kuma --namespace kuma-system --create-namespace
```

## 2) 套用基礎配置（不強制 mTLS）

```bash
kubectl apply -k kuma/
```

此步驟會做三件事：

- 將 `microservice-fido2` namespace 綁定到 `fido2-mesh`
- 啟用 namespace sidecar injection
- 建立同 namespace 內互通的 `TrafficPermission`

## 3) 重新啟動現有 Pod（讓 sidecar 生效）

```bash
kubectl -n microservice-fido2 rollout restart deploy
```

## 4) 驗證 sidecar 注入

```bash
kubectl -n microservice-fido2 get pods
kubectl -n microservice-fido2 get dataplanes
```

## 5) 開啟 mTLS（可選，建議第二階段）

先確認服務在 mesh 內穩定，再啟用：

```bash
kubectl apply -f kuma/mesh-mtls.yaml
```

## 6) 下一步（建議）

- 將 `allow-microservice-fido2-namespace` 拆成細粒度規則（例如 `webauthn -> identity/token/ldap`）。
- 再把 namespace 內橫向流量從「全開」逐步收斂。

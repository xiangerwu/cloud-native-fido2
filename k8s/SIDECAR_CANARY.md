# Kuma Sidecar Canary 測試文件

本文件用於在 `microservice-fido2` 先對「單一服務」測試 sidecar 注入，不一次影響全系統。

## 目標

- 僅對 1 個 deployment 測試 sidecar
- 驗證功能與健康檢查是否正常
- 若異常可快速回滾

建議先測：`token-service`（依賴較少、健康檢查簡單）

## 前置確認

```bash
kubectl -n kuma-system get pods
kubectl -n microservice-fido2 get deploy,pods
kubectl -n microservice-fido2 get dataplanes.kuma.io
```

確認點：

- Kuma control plane 為 `Running`
- 專案服務目前穩定
- 了解目前 namespace 預設是否為 `kuma.io/sidecar-injection=enabled`

## Canary 注入方式（只針對單一服務）

若 `kuma/namespace-mesh-binding.yaml` 已讓 namespace 預設為 `enabled`，要做 canary 建議先將 namespace 改成 `disabled`，再只對單一 deployment 啟用：

```bash
kubectl label namespace microservice-fido2 kuma.io/sidecar-injection=disabled --overwrite
```

針對目標 deployment（以 `token-service` 為例）加註解：

```bash
kubectl -n microservice-fido2 patch deploy token-service \
  --type merge \
  -p '{"spec":{"template":{"metadata":{"annotations":{"kuma.io/sidecar-injection":"enabled"}}}}}'
```

重啟 deployment：

```bash
kubectl -n microservice-fido2 rollout restart deploy/token-service
kubectl -n microservice-fido2 rollout status deploy/token-service --timeout=300s
```

## 驗證項目

### 1) Pod 是否有 sidecar

```bash
kubectl -n microservice-fido2 get pods -l app=token-service -o jsonpath='{range .items[*]}{.metadata.name}{" => "}{.spec.containers[*].name}{"\n"}{end}'
```

預期應包含 `kuma-sidecar`。

### 2) Kuma dataplane 是否出現

```bash
kubectl -n microservice-fido2 get dataplanes.kuma.io
```

預期會看到 token-service 對應 dataplane。

### 3) 服務健康與功能

```bash
kubectl -n microservice-fido2 get pod -l app=token-service -o wide
kubectl -n microservice-fido2 logs -l app=token-service --all-containers --tail=200
```

可再用既有流程驗證：

- `webauthn-service` 呼叫 token API 是否正常
- 登入 token 流程是否可完成

### 4) GUI 驗證

Kuma GUI 應開始看得到 `token-service` dataplane 與流量資訊。

## 回滾流程

若測試異常，立即取消單服務注入：

```bash
kubectl -n microservice-fido2 patch deploy token-service \
  --type merge \
  -p '{"spec":{"template":{"metadata":{"annotations":{"kuma.io/sidecar-injection":"disabled"}}}}}'

kubectl -n microservice-fido2 rollout restart deploy/token-service
kubectl -n microservice-fido2 rollout status deploy/token-service --timeout=300s
```

再確認：

```bash
kubectl -n microservice-fido2 get pods -l app=token-service -o jsonpath='{range .items[*]}{.metadata.name}{" => "}{.spec.containers[*].name}{"\n"}{end}'
kubectl -n microservice-fido2 get dataplanes.kuma.io
```

若要恢復「全 namespace 預設注入」：

```bash
kubectl label namespace microservice-fido2 kuma.io/sidecar-injection=enabled --overwrite
```

## 分階段擴大建議

當 `token-service` 穩定後，依序測：

1. `webauthn-service`
2. `pdp-service`
3. `identity-service`
4. `frontend-entrance`
5. `ldap-service`
6. `frontend-fido2`

每次只開 1 個服務，驗證完成再進下一個。

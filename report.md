# 部署問題、修正方式與目前成果報告

日期：2026-03-24  
專案：`MicroService_Fido2`

## 1) 已確認與已修正問題

### 問題 A：Kubernetes 嘗試拉取不存在的本地映像名稱
- 現象：`ImagePullBackOff`，目標映像為 `docker.io/library/microservice_fido2-*:latest`
- 原因：部署清單仍引用本地 compose 命名，非可拉取 registry 映像
- 修正：`k8s/deployments.yaml` 全面改為 GHCR 映像（`ghcr.io/xiangerwu/cloud-native-fido2-*:main`）

### 問題 B：邊界代理設定不穩定（寫死 ClusterIP）
- 現象：service 重新建立後，`nginx-edge` upstream 可能失效
- 原因：`proxy_pass` 直接寫死服務 ClusterIP
- 修正：`k8s/nginx-edge.yaml` 改為 Kubernetes Service FQDN：
  - `frontend-fido2.microservice-fido2.svc.cluster.local`
  - `frontend-entrance.microservice-fido2.svc.cluster.local`
  - `token-service.microservice-fido2.svc.cluster.local`

### 問題 C：`nginx-edge` 容器映像誤設
- 現象：`nginx-edge` deployment 使用了前端映像
- 原因：先前清單調整時 image 欄位被帶錯
- 修正：`k8s/nginx-edge.yaml` 改為 `nginx:1.27-alpine`

### 問題 D：服務路由與 WebAuthn 流程路徑不一致
- 現象：註冊/登入流程出現 404 或流程中斷
- 修正：
  - `backend-microservices/pdp-service/app.py`：PDP 對 WebAuthn 轉發路徑改為標準 begin/finish
  - `backend-microservices/pdp-service/config/global_config.py`：修正 URL join，避免雙斜線或拼接錯誤

### 問題 E：前端在非安全情境呼叫 WebAuthn
- 現象：`WebAuthn create 錯誤: SecurityError/DOMException: The operation is insecure`
- 修正：`frontend-entrance/static/js/script.js` 新增 secure-context 檢查與 HTTP->HTTPS 導轉保護

### 問題 F：排程不應落在 control-plane
- 目標：業務服務不佔用 master/control-plane
- 修正：`k8s/deployments.yaml` 與 `k8s/nginx-edge.yaml` 均採 `nodeAffinity` 排除 `node-role.kubernetes.io/control-plane`

## 2) 目前設定基線

- 部署模式：image-based（GHCR）
- 命名空間：`microservice-fido2`
- Mesh：Kuma（`namespace.yaml` 預設 `kuma.io/sidecar-injection=enabled`）
- 對外入口：
  - Ingress（`fido2.local` / `entrance.local`）
  - `nginx-edge`（host 80/443）
- CoreDNS 上游策略（建議）：`forward . 192.168.21.2 { force_tcp; health_check 5s }`

## 3) 這次同步更新檔案

- `README.md`
- `k8s/README.md`
- `k8s/SIDECAR_CANARY.md`
- `k8s/nginx-edge.yaml`
- `report.md`

## 4) 目前成果摘要

- 清單與文件已對齊「Kuma + image-based + worker-only scheduling」方向
- 已移除 `nginx-edge` 對 ClusterIP 的硬編碼，降低 service IP 漂移風險
- 已補齊 WebAuthn 安全情境檢查與 PDP/WebAuthn 路由一致性
- 文件已改為可重現的檢查方式（命令導向），不再使用容易過期的單次狀態快照

## 5) 尚待環境層驗證（非程式碼）

- Worker 節點到外網（GHCR、PyPI）連通性
- Worker 節點到 DNS 伺服器 `192.168.21.2:53`（TCP）可達性
- Kuma gateway/control-plane 在該叢集網路路徑下的長時間穩定性

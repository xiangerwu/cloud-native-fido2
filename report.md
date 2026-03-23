# 部署問題與解決報告

日期：2026-03-23  
專案：`MicroService_Fido2`

## 1) 問題與解決方式

### 問題 A：Kubernetes 無法拉取專案自訂映像
- 現象：
  - 多個服務 `ImagePullBackOff`
  - 嘗試拉取 `docker.io/library/microservice_fido2-*:latest` 失敗
- 原因：
  - 這些映像是專案本地命名，不存在公開 registry
- 解決：
  - 將 `k8s/deployments.yaml` 調整為可直接運行模式：
    - 使用 `python:3.11-slim` / `nginx:1.27-alpine`
    - 以 `hostPath` 掛載專案程式碼
    - 啟動時安裝相依套件並啟動服務

### 問題 B：`identity-service` PVC Pending
- 現象：
  - `identity-db-pvc` 長時間 `Pending`
- 原因：
  - 叢集無預設 StorageClass 與可用 PV
- 解決：
  - 建立靜態 PV `identity-db-pv` 並成功綁定 PVC
  - `identity-db-pvc` 轉為 `Bound`

### 問題 C：Pod 內 DNS / 套件安裝失敗
- 現象：
  - `pip` 無法解析或連線套件來源
- 原因：
  - 叢集 DNS 路徑在該環境不穩定，且 mesh 注入路徑增加複雜度
- 解決：
  - deployment 設定 `dnsPolicy: None` 與 `dnsConfig`
  - nameserver 加入 `192.168.21.2`
  - 補齊 `searches` 確保 service 短名可解析
  - 套件來源固定官方 PyPI：`https://pypi.org/simple`
  - 加入 `hostAliases`（`pypi.org` / `files.pythonhosted.org`）

### 問題 D：Kuma sidecar 導致服務啟動不穩
- 現象：
  - sidecar 注入後，部分服務持續重啟或探針失敗
- 解決：
  - 現階段先把 namespace 設為 `kuma.io/sidecar-injection: disabled`
  - 保留 mesh 與 policy 物件，讓後續可分階段恢復 sidecar

### 問題 E：`identity-service` 程式碼被 DB 掛載路徑覆蓋
- 現象：
  - `ModuleNotFoundError: Database.db_manager`
- 原因：
  - PVC 掛在 `/app/Database`，覆蓋到原本程式碼檔
- 解決：
  - DB 路徑改為 `/data/fido2_user.db`
  - PVC 掛載改為 `/data`

### 問題 F：`frontend-entrance` readiness 長期不通過
- 現象：
  - deployment 長時間 `0/1`
- 原因：
  - 啟動時 pip 安裝耗時，probe 太早執行
  - `FORCE_HTTPS=true` 影響健康檢查路徑
- 解決：
  - 拉長 readiness/liveness 初始延遲
  - `FORCE_HTTPS` 改為 `false`

## 2) 目前成果（最終狀態）

`microservice-fido2` namespace 內：

- Deployments：7/7 `READY 1/1`
- Pods：7/7 `Running`
- Services：7 個 ClusterIP 全建立
- Ingress：`microservice-fido2-ingress` 已建立
- PVC：`identity-db-pvc` 已 `Bound`

## 3) 已更新文件與設定

- 根目錄文件：
  - `README.md`（新增最新 Kubernetes 狀態與限制說明）
- Kubernetes 文件：
  - `k8s/README.md`（更新為現行可運行配置）
- Kubernetes 清單：
  - `k8s/deployments.yaml`
  - `k8s/namespace.yaml`
  - `k8s/kustomization.yaml`
  - `k8s/kuma-traffic-permission-allow-namespace.yaml`

## 4) 後續建議

1. 生產環境建議改回 image-based 部署（CI 建映像 + registry），避免 runtime pip 安裝。  
2. 若要恢復 Kuma sidecar/mTLS，建議逐服務分批開啟並做連通性驗證。  
3. `identity-service` 建議改外部資料庫（PostgreSQL/MySQL）取代 SQLite + hostPath/PV 組合。  

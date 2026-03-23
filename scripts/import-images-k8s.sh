#!/usr/bin/env bash
set -euo pipefail

# 用法:
#   sudo ./scripts/import-images-k8s.sh /path/to/cloud-native-fido2-images-main.tar
#
# 說明:
#   依節點實際 runtime 匯入映像，優先使用 k3s/k8s 常見的 ctr 路徑。

TAR_PATH="${1:-}"
if [[ -z "${TAR_PATH}" ]]; then
  echo "請提供 tar 檔路徑，例如:"
  echo "  sudo ./scripts/import-images-k8s.sh /tmp/cloud-native-fido2-images-main.tar"
  exit 1
fi

if [[ ! -f "${TAR_PATH}" ]]; then
  echo "找不到檔案: ${TAR_PATH}"
  exit 1
fi

if command -v k3s >/dev/null 2>&1; then
  echo ">>> 使用 k3s ctr 匯入"
  k3s ctr images import "${TAR_PATH}"
elif command -v ctr >/dev/null 2>&1; then
  echo ">>> 使用 containerd ctr 匯入 (namespace=k8s.io)"
  ctr -n k8s.io images import "${TAR_PATH}"
elif command -v docker >/dev/null 2>&1; then
  echo ">>> 使用 docker 匯入"
  docker load -i "${TAR_PATH}"
else
  echo "找不到可用的容器 runtime 匯入工具 (k3s/ctr/docker)。"
  exit 1
fi

echo "完成: ${TAR_PATH}"

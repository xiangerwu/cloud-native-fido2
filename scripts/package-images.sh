#!/usr/bin/env bash
set -euo pipefail

# 用法:
#   ./scripts/package-images.sh [registry_prefix] [tag] [output_tar]
# 範例:
#   ./scripts/package-images.sh ghcr.io/xiangerwu main bundles/cloud-native-fido2-images-main.tar

REGISTRY_PREFIX="${1:-ghcr.io/xiangerwu}"
TAG="${2:-main}"
OUTPUT_TAR="${3:-bundles/cloud-native-fido2-images-${TAG}.tar}"

mkdir -p "$(dirname "${OUTPUT_TAR}")"

declare -a IMAGES=(
  "${REGISTRY_PREFIX}/cloud-native-fido2-frontend-entrance:${TAG}"
  "${REGISTRY_PREFIX}/cloud-native-fido2-frontend-fido2:${TAG}"
  "${REGISTRY_PREFIX}/cloud-native-fido2-identity-service:${TAG}"
  "${REGISTRY_PREFIX}/cloud-native-fido2-webauthn-service:${TAG}"
  "${REGISTRY_PREFIX}/cloud-native-fido2-token-service:${TAG}"
  "${REGISTRY_PREFIX}/cloud-native-fido2-ldap-service:${TAG}"
  "${REGISTRY_PREFIX}/cloud-native-fido2-pdp-service:${TAG}"
)

for image in "${IMAGES[@]}"; do
  if ! docker image inspect "${image}" >/dev/null 2>&1; then
    echo "找不到本機映像: ${image}"
    echo "請先執行 build（scripts/build-images.sh ... build 或 push）。"
    exit 1
  fi
done

echo ">>> 打包映像到 ${OUTPUT_TAR}"
docker save "${IMAGES[@]}" -o "${OUTPUT_TAR}"
echo "完成: ${OUTPUT_TAR}"

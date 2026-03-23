#!/usr/bin/env bash
set -euo pipefail

# 用法:
#   ./scripts/build-images.sh [registry_prefix] [tag] [build|push]
# 範例:
#   ./scripts/build-images.sh ghcr.io/xiangerwu main push

REGISTRY_PREFIX="${1:-ghcr.io/xiangerwu}"
TAG="${2:-main}"
MODE="${3:-push}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if ! command -v docker >/dev/null 2>&1; then
  echo "找不到 docker 指令，請先安裝 Docker。"
  exit 1
fi

if [[ "${MODE}" != "build" && "${MODE}" != "push" ]]; then
  echo "MODE 只接受 build 或 push，收到: ${MODE}"
  exit 1
fi

declare -a SERVICES=(
  "cloud-native-fido2-frontend-entrance|${ROOT_DIR}/frontend-entrance|${ROOT_DIR}/frontend-entrance/Dockerfile"
  "cloud-native-fido2-frontend-fido2|${ROOT_DIR}/frontend-fido2|${ROOT_DIR}/frontend-fido2/Dockerfile"
  "cloud-native-fido2-identity-service|${ROOT_DIR}/backend-microservices|${ROOT_DIR}/backend-microservices/identity-service/Dockerfile"
  "cloud-native-fido2-webauthn-service|${ROOT_DIR}/backend-microservices|${ROOT_DIR}/backend-microservices/webauthn-service/Dockerfile"
  "cloud-native-fido2-token-service|${ROOT_DIR}/backend-microservices|${ROOT_DIR}/backend-microservices/token-service/Dockerfile"
  "cloud-native-fido2-ldap-service|${ROOT_DIR}/backend-microservices|${ROOT_DIR}/backend-microservices/ldap-service/Dockerfile"
  "cloud-native-fido2-pdp-service|${ROOT_DIR}/backend-microservices|${ROOT_DIR}/backend-microservices/pdp-service/Dockerfile"
)

for spec in "${SERVICES[@]}"; do
  IFS='|' read -r image_name context_path dockerfile_path <<<"${spec}"
  image_ref="${REGISTRY_PREFIX}/${image_name}:${TAG}"

  echo ">>> build ${image_ref}"
  docker build -t "${image_ref}" -f "${dockerfile_path}" "${context_path}"

  if [[ "${MODE}" == "push" ]]; then
    echo ">>> push  ${image_ref}"
    docker push "${image_ref}"
  fi
done

echo "完成，模式=${MODE}，tag=${TAG}"

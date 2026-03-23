param(
    [string]$RegistryPrefix = "ghcr.io/xiangerwu",
    [string]$Tag = "main",
    [string]$OutputTar = "bundles/cloud-native-fido2-images-main.tar"
)

# 用法:
#   pwsh ./scripts/package-images.ps1 -RegistryPrefix ghcr.io/xiangerwu -Tag main -OutputTar bundles/cloud-native-fido2-images-main.tar

$ErrorActionPreference = "Stop"

$images = @(
    "$RegistryPrefix/cloud-native-fido2-frontend-entrance:$Tag",
    "$RegistryPrefix/cloud-native-fido2-frontend-fido2:$Tag",
    "$RegistryPrefix/cloud-native-fido2-identity-service:$Tag",
    "$RegistryPrefix/cloud-native-fido2-webauthn-service:$Tag",
    "$RegistryPrefix/cloud-native-fido2-token-service:$Tag",
    "$RegistryPrefix/cloud-native-fido2-ldap-service:$Tag",
    "$RegistryPrefix/cloud-native-fido2-pdp-service:$Tag"
)

foreach ($img in $images) {
    docker image inspect $img | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "找不到本機映像: $img`n請先執行 build（scripts/build-images.ps1 ... -Mode build 或 push）。"
    }
}

$outDir = Split-Path -Parent $OutputTar
if (-not [string]::IsNullOrWhiteSpace($outDir)) {
    New-Item -ItemType Directory -Path $outDir -Force | Out-Null
}

Write-Host ">>> 打包映像到 $OutputTar"
docker save $images -o $OutputTar
if ($LASTEXITCODE -ne 0) {
    throw "docker save 失敗"
}

Write-Host "完成: $OutputTar"

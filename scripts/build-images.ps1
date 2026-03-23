param(
    [string]$RegistryPrefix = "ghcr.io/xiangerwu",
    [string]$Tag = "main",
    [ValidateSet("build", "push")]
    [string]$Mode = "push"
)

# 用法:
#   pwsh ./scripts/build-images.ps1 -RegistryPrefix ghcr.io/xiangerwu -Tag main -Mode push

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot

$services = @(
    @{ Name = "cloud-native-fido2-frontend-entrance"; Context = Join-Path $root "frontend-entrance"; Dockerfile = Join-Path $root "frontend-entrance/Dockerfile" },
    @{ Name = "cloud-native-fido2-frontend-fido2"; Context = Join-Path $root "frontend-fido2"; Dockerfile = Join-Path $root "frontend-fido2/Dockerfile" },
    @{ Name = "cloud-native-fido2-identity-service"; Context = Join-Path $root "backend-microservices"; Dockerfile = Join-Path $root "backend-microservices/identity-service/Dockerfile" },
    @{ Name = "cloud-native-fido2-webauthn-service"; Context = Join-Path $root "backend-microservices"; Dockerfile = Join-Path $root "backend-microservices/webauthn-service/Dockerfile" },
    @{ Name = "cloud-native-fido2-token-service"; Context = Join-Path $root "backend-microservices"; Dockerfile = Join-Path $root "backend-microservices/token-service/Dockerfile" },
    @{ Name = "cloud-native-fido2-ldap-service"; Context = Join-Path $root "backend-microservices"; Dockerfile = Join-Path $root "backend-microservices/ldap-service/Dockerfile" },
    @{ Name = "cloud-native-fido2-pdp-service"; Context = Join-Path $root "backend-microservices"; Dockerfile = Join-Path $root "backend-microservices/pdp-service/Dockerfile" }
)

foreach ($svc in $services) {
    $image = "$RegistryPrefix/$($svc.Name):$Tag"
    Write-Host ">>> build $image"
    docker build -t $image -f $svc.Dockerfile $svc.Context
    if ($LASTEXITCODE -ne 0) {
        throw "Build failed: $image"
    }

    if ($Mode -eq "push") {
        Write-Host ">>> push  $image"
        docker push $image
        if ($LASTEXITCODE -ne 0) {
            throw "Push failed: $image"
        }
    }
}

Write-Host "完成，模式=$Mode，tag=$Tag"

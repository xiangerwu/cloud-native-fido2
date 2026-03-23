# SSL 目錄說明

此目錄存放微服務共用的私鑰與憑證：

- `private.key`
- `certificate.crt`

## 掛載規則

- Docker Compose 會掛載到容器內 `/ssl`
- Kubernetes 會以 Secret 掛載到 `/ssl`

對應環境變數：

- `SSL_KEY_PATH=/ssl/private.key`
- `SSL_CRT_PATH=/ssl/certificate.crt`

## 建議

- `private.key` 與 `certificate.crt` 屬敏感檔案，不要提交到公開儲存庫。
- 正式環境建議使用正式 CA 憑證與集中式金鑰管理（例如 KMS / Vault）。

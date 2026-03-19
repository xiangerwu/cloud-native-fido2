# SSL

此目錄供微服務共用金鑰與憑證：

- `private.key`
- `certificate.crt`

Docker Compose 會將此目錄掛載到容器內 `/ssl`，並透過：

- `SSL_KEY_PATH=/ssl/private.key`
- `SSL_CRT_PATH=/ssl/certificate.crt`

正式環境請改用正式憑證與安全的金鑰管理流程。

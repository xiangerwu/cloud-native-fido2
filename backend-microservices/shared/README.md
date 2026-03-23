# shared

`shared/` 是後端微服務共用模組，避免在各服務重複維護設定與安全邏輯。

## 目錄內容

- `config.py`
  - 共用環境變數解析
  - `RP_ID`、`ORIGIN`、cookie、SSL 路徑等預設值
- `fido_server.py`
  - FIDO2 server 建立輔助函式
- `security.py`
  - 安全相關工具（來源檢查、字串處理等）

## 使用原則

- 多個服務透過 `from shared.config import ...` 讀取共同設定。
- 同一類安全檢查優先放在 `shared`，避免每個服務各自實作。

## 憑證路徑慣例

建議在所有服務統一設定：

- `SSL_KEY_PATH=/ssl/private.key`
- `SSL_CRT_PATH=/ssl/certificate.crt`

可讓 Docker Compose 與 Kubernetes 配置維持一致。

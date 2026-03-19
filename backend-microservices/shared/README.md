# shared

`shared/` 提供各微服務共用的設定與工具模組。

## 主要檔案

- `config.py`：環境變數與預設值（RP、ORIGIN、JWT、cookie、SSL 路徑等）
- `fido_server.py`：FIDO2 相關輔助
- `security.py`：安全相關工具函式

## 共享重點

- 三個服務都透過 `shared.config` 取得共同設定。
- SSL 金鑰路徑可統一使用：
  - `SSL_KEY_PATH=/ssl/private.key`
  - `SSL_CRT_PATH=/ssl/certificate.crt`

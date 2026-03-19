# frontend-entrance

整合版本的入口前端（由 `web_entrance` 整理而來）。
目前統一透過專案根目錄 `docker-compose.yml` 啟動（已整合 `pdp-service`）。

## 目錄
- `app.py`：Flask 入口
- `templates/`：頁面模板
- `static/`：前端資源（含整合後圖片、CSS、JS）
- `config/global_config.py`：PDP 與 JWT 相關設定
- `Dockerfile`：映像建置
## 啟動（Docker Compose）
在專案根目錄執行：

```powershell
docker compose up -d --build frontend-entrance
```

啟動後預設連到 `http://localhost:5000`  
健康檢查：`http://localhost:5000/health`

## 可調整環境變數
- `RP_ID`（預設 `localhost`）
- `ORIGIN`（預設 `http://localhost:5000`）
- `CORS_ORIGINS`（預設 `http://localhost:5000,http://localhost:5500`）
- `PDP_URL`（預設 `http://pdp-service:1919/`）
- `PDP_TIMEOUT`（預設 `25`）
- `FIDO2_JWKS`（預設 `http://token-service:5003/oauth2/jwks.json`）
- `FORCE_HTTPS`（預設 `false`）

可在同資料夾新增 `.env` 覆蓋。

## 只用 Dockerfile 啟動
```powershell
docker build -t frontend-entrance:latest .
docker run -d --name frontend-entrance -p 5000:5000 -e PDP_URL=http://pdp-service:1919/ frontend-entrance:latest
```

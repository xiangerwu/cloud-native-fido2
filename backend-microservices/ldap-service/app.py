import os

from flask import Flask
from flask_cors import CORS
from routes.ldap import ldap_bp


# 函式名稱: _cors_origins
# 作用: 解析 CORS 來源設定並回傳允許清單。
# 參數: 無
# 回傳: any

def _cors_origins():
    raw = os.getenv("ORIGIN", "http://localhost:5000,http://localhost:5500")
    origins = [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]
    if not origins:
        origins = ["http://localhost:5000"]
    return origins


app = Flask(__name__)
CORS(app, origins=_cors_origins(), supports_credentials=True)
app.register_blueprint(ldap_bp)


# 函式名稱: home
# 作用: 回傳 ldap-service 基本服務資訊。
# 參數: 無
# 回傳: any

@app.get("/")
def home():
    return {"service": "ldap-service", "status": "ok"}, 200


# 函式名稱: health
# 作用: 回傳服務健康檢查狀態。
# 參數: 無
# 回傳: any

@app.get("/health")
def health():
    return {"service": "ldap-service", "status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5004, debug=False)

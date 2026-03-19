import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from flask import Flask
from flask_cors import CORS
from routes.register import register_bp
from routes.authentication import authentication_bp


# 函式名稱: _cors_origins
# 作用: 解析 CORS 來源設定並回傳允許清單。
# 參數: 無
# 回傳: any

def _cors_origins():
    raw = os.getenv("ORIGIN", "http://localhost:5500,http://localhost:5000,http://localhost:5003")
    origins = [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]
    if not origins:
        origins = ["http://localhost:5500"]
    return origins


app = Flask(__name__)
CORS(app, origins=_cors_origins(), supports_credentials=True)
app.register_blueprint(register_bp)
app.register_blueprint(authentication_bp)


# 函式名稱: home
# 作用: 渲染首頁並帶入目前登入狀態。
# 參數: 無
# 回傳: any

@app.get("/")
def home():
    return {"service": "webauthn-service", "status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002, debug=False)

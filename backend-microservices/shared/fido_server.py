import os
from fido2.server import Fido2Server
from fido2.webauthn import PublicKeyCredentialRpEntity


# 函式名稱: build_fido2_server
# 作用: 建立 FIDO2 Server 並設定 RP 與來源驗證。
# 參數: 無
# 回傳: any

def build_fido2_server():
    rp_id = os.getenv("RP_ID", "localhost")
    rp_name = os.getenv("RP_NAME", "Microservice FIDO2")
    rp = PublicKeyCredentialRpEntity(id=rp_id, name=rp_name)
    return Fido2Server(rp, attestation="direct")

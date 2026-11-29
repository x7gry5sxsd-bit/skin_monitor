# xonchain.py — служебная страница для исследования «тестовые переводы в кошельки корейских бирж до листинга».
#   Только чтение: пересылает запрос в Etherscan API V2 с ключом из переменной ETHERSCAN_KEY (ключ не покидает Render).
#   /onchain?t=STATS_TOKEN&chainid=1&module=account&action=tokentx&address=0x…&page=1&offset=100&sort=desc
#   Разрешены только module=account|token|logs и action=tokentx|txlist|tokennfttx|getLogs|tokeninfo. Ничего не торгует.
import os, requests
from flask import jsonify, request
import mm_scanner as mm

KEY = os.getenv("ETHERSCAN_KEY", "").strip()
OK_MOD = {"account", "token", "logs"}
OK_ACT = {"tokentx", "txlist", "tokennfttx", "getLogs", "tokeninfo"}

@mm.app.route("/onchain")
def onchain():
    if not (mm.STATS_TOKEN and request.args.get("t") == mm.STATS_TOKEN):
        return "forbidden", 403
    if not KEY:
        return jsonify({"ошибка": "нет ETHERSCAN_KEY в переменных Render"}), 400
    p = {k: v for k, v in request.args.items() if k != "t"}
    if p.get("module") not in OK_MOD or p.get("action") not in OK_ACT:
        return jsonify({"ошибка": "разрешены только чтение: module account/token/logs"}), 400
    p["apikey"] = KEY
    try:
        r = requests.get("https://api.etherscan.io/v2/api", params=p, timeout=30)
        return jsonify(r.json())
    except Exception as e:
        return jsonify({"ошибка": str(e)[:200]}), 502

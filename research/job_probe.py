"""Какие источники данных доступны с серверов GitHub (код ответа, время, кусок ответа)."""
import json, os, time, requests
URLS = {
    "gate_candles": "https://api.gateio.ws/api/v4/futures/usdt/candlesticks?contract=BTC_USDT&interval=1h&limit=3",
    "gate_contracts": "https://api.gateio.ws/api/v4/futures/usdt/contracts?limit=1",
    "gate_contract_stats": "https://api.gateio.ws/api/v4/futures/usdt/contract_stats?contract=BTC_USDT&interval=1h&limit=2",
    "gate_announcements": "https://www.gate.io/api/v4/announcements?lang=en&limit=1",
    "binance_spot_api": "https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=2",
    "binance_spot_api_alt": "https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=2",
    "binance_futures_api": "https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1h&limit=2",
    "binance_archive": "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2025-01.zip",
    "binance_announcements": "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=161&pageNo=1&pageSize=5",
    "okx_announcements": "https://www.okx.com/api/v5/support/announcements?annType=announcements-delistings",
    "okx_candles": "https://www.okx.com/api/v5/market/history-candles?instId=BTC-USDT&bar=1H&limit=2",
    "bybit_candles": "https://api.bybit.com/v5/market/kline?category=linear&symbol=BTCUSDT&interval=60&limit=2",
    "telegram_web": "https://t.me/s/binance_announcements",
    "upbit": "https://api.upbit.com/v1/market/all",
    "coingecko": "https://api.coingecko.com/api/v3/ping",
    "fng_history": "https://api.alternative.me/fng/?limit=2",
}
def main(out):
    os.makedirs(out, exist_ok=True); res = {}
    for k, u in URLS.items():
        t = time.time()
        try:
            r = requests.get(u, timeout=25, headers={"User-Agent": "Mozilla/5.0"})
            res[k] = {"code": r.status_code, "ms": int((time.time() - t) * 1000), "bytes": len(r.content), "head": r.text[:200] if "zip" not in u else ""}
        except Exception as e:
            res[k] = {"code": None, "error": f"{type(e).__name__}: {str(e)[:150]}"}
    json.dump(res, open(os.path.join(out, "probe.json"), "w"), ensure_ascii=False, indent=1)

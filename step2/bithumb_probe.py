from lib import *
for u in ("https://api.bithumb.com/public/assetsstatus/ALL","https://api.bithumb.com/public/assetsstatus/multichain/ALL","https://api.bithumb.com/public/ticker/ALL_KRW","https://api.bithumb.com/v1/status/wallet","https://api.bithumb.com/v1/notices?count=20","https://api.upbit.com/v1/status/wallet","https://api.gateio.ws/api/v4/wallet/currency_chains?currency=XRP","https://api.gateio.ws/api/v4/spot/currencies"):
    try:
        r = S.get(u, timeout=30); print("\n", u, r.status_code, len(r.text), r.text[:500])
        if "assetsstatus/ALL" in u and r.status_code == 200: d = r.json().get("data") or {}; print("ввод закрыт, вывод открыт:", [c for c, v in d.items() if v.get("deposit_status") == 0 and v.get("withdrawal_status") == 1][:60]); print("ввод открыт, вывод закрыт:", [c for c, v in d.items() if v.get("deposit_status") == 1 and v.get("withdrawal_status") == 0][:60]); print("оба закрыты", sum(v.get("deposit_status") == 0 and v.get("withdrawal_status") == 0 for v in d.values()), "из", len(d))
        if "spot/currencies" in u and r.status_code == 200:
            d = r.json(); a = [x["currency"] for x in d if x.get("deposit_disabled") and not x.get("withdraw_disabled") and not x.get("delisted")]; b = [x["currency"] for x in d if not x.get("deposit_disabled") and x.get("withdraw_disabled") and not x.get("delisted")]; fu = {x["name"][:-5] for x in contracts()}
            print("Gate: закрыт только ввод", len(a), [c for c in a if c in fu][:40], "| закрыт только вывод", len(b), [c for c in b if c in fu][:40], "| оба", sum(bool(x.get("deposit_disabled") and x.get("withdraw_disabled") and not x.get("delisted")) and x["currency"] in fu for x in d))
    except Exception as e: print(u, repr(e)[:200])

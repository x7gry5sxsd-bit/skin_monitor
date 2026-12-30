"""И5. Новость, ожидание, реакция. Слова записаны до цен."""
from slib import *
import html, re
GOOD = r"partner|integrat|launch(es|ed)?\b|mainnet|upgrade|adopt|approv|buyback|buy back|burn|raises|raised|invest|acquir|etf|record high|all-time high|milestone|expands|support(s|ed)? for|will list|to list|listed on|listing|airdrop|staking|партн[её]р|интеграц|запуст|инвест|одобр|листинг|рекорд|выкуп|сжиг"
BAD = r"hack|exploit|drain|stolen|attack|breach|lawsuit|sued|sues|charges|fraud|scam|rug|delist|halt|suspend|outage|bug|vulnerab|insolv|bankrupt|liquidat|dump|investigat|probe|sanction|ban(s|ned)?\b|crash|plunge|unlock|взлом|украд|атак|иск|мошен|делист|приостан|уязвим|банкрот|расследов|обвал"
nm, P, W, Q = build(); lc, ok, s7 = Q["lc"], Q["ok"], Q["s7"]; N = lc.shape[1]; ix = {c: i for i, c in enumerate(nm)}; f24, m24 = market(lc, ok, 24); f1, m1 = market(lc, ok, 1); m1 = np.nan_to_num(m1); f2 = fwd(lc, 1)-lc
V = "https://data.binance.vision/data/futures/um/monthly/fundingRate"; MO = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)][:-1]; NF = (ts(2026, 12, 1)-T0)//3600; FU = np.zeros_like(lc)
def fz(a):
    i, m = a; b = get(f"{V}/{nm[i]}USDT/{nm[i]}USDT-fundingRate-{m}.zip", raw=True, tries=4)
    if not b: return i, None
    f = zipfile.ZipFile(io.BytesIO(b)); return i, [l.split(",") for l in f.read(f.namelist()[0]).decode().splitlines()]
got = 0
for r in pmap(fz, [(i, m) for i in range(len(nm)) for m in MO], 32):
    if not r or r[1] is None: continue
    got += 1
    for p in r[1]:
        try: h = (int(p[0])//1000+60)//3600-T0//3600; FU[r[0], h-1] += float(p[2])                # выплата в 08:00 достаётся тому, кто держал час 07–08
        except Exception: pass
print("файлов фандинга", got, "среднее |ставки| в сутки %.3f%%" % (100*np.abs(FU[:, :NF]).sum()/np.isfinite(lc[:, :NF]).sum()*24), flush=True)
cf = np.concatenate([np.zeros((len(nm), 1)), np.cumsum(FU, 1)], 1);

f24 = np.full_like(lc, np.nan); f24[:, :-25] = np.expm1(lc[:, 24:-1]-lc[:, :-25])-(cf[:, 25:-1]-cf[:, 1:-25]); m24 = np.array([np.nanmedian(f24[ok[:, t], t]) if ok[:, t].sum() > 40 and np.isfinite(f24[ok[:, t], t]).sum() > 20 else np.nan for t in range(N)])
R = json.load(gzip.open("step2/out/news_get/news.json.gz", "rt")); E = []; STOP = {"AI", "US", "SEC", "ETF", "CEO", "NFT", "THE", "ID", "IO", "IP", "ME", "G", "C", "D", "S", "T", "W", "USD", "UK", "EU", "BTC", "ETH", "NOT", "ONE", "HOT", "NEW", "GAS"}
for ch, Z in R.items():
    if ch in ("whale_alert_io", "NewListingsFeed", "WatcherGuru"): continue
    for t, x in Z:
        x = html.unescape(x); c = {a for a in re.findall(r"[\$#\(]([A-Z0-9]{2,10})\b", x)} & set(ix)
        if not c or len(c) > 3: continue
        g, b = bool(re.search(GOOD, x, re.I)), bool(re.search(BAD, x, re.I))
        for k in c: E.append((t, k, 1 if g and not b else -1 if b and not g else 0, ch))
E.sort(); print("сообщений о монетах", len(E), "хороших", sum(e[2] > 0 for e in E), "плохих", sum(e[2] < 0 for e in E)); by = collections.defaultdict(list); [by[e[1]].append(e) for e in E]; A = []
for c, z in by.items():
    if c in STOP: continue
    i = ix[c]; tm = np.array([e[0] for e in z]); last = {1: 0, -1: 0}
    for e in z:
        if e[2] == 0 or e[0]-last[e[2]] < 86400: continue
        last[e[2]] = e[0]; h = (e[0]-T0)//3600                                  # новость внутри часа h: реакция = закрытие h+1 к закрытию h−1; решение на закрытии h+1
        if h >= NF-26 or h < 760 or not np.isfinite(lc[i, h-73]+lc[i, h-1]) or h+26 >= N or not ok[i, h+1] or not np.isfinite(f24[i, h+1]): continue
        n24 = ((tm > e[0]-86400) & (tm <= e[0]+3600)).sum(); n7 = ((tm > e[0]-8*86400) & (tm <= e[0]-86400)).sum()/7; r = lc[i, h+1]-lc[i, h-1]-(m1[h] if np.isfinite(m1[h]) else 0)-(m1[h-1] if np.isfinite(m1[h-1]) else 0)
        A.append((h+1, e[2], r/s7[i, h+1]/math.sqrt(2/24), (lc[i, h-1]-lc[i, h-73])/s7[i, h-1]/math.sqrt(3), math.log((n24+1)/(n7+1)), 100*(f24[i, h+1]-m24[h+1]), i, s7[i, h+1]))
A = np.array(A); print("событий", len(A)); h, tone, rea, pre, att, y = A[:, :6].T; D = h//24; a25 = h < SPLIT
def show(nmz, k, sg=1):
    if k.sum() < 20: print("  ", nmz, "мало", k.sum()); return
    v = sg*y[k]; p1, p2 = sg*y[k & a25], sg*y[k & ~a25]; print("   %s: n %d, ход за 24 ч сверх рынка %+.2f%% (в ожидаемую сторону), медиана %+.2f, t %.2f; 2025 %+.2f, 2026 %+.2f (t %.2f, n %d)" % (nmz, k.sum(), v.mean(), np.median(v), ct(v, D[k]), p1.mean() if len(p1) else 0, p2.mean() if len(p2) else 0, ct(p2, D[k & ~a25]) if len(p2) > 10 else float("nan"), len(p2)))
g, b = tone > 0, tone < 0; print("сама новость двигает: первый час в обычных ходах, хорошая %+.2f, плохая %+.2f; |реакция| %.2f" % (rea[g].mean(), rea[b].mean(), abs(rea).mean()))
print("=== И5 ==="); show("1 хорошее не растит (реакция ≤ 0) → вниз", g & (rea <= 0), -1); show("  для сравнения: хорошее растит (> 1) → дальше вниз", g & (rea > 1), -1); show("2 плохое не роняет (реакция ≥ 0) → вверх", b & (rea >= 0)); show("  для сравнения: плохое роняет (< −1) → вверх", b & (rea < -1)); show("3 ожидание: до хорошей росло (> 1 обычного) → вниз", g & (pre > 1), -1); show("  хорошая без ожидания", g & (pre <= 1), -1); show("4 внимание втрое выше обычного → вниз", att > math.log(3), -1)
dg, db = y[g & (rea > 0)].mean()-y[g & (rea <= 0)].mean(), y[b & (rea >= 0)].mean()-y[b & (rea < 0)].mean(); print("   разность «пошло − не пошло»: хорошие %+.2f, плохие %+.2f" % (dg, db))
print("5 что связано с дальнейшим ходом (2026 | 2025), ранговая связь и t по дням:"); 
for nmz, v in (("тон", tone), ("реакция", rea), ("ожидание", pre), ("внимание", att), ("реакция против тона", rea*tone)):
    o = [];
    for k in (~a25, a25): bb, t = slope_t(rankdata(y[k])/k.sum(), rankdata(v[k])/k.sum(), D[k]); o.append("%+.3f (t %.2f)" % (bb, t))
    print("   ", nmz, " | ".join(o))
print("6 размах после новости: |ход| 24 ч к обычному: внимание высокое %.2f, обычное %.2f" % (np.median((abs(y)/100/A[:, 7])[att > math.log(3)]), np.median((abs(y)/100/A[:, 7])[att <= math.log(3)])))

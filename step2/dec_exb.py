"""Экзамен Б: 30 других моментов, заголовки только там, где я их не помню (с 02.2026). Остальное только цифры."""
from dec_exlib import *
def momb(A):
    r = np.random.default_rng(SEED+5); L = []
    while len(L) < 30:
        e, y0, y1 = [("y22", 2022, 2022), ("old", 2023, 2024), ("new", 2025, 2026), ("new", 2026, 2026)][r.integers(4)]; y = int(r.integers(y0, y1+1)); m = int(r.integers(1, 13))
        if (y in (2022, 2023, 2025) and m < 3) or (y in (2022, 2024, 2026) and m > 11): continue
        t = ts(y, m, int(r.integers(1, 27)), int(r.integers(0, 24)))
        if all(abs(t-x[1]) >= 6*86400 for x in A) and all(abs(t-x[1]) >= 12*86400 for x in L): L.append((e, t))
    return L
fetch(RUNF, "dec_feat", "data"); fetch(RUNN, "dec_news", "data"); Z = eras(); A = moments(Z); L = momb(A); r = np.random.default_rng(SEED+7); L = [L[i] for i in r.permutation(len(L))]; NEWS0 = ts(2026, 2, 10)
NW = json.loads(gzip.decompress(np.load(glob.glob("data/**/news.npz", recursive=True)[0])["raw"].tobytes())); CG = json.load(open("step2/out/cg/cg.json"))
def nt(s):
    try: return ts(int(s[:4]), int(s[5:7]), int(s[8:10]), int(s[11:13] or 0) if len(s) > 12 and s[11:13].isdigit() else 23)
    except Exception: return 0
NW = [x for x in NW if x[1] != "cointelegraph" and not (x[1] == "theblock" and x[0][:4] == "2026") and len(x[2]) > 15]; NT = np.array([nt(x[0]) for x in NW]); o = np.argsort(NT); NW = [NW[i] for i in o]; NT = NT[o]; print("заголовков", len(NW))
ENG = {"near", "optimism", "harmony", "gas", "mask", "blur", "stacks", "flow", "celo", "ontology", "sushi", "waves", "compound", "maker", "curve", "synthetix", "render", "the", "vine", "act", "people", "cat", "turbo", "slerf", "portal", "pixel", "ace", "beam", "jup", "omni", "super", "hook", "magic", "high", "id", "edu", "key", "combo", "amb", "ark", "ray", "safe", "move", "me", "trump", "fun", "home", "sign", "open", "barter", "arc", "red", "form", "bless", "river", "clo", "power", "giggle", "zest"}
def names(c):
    b = c.lstrip("0123456789") if c[:4] in ("1000", "1000") else c; x = CG.get(b) or {}; i = (x.get("id") or "").lower(); tk = b.lower(); return i, tk
def hits(slug, i, tk):
    s = "-"+slug.lower()+"-"; t = f"-{tk}-" in s and len(tk) >= 3 and tk not in ENG; n = len(i) >= 3 and f"-{i}-" in s and (i not in ENG or f"-{tk}-" in s or any(f"-{i}-{w}" in s for w in ("price", "protocol", "network", "coin", "token", "crypto"))); return t or n
BAD = "ftx|sbf|bankman|alameda|terra|luna|ust|do-kwon|celsius|3ac|three-arrows|voyager|blockfi|silvergate|svb|signature|credit-suisse|binance|coinbase|kraken|bybit|okx|upbit|bithumb|kucoin|huobi|gemini|robinhood|blackrock|grayscale|fidelity|ark|vaneck|microstrategy|strategy|saylor|metaplanet|trump|biden|harris|powell|warsh|hassett|gensler|atkins|warren|milei|musk|tesla|vitalik|buterin|cz|zhao|justin-sun|arthur-hayes|cathie|genius|clarity|mica|merge|shapella|dencun|pectra|fusaka|halving|halvening|ordinals|inscriptions|runes|hamster|world-cup|olympics|super-bowl|israel|iran|ukraine|russia|china|japan|korea|hong-kong|venezuela|greenland|el-salvador|germany|mt-gox|genesis|dcg|sec|cftc|doj|fomc|cpi|powell|jackson-hole|polymarket|kalshi|circle|ripple|paypal|stripe|visa|jpmorgan|goldman|morgan-stanley|citi|standard-chartered|bernstein|peter-schiff|peter-brandt|plan-b|tom-lee|bitmine|sharplink|hyperliquid|pump-fun|friend-tech|eigenlayer|worldcoin|altman|openai|nvidia|deepseek|claude|chatgpt|spacex"
def clean(slug, i="", tk=""):
    s = "-"+slug.lower()+"-"
    for w in sorted({i, tk} - {""}, key=len, reverse=True): s = s.replace(f"-{w}-", "-ОНА-")
    s = re.sub(r"-(%s)(?=-)" % BAD, "-[имя]", s); s = re.sub(r"-(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec|q[1-4]|monday|friday|christmas|thanksgiving|new-year)(?=-)", "-[дата]", s); s = re.sub(r"\d{4,}k?|\d+k(?=-)", "#", s)
    for c in RX: s = s.replace(f"-{c}-", "-[монета]-")
    return s.strip("-").replace("-", " ")[:110]
RX = sorted({(x.get("id") or "") for k, x in CG.items() if (x.get("mc") or 0) > 3e7 and len(x.get("id") or "") > 3 and x.get("id") not in ENG | {"bitcoin", "ethereum"}} | {k.lower() for k, x in CG.items() if (x.get("mc") or 0) > 3e7 and len(k) >= 3 and k.lower() not in ENG | {"btc", "eth", "usdt", "one", "for", "not", "new", "any", "all", "top", "sun", "win", "now", "just", "core", "base", "real", "link", "dot", "ape", "sand"}} | {"solana", "sol", "xrp", "cardano", "ada", "dogecoin", "doge", "shiba-inu", "shib", "chainlink", "polkadot"}, key=len, reverse=True)
P = lambda x, d=0: "—" if not np.isfinite(x) else f"{x:+.{d}f}"
KEY = []; print("\nСТОЛБЦЫ: № | ход % за 1д 3д 7д 30д | от максимума 30д %, от минимума 30д % | дневной размах % | к средней за 50д % | оборот суток к среднему за 30д | открытые позиции % за 1д, 7д | вошли за сутки % всех позиций | в убытке 5%+: лонги %, шорты % | толпа лонг/шорт и её сдвиг за 3д % | премия б.п. | фандинг за 7д % (плюс — лонги платят) | возраст дней (потолок данных) | место по обороту | цена 10 7 5 4 3 2 1 дней назад в % от нынешней")
for q, (e, t) in enumerate(L):
    z = Z[e]; h = int((t-int(z["T0"]))//3600); H = z["H"]; c = H[:, 3].astype(float); nm = [str(x) for x in z["names"]]; b = nm.index("BTC"); S_, i0 = pick(z, h, np.random.default_rng(SEED+500+q)); rr = lambda i, w: 100*(c[i, h]/c[i, h-w]-1) if h-w >= 0 else np.nan; rk = {i: k+1 for k, i in enumerate(i0[np.argsort(-np.nan_to_num(z["q"][i0, h-167:h+1]).sum(1))])}; KEY.append(dict(m=q+1, era=e, t=int(t), h=h, coins=[nm[i] for i in S_]))
    sma = lambda i: 100*(c[i, h]/np.nanmean(c[i, max(0, h-1199):h+1])-1); u = i0; ab = np.mean([sma(i) > 0 for i in u]); r1_, r7_, r30_ = ([rr(i, w) for i in u] for w in (24, 168, 720)); oi = z["oi"].astype(float); uo = lambda i, w: 100*(oi[i, h]/oi[i, h-w]-1)
    print(f"\n### М{q+1}. Рынок: биткоин 1д {P(rr(b,24),1)} 7д {P(rr(b,168),1)} 30д {P(rr(b,720))}, от максимума 50д {100*(c[b,h]/np.nanmax(c[b,max(0,h-1199):h+1])-1):.0f}%, к средней 50д {P(sma(b))}% | средняя монета 1д {P(np.nanmedian(r1_),1)} 7д {P(np.nanmedian(r7_),1)} 30д {P(np.nanmedian(r30_))} | выше своей средней {100*ab:.0f}% монет из {len(u)} | взлётов ≥25% за сутки {100*np.mean(np.array(r1_)>=25):.0f}% | позиции по рынку 7д {P(np.nanmedian([uo(i,168) for i in u]))}% | толпа лонг/шорт {np.nanmedian(z['lsr'][u,h]):.2f} | премия {np.nanmedian(z['prem'][u,h]):+.1f}")
    news = t >= NEWS0
    a, w = np.searchsorted(NT, [t-2*86400, t-3600]); g = [NW[k] for k in range(a, w) if re.search(r"bitcoin|btc|crypto|market|altcoin|fed|etf|whale|liquidat", NW[k][2])]; rg = np.random.default_rng(SEED+q); g = [g[k] for k in sorted(rg.choice(len(g), min(8, len(g)), replace=False))] if g else []
    (print("Новости рынка: "+" · ".join(clean(x[2]) for x in g[:5])) if g and news else None)
    for k, i in enumerate(S_):
        fb = lambda w: z["cf"][i, h+1]-z["cf"][i, h+1-w]; qq = np.nan_to_num(z["q"][i]); tb = np.nansum(z["tb"][i, h-23:h+1].astype(float)*qq[h-23:h+1])/max(qq[h-23:h+1].sum(), 1); hh, ll = np.nanmax(H[i, 1, h-719:h+1]), np.nanmin(H[i, 2, h-719:h+1]); ag = int(np.isfinite(c[i, :h+1]).sum()//24); lr = z["lsr"][i].astype(float)
        print(f"{k+1}| {P(rr(i,24))} {P(rr(i,72))} {P(rr(i,168))} {P(rr(i,720))} | {100*(c[i,h]/hh-1):.0f} {P(100*(c[i,h]/ll-1))} | {100*z['s7'][i,h]:.0f} | {P(sma(i))} | ×{qq[h-23:h+1].sum()/max(qq[max(0,h-719):h+1].sum()/30,1):.1f} | {P(uo(i,24))} {P(uo(i,168))} | {100*z['W7'][i,h]:.0f} | {100*z['W0'][i,h]:.0f} {100*z['W1'][i,h]:.0f} | {lr[h]:.2f} {P(100*(lr[h]/lr[h-72]-1))} | {P(z['prem'][i,h],1)} | {P(100*fb(168),2)} | {ag} | {rk.get(i,0)} | "+" ".join(f"{100*(c[i,h-24*w]/c[i,h]-1):+.0f}" for w in (10, 7, 5, 4, 3, 2, 1)))
        i_, tk = names(nm[i]); a, w = np.searchsorted(NT, [t-7*86400, t-3600]); g = [NW[x] for x in range(a, w) if hits(NW[x][2], i_, tk)]
        if g and news: print(f"   о ней за 7 дней {len(g)}: "+" · ".join(clean(x[2], i_, tk) for x in g[-3:]))
json.dump(KEY, gzip.open("give/keyb.json.gz", "wt"), ensure_ascii=False); print("\nключ сохранён во вложении, моментов", len(KEY))

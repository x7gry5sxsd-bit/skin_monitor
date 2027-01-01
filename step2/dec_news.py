"""Заголовки прошлых лет из открытых карт сайтов (адрес статьи = её заголовок, дата рядом). Сайты, которые закрыли это роботам ИИ, не беру."""
from lib import *
import re
SITES = {"cryptopotato": "https://cryptopotato.com", "newsbtc": "https://www.newsbtc.com", "ambcrypto": "https://ambcrypto.com", "utoday": "https://u.today", "theblock": "https://www.theblock.co", "cointelegraph": "https://cointelegraph.com", "bitcoinist": "https://bitcoinist.com", "decrypt": "https://decrypt.co", "dailyhodl": "https://dailyhodl.com", "cryptoslate": "https://cryptoslate.com", "cryptobriefing": "https://cryptobriefing.com", "blockworks": "https://blockworks.co", "cryptonews": "https://cryptonews.com", "coingape": "https://coingape.com", "finbold": "https://finbold.com"}
def g(u):
    for k in range(4):
        try:
            r = S.get(u, timeout=40)
            if r.status_code == 200: return r.content.decode("utf-8", "ignore")
            if r.status_code in (403, 404, 410): return None
        except Exception: pass
        time.sleep(2+2*k)
def allowed(t):
    """общий запрет или запрет роботам Anthropic на весь сайт → не беру"""
    cur, bad = [], False; last = False
    for l in (t or "").splitlines():
        l = l.split("#")[0].strip()
        if not l: continue
        k, _, v = l.partition(":"); k = k.strip().lower(); v = v.strip()
        if k == "user-agent": cur = (cur if last else [])+[v.lower()]; last = True; continue
        last = False
        if k == "disallow" and v == "/" and any(a == "*" or "anthropic" in a or "claude" in a for a in cur): bad = True
    return not bad
O = []
for s, b in SITES.items():
    rb = g(b+"/robots.txt"); ok = allowed(rb); print(s, "robots", "да" if ok else "НЕТ — не беру", flush=True)
    if not ok or rb is None: continue
    maps = re.findall(r"(?im)^sitemap:\s*(\S+)", rb) or [b+"/sitemap_index.xml", b+"/sitemap.xml"]; seen, L = set(), []
    for m in maps[:6]:
        t = g(m)
        if not t: continue
        for u in re.findall(r"<loc>\s*(.*?)\s*</loc>", t):
            if re.search(r"post[-_]sitemap|post_type_post|sitemap/post|sitemap\.xml\?page|sitemap-post|post-\d+|articles?[-_/]|/news|wp-sitemap-posts-post", u) and u not in seen and not re.search(r"/(es|fr|de|tr|ru|pt|it|ja|ko|vi|id|ar|nl|pl|cn|zh)[/.]", u): seen.add(u); L.append(u)
    print("   карт", len(maps), "файлов статей", len(L), L[:2], flush=True)
    def one(u):
        t = g(u); o = []
        if not t: return o
        for x in re.findall(r"<url>(.*?)</url>", t, re.S):
            a, d = re.search(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", x), re.search(r"<(?:news:publication_date|lastmod)>\s*(\d{4}-\d\d-\d\dT?\d*:?\d*)", x)
            if a and d: o.append((d.group(1), a.group(1).rstrip("/").split("/")[-1][:180]))
        return o
    R = [x for r in pmap(one, L[:400], 4) for x in (r or [])]; y = collections.Counter(x[0][:4] for x in R); print("   статей", len(R), dict(sorted(y.items())), R[:1], flush=True); O += [(x[0], s, x[1]) for x in R]
os.makedirs("data", exist_ok=True); O.sort(); json.dump(O, gzip.open("data/news.json.gz", "wt"), ensure_ascii=False); np.savez("data/news.npz", raw=np.frombuffer(open("data/news.json.gz", "rb").read(), np.uint8)); print("всего", len(O))

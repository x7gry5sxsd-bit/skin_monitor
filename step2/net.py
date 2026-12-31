"""Симулятор сетей: стакан Gate по 0,1 с, очередь, задержка, комиссии. Правила — PREREG_NET.md."""
import gzip, math, os, sys
import numpy as np, numba as nb
A = "https://download.gatedata.org/futures_usdt"; DS = 864000; MK, TK = 2e-4, 5e-4
@nb.njit(cache=True)
def parse(b):
    """строки «время,set|make|take,цена,размер,…» → время×10, действие, цена, размер"""
    n = 0
    for c in b: n += c == 10
    n += 1; T = np.zeros(n, np.int64); K = np.zeros(n, np.int8); P = np.zeros(n); Q = np.zeros(n); i = 0; r = 0; L = len(b)
    while i < L:
        t = 0; d = -1
        while i < L and b[i] != 44:
            if b[i] == 46: d = 0
            elif d < 1:
                t = t*10 + b[i]-48
                if d == 0: d = 1
            i += 1
        T[r] = t if d == 1 else t*10; i += 1; K[r] = {115: 0, 109: 1, 116: 2}.get(b[i], 9)
        while i < L and b[i] != 44: i += 1
        i += 1
        for f in range(2):
            s = 1.; v = 0.; e = 0; dot = False
            while i < L and b[i] != 44 and b[i] != 10:
                c = b[i]
                if c == 45: s = -1.
                elif c == 46: dot = True
                elif c == 101 or c == 69:
                    i += 1; es = 1; ev = 0
                    if b[i] == 45: es = -1; i += 1
                    elif b[i] == 43: i += 1
                    while i < L and 48 <= b[i] <= 57: ev = ev*10+b[i]-48; i += 1
                    e -= es*ev; continue
                elif 48 <= c <= 57:
                    v = v*10+c-48
                    if dot: e += 1
                i += 1
            v = s*v/10.0**e if e >= 0 else s*v*10.0**(-e)
            if f == 0: P[r] = v
            else: Q[r] = v
            if i < L and b[i] == 44 and f == 0: i += 1
        while i < L and b[i] != 10: i += 1
        i += 1; r += 1
    return T[:r], K[:r], P[:r], Q[:r]
@nb.njit(cache=True)
def parse_tr(b):
    n = 0
    for c in b: n += c == 10
    n += 1; O = np.zeros((n, 3)); i = 0; r = 0; L = len(b)
    while i < L:
        for f in range(4):
            s = 1.; v = 0.; e = 0; dot = False
            while i < L and b[i] != 44 and b[i] != 10:
                c = b[i]
                if c == 45: s = -1.
                elif c == 46: dot = True
                elif c == 101 or c == 69:
                    i += 1; es = 1; ev = 0
                    if b[i] == 45: es = -1; i += 1
                    elif b[i] == 43: i += 1
                    while i < L and 48 <= b[i] <= 57: ev = ev*10+b[i]-48; i += 1
                    e -= es*ev; continue
                elif 48 <= c <= 57:
                    v = v*10+c-48
                    if dot: e += 1
                i += 1
            v = s*v/10.0**e if e >= 0 else s*v*10.0**(-e)
            if f == 0: O[r, 0] = v
            elif f == 2: O[r, 1] = v
            elif f == 3: O[r, 2] = v
            if i < L and b[i] == 44 and f < 3: i += 1
        while i < L and b[i] != 10: i += 1
        i += 1; r += 1
    return O[:r]
@nb.njit(cache=True)
def build(T, K, I, Q, t0, bk, BB, BA, SB, SA, k0, k1, DB, DA):
    """изменения стакана одного часа → лучшие цены и размеры на конец каждой 0,1 с. bk — размеры по шагам цены (покупки +, продажи −)"""
    M = len(bk); bk[:] = 0; bb = -1; ba = M; j = 0; n = len(T); last = -1
    for k in range(k0, k1):
        ch = False
        while j < n and T[j]-t0 <= k:
            i = I[j]
            if 0 <= i < M:
                q = Q[j]; w = bk[i]; w = w - q if K[j] == 2 else w + q
                if abs(w) < 1e-9: w = 0.
                bk[i] = w
                if w > 0 and i > bb: bb = i
                if w < 0 and i < ba: ba = i
            j += 1; ch = True
        if ch: last = k
        while bb >= 0 and bk[bb] <= 0: bb -= 1
        while ba < M and bk[ba] >= 0: ba += 1
        if last < 0 or k-last > 1200 or bb < 0 or ba >= M or bb >= ba: BB[k] = -1; BA[k] = -1; continue
        BB[k] = bb; BA[k] = ba; SB[k] = bk[bb]; SA[k] = -bk[ba]
        if len(DB):
            for d in range(4): DB[k, d] = max(bk[bb-1-d], 0.) if bb-1-d >= 0 else 0.; DA[k, d] = max(-bk[ba+1+d], 0.) if ba+1+d < M else 0.
def day_book(files, t0, near=.45, deep=False):
    """24 часовых файла (байты или None) → сетка дня. Возвращает словарь или None."""
    H = [None if f is None or len(f) < 60 else parse(np.frombuffer(f, np.uint8)) for f in files]; ok = [h for h in H if h is not None and len(h[0]) > 20]
    if not ok: return None
    T, K, P, Q = ok[0]; s = K == 0; b, a = P[s & (Q > 0)], P[s & (Q < 0)]
    if len(b) < 3 or len(a) < 3: return None
    mid = (b.max()+a.min())/2; x = np.concatenate([h[2][np.abs(h[2]/mid-1) < .03] for h in ok]); 
    if len(x) < 10: return None
    d = 10
    for e in range(0, 13):
        if np.all(np.abs(np.round(x[:4000]*10**e)-x[:4000]*10**e) < 1e-4): d = e; break
    u = np.unique(np.round(x*10**d).astype(np.int64)); tick = int(np.gcd.reduce(u))/10**d; lo = int(mid*(1-near)/tick); M = int(mid*2*near/tick)+2
    if M > 4_000_000: return None
    BB, BA = np.full(DS, -1, np.int32), np.full(DS, -1, np.int32); SB, SA = np.zeros(DS), np.zeros(DS); bk = np.zeros(M); DB, DA = np.zeros((DS if deep else 0, 4), np.float32), np.zeros((DS if deep else 0, 4), np.float32)
    for h, z in enumerate(H):
        if z is None: continue
        I = np.round(z[2]/tick).astype(np.int64)-lo; build(z[0], z[1], np.clip(I, -1, M), z[3], t0*10, bk, BB, BA, SB, SA, h*36000, (h+1)*36000, DB, DA)
    return dict(BB=BB, BA=BA, SB=SB, SA=SA, tick=tick, lo=lo, M=M, DB=DB, DA=DA)
def day_trades(O, t0, g):
    """сделки дня → индекс 0,1 с, шаг цены, размер (+ купили по рынку)"""
    w = (O[:, 0] >= t0) & (O[:, 0] < t0+86400); o = O[w]; return np.minimum(((o[:, 0]-t0)*10).astype(np.int64), DS-1), np.round(o[:, 1]/g["tick"]).astype(np.int64)-g["lo"], o[:, 2]
# ───────────── сеть ─────────────
# параметры набора: [шаг лучше, порог ширина/размах (0 — без), вид погоды, срок (0,1 с), тревога, сторона, задержка, бежать при тревоге]
@nb.njit(cache=True, nogil=True)
def sim(BB, BA, SB, SA, lo, tick, TT, TP, TQ, W, OP, DD, AL, SG, FT, FR, U, imp, kap, hold, use_al, use_sg, LAT, flee, smin, R, k0, k1, jump=False):
    """одна монета, один день, один набор. R — сделки: [вход, выход, сторона, итог в долях, рынком ли вышли, ширина при входе б.п., размах, исполнено $ , цена входа, до какой меры прошёл рынок за 10 с]"""
    n = 0; j = 0; nt = len(TT); INF = 1 << 40
    px = np.zeros(4, np.int64); live = np.full(4, INF); dead = np.zeros(4, np.int64); qa = np.zeros(4); arr = np.zeros(4, np.bool_); jq = np.zeros(4, np.bool_)     # 0,1 — покупка (старая и новая), 2,3 — продажа
    inv = 0.; cost = 0.; fee = 0.; tin = 0; fnd = 0.; q0 = 0.; sp0 = 0.; w0 = 0.; tk_at = INF; fi = 0; quiet = 0; ptk = 0; qt = 0; al_until = -1
    while j < nt and TT[j] < k0: j += 1
    for k in range(k0, k1):
        see = BB[k] >= 0; bb = BB[k]; ba = BA[k]
        for s in range(4):
            if arr[s] and dead[s] <= k: arr[s] = False
        while j < nt and TT[j] <= k:
            p = TP[j]; a = TQ[j]; j += 1
            for s in range(4):
                if not arr[s]: continue
                buy = s < 2
                if buy == (a > 0): continue
                v = abs(a); f = 0.; price = (px[s]+lo)*tick; unit = U/price
                rem = (max(-inv, 0.) if inv < 0 else unit-inv) if buy else (max(inv, 0.) if inv > 0 else unit+inv)
                if rem <= 0: continue
                if ((p < px[s]) if buy else (p > px[s])) and not jq[s]: f = min(rem, v)
                elif p == px[s] or jq[s] and ((p < px[s]) if buy else (p > px[s])):
                    qa[s] -= v
                    if qa[s] < 0: f = min(rem, -qa[s]); qa[s] = 0.
                if f <= 0: continue
                d = 1. if buy else -1.
                if inv == 0:
                    tin = k; cost = 0.; fee = 0.; fnd = 0.; q0 = 0.; sp0 = 1e4*(ba-bb)/((ba+bb)/2+lo) if see else 0.; w0 = W[k//600]; ptk = px[s]
                if inv*d >= 0: q0 += f
                inv += d*f; cost += d*f*price; fee += MK*f*price
                if abs(inv)*price < 1e-6*U:
                    if n < len(R): R[n, 0] = tin; R[n, 1] = k; R[n, 2] = -d; R[n, 3] = (-cost-fee-fnd)/U; R[n, 4] = 0; R[n, 5] = sp0; R[n, 6] = w0; R[n, 7] = q0*price; R[n, 8] = (ptk+lo)*tick
                    n += 1; inv = 0.; tk_at = INF; arr[:] = False; dead[:] = k
        for s in range(4):                                                                 # сначала сделки этой 0,1 с, потом новые заявки и пересчёт очереди: иначе одна сделка сократила бы очередь дважды
            if live[s] == k and dead[s] > k:
                buy = s < 2
                if not see or (buy and px[s] >= ba) or (not buy and px[s] <= bb): dead[s] = k; continue
                arr[s] = True; qa[s] = (SB[k] if buy else SA[k]) if px[s] == (bb if buy else ba) else (0. if (px[s] > bb if buy else px[s] < ba) else 1e18)
                jq[s] = jump and (px[s] > bb if buy else px[s] < ba)
                if jq[s]: qa[s] = SB[k] if buy else SA[k]                                  # меня тут же перебили таким же размером, какой стоял на лучшей цене
            if arr[s] and see and not jq[s]:
                if s < 2: qa[s] = min(qa[s], SB[k]) if px[s] == bb else (0. if px[s] > bb else qa[s])
                else: qa[s] = min(qa[s], SA[k]) if px[s] == ba else (0. if px[s] < ba else qa[s])
        while fi < len(FT) and FT[fi] <= k:
            if FT[fi] == k and inv != 0 and see: fnd += inv*((bb+ba)/2+lo)*tick*FR[fi]
            fi += 1
        if use_al and AL[k]: al_until = k+600
        if inv != 0 and tk_at == INF and (k-tin >= hold or (flee and al_until == k+600)): tk_at = k+LAT
        if inv != 0 and k >= tk_at and see:                                               # закрываю по рынку
            p = bb if inv > 0 else ba; sz = SB[k] if inv > 0 else SA[k]; over = max(abs(inv)/max(sz, 1e-9)-1, 0.); price = (p+lo)*tick*(1-np.sign(inv)*min(over*tick/((p+lo)*tick), .05)); cost -= inv*price; fee += TK*abs(inv)*price
            if n < len(R): R[n, 0] = tin; R[n, 1] = k; R[n, 2] = np.sign(inv); R[n, 3] = (-cost-fee-fnd)/U; R[n, 4] = 1; R[n, 5] = sp0; R[n, 6] = w0; R[n, 7] = q0*price; R[n, 8] = (ptk+lo)*tick
            n += 1; inv = 0.; tk_at = INF; arr[:] = False; dead[:] = k
        if k % 5 or not see: continue
        sp = ba-bb; bps = 1e4*sp/((bb+ba)/2+lo); op = k > al_until and (bps >= smin or DD[k//600] > 0) and bps >= kap*W[k//600] and OP[k//600] and k < k1-3000; qt += op; off = int(DD[k//600]*1e-4*((bb+ba)/2+lo)) if inv == 0 else 0
        for side in range(2):
            buy = side == 0; a0 = side*2; cur = a0 if (arr[a0] or (live[a0] > k and dead[a0] > k)) else -1; nx = a0+1 if (arr[a0+1] or (live[a0+1] > k and dead[a0+1] > k)) else -1
            if cur >= 0 and nx >= 0: continue                                             # замена ещё в пути
            if cur < 0 and nx >= 0: cur = nx
            if tk_at != INF: want = False
            elif inv != 0: want = (inv < 0) == buy
            else: want = op and not (use_sg and (SG[k] < 0 if buy else SG[k] > 0))
            tgt = (bb+1 if imp and sp >= 2 else bb) if buy else (ba-1 if imp and sp >= 2 else ba)
            if off > 0:                                                                   # сеть поодаль: переставляю, только если снесло больше чем на половину глубины
                tgt = bb-off if buy else ba+off
                if cur >= 0 and abs(px[cur]-tgt) <= off/2: tgt = px[cur]
            if imp and cur >= 0 and arr[cur]:                                             # я сам лучший — не перебиваю себя
                if buy and px[cur] > bb and px[cur] < ba and px[cur] == bb+1: tgt = px[cur]
                if not buy and px[cur] < ba and px[cur] > bb and px[cur] == ba-1: tgt = px[cur]
            if cur >= 0 and want and px[cur] == tgt: continue
            if cur >= 0 and dead[cur] > k+LAT: dead[cur] = k+LAT
            if want:
                o = a0+1 if cur == a0 else a0
                px[o] = tgt; live[o] = k+LAT; dead[o] = INF; arr[o] = False; qa[o] = 0.
    if inv != 0:                                                                          # конец дня: закрываю по последней видимой цене
        k = k1-1
        while k > k0 and BB[k] < 0: k -= 1
        p = BB[k] if inv > 0 else BA[k]; price = (p+lo)*tick; cost -= inv*price; fee += TK*abs(inv)*price
        if n < len(R): R[n, 0] = tin; R[n, 1] = k1-1; R[n, 2] = np.sign(inv); R[n, 3] = (-cost-fee-fnd)/U; R[n, 4] = 2; R[n, 5] = sp0; R[n, 6] = w0; R[n, 7] = q0*price; R[n, 8] = (ptk+lo)*tick
        n += 1
    return n, qt

@nb.njit(cache=True, nogil=True)
def sim4(DB, DA, PLACE, BB, BA, SB, SA, lo, tick, TT, TP, TQ, W, OP, DD, AL, SG, FT, FR, U, imp, kap, hold, use_al, use_sg, LAT, flee, smin, R, k0, k1):
    """одна монета, один день, один набор. R — сделки: [вход, выход, сторона, итог в долях, рынком ли вышли, ширина при входе б.п., размах, исполнено $ , цена входа, до какой меры прошёл рынок за 10 с]"""
    n = 0; j = 0; nt = len(TT); INF = 1 << 40
    px = np.zeros(4, np.int64); live = np.full(4, INF); dead = np.zeros(4, np.int64); qa = np.zeros(4); arr = np.zeros(4, np.bool_)     # 0,1 — покупка (старая и новая), 2,3 — продажа
    inv = 0.; cost = 0.; fee = 0.; tin = 0; fnd = 0.; q0 = 0.; sp0 = 0.; w0 = 0.; tk_at = INF; fi = 0; quiet = 0; ptk = 0; qt = 0; al_until = -1
    while j < nt and TT[j] < k0: j += 1
    for k in range(k0, k1):
        see = BB[k] >= 0; bb = BB[k]; ba = BA[k]
        for s in range(4):
            if arr[s] and dead[s] <= k: arr[s] = False
        while j < nt and TT[j] <= k:
            p = TP[j]; a = TQ[j]; j += 1
            for s in range(4):
                if not arr[s]: continue
                buy = s < 2
                if buy == (a > 0): continue
                v = abs(a); f = 0.; price = (px[s]+lo)*tick; unit = U/price
                rem = (max(-inv, 0.) if inv < 0 else unit-inv) if buy else (max(inv, 0.) if inv > 0 else unit+inv)
                if rem <= 0: continue
                if (p < px[s]) if buy else (p > px[s]): f = min(rem, v)
                elif p == px[s]:
                    qa[s] -= v
                    if qa[s] < 0: f = min(rem, -qa[s]); qa[s] = 0.
                if f <= 0: continue
                d = 1. if buy else -1.
                if inv == 0:
                    tin = k; cost = 0.; fee = 0.; fnd = 0.; q0 = 0.; sp0 = 1e4*(ba-bb)/((ba+bb)/2+lo) if see else 0.; w0 = W[k//600]; ptk = px[s]
                if inv*d >= 0: q0 += f
                inv += d*f; cost += d*f*price; fee += MK*f*price
                if abs(inv)*price < 1e-6*U:
                    if n < len(R): R[n, 0] = tin; R[n, 1] = k; R[n, 2] = -d; R[n, 3] = (-cost-fee-fnd)/U; R[n, 4] = 0; R[n, 5] = sp0; R[n, 6] = w0; R[n, 7] = q0*price; R[n, 8] = (ptk+lo)*tick
                    n += 1; inv = 0.; tk_at = INF; arr[:] = False; dead[:] = k
        for s in range(4):                                                                 # сначала сделки этой 0,1 с, потом новые заявки и пересчёт очереди: иначе одна сделка сократила бы очередь дважды
            if live[s] == k and dead[s] > k:
                buy = s < 2
                if not see or (buy and px[s] >= ba) or (not buy and px[s] <= bb): dead[s] = k; continue
                arr[s] = True; qa[s] = (SB[k] if buy else SA[k]) if px[s] == (bb if buy else ba) else (0. if (px[s] > bb if buy else px[s] < ba) else (DB[k, bb-px[s]-1] if buy else DA[k, px[s]-ba-1]) if abs(px[s]-(bb if buy else ba)) <= 4 else 1e18)
            if arr[s] and see:
                if s < 2: qa[s] = min(qa[s], SB[k]) if px[s] == bb else (0. if px[s] > bb else min(qa[s], DB[k, bb-px[s]-1]) if bb-px[s] <= 4 else qa[s])
                else: qa[s] = min(qa[s], SA[k]) if px[s] == ba else (0. if px[s] < ba else min(qa[s], DA[k, px[s]-ba-1]) if px[s]-ba <= 4 else qa[s])
        while fi < len(FT) and FT[fi] <= k:
            if FT[fi] == k and inv != 0 and see: fnd += inv*((bb+ba)/2+lo)*tick*FR[fi]
            fi += 1
        if use_al and AL[k]: al_until = k+600
        if inv != 0 and tk_at == INF and (k-tin >= hold or (flee and al_until == k+600)): tk_at = k+LAT
        if inv != 0 and k >= tk_at and see:                                               # закрываю по рынку
            p = bb if inv > 0 else ba; sz = SB[k] if inv > 0 else SA[k]; over = max(abs(inv)/max(sz, 1e-9)-1, 0.); price = (p+lo)*tick*(1-np.sign(inv)*min(over*tick/((p+lo)*tick), .05)); cost -= inv*price; fee += TK*abs(inv)*price
            if n < len(R): R[n, 0] = tin; R[n, 1] = k; R[n, 2] = np.sign(inv); R[n, 3] = (-cost-fee-fnd)/U; R[n, 4] = 1; R[n, 5] = sp0; R[n, 6] = w0; R[n, 7] = q0*price; R[n, 8] = (ptk+lo)*tick
            n += 1; inv = 0.; tk_at = INF; arr[:] = False; dead[:] = k
        if k % 5 or not see: continue
        sp = ba-bb; bps = 1e4*sp/((bb+ba)/2+lo); op = k > al_until and (bps >= smin or DD[k//600] > 0) and bps >= kap*W[k//600] and OP[k//600] and k < k1-3000; qt += op; off = int(DD[k//600]*1e-4*((bb+ba)/2+lo)) if inv == 0 else 0
        for side in range(2):
            buy = side == 0; a0 = side*2; cur = a0 if (arr[a0] or (live[a0] > k and dead[a0] > k)) else -1; nx = a0+1 if (arr[a0+1] or (live[a0+1] > k and dead[a0+1] > k)) else -1
            if cur >= 0 and nx >= 0: continue                                             # замена ещё в пути
            if cur < 0 and nx >= 0: cur = nx
            if tk_at != INF: want = False
            elif inv != 0: want = (inv < 0) == buy
            else: want = op and not (use_sg and (SG[k] < 0 if buy else SG[k] > 0))
            tgt = (bb+1 if imp and sp >= 2 else bb) if buy else (ba-1 if imp and sp >= 2 else ba)
            if off > 0:                                                                   # сеть поодаль: переставляю, только если снесло больше чем на половину глубины
                tgt = bb-off if buy else ba+off
                if cur >= 0 and abs(px[cur]-tgt) <= off/2: tgt = px[cur]
            if inv == 0:                                                                  # сеть поставлена заранее и стоит на месте: очередь копится за мной
                tgt = bb-PLACE if buy else ba+PLACE
                if cur >= 0 and (0 <= bb-px[cur] <= 4 if buy else 0 <= px[cur]-ba <= 4): tgt = px[cur]
            if imp and cur >= 0 and arr[cur]:                                             # я сам лучший — не перебиваю себя
                if buy and px[cur] > bb and px[cur] < ba and px[cur] == bb+1: tgt = px[cur]
                if not buy and px[cur] < ba and px[cur] > bb and px[cur] == ba-1: tgt = px[cur]
            if cur >= 0 and want and px[cur] == tgt: continue
            if cur >= 0 and dead[cur] > k+LAT: dead[cur] = k+LAT
            if want:
                o = a0+1 if cur == a0 else a0
                px[o] = tgt; live[o] = k+LAT; dead[o] = INF; arr[o] = False; qa[o] = 0.
    if inv != 0:                                                                          # конец дня: закрываю по последней видимой цене
        k = k1-1
        while k > k0 and BB[k] < 0: k -= 1
        p = BB[k] if inv > 0 else BA[k]; price = (p+lo)*tick; cost -= inv*price; fee += TK*abs(inv)*price
        if n < len(R): R[n, 0] = tin; R[n, 1] = k1-1; R[n, 2] = np.sign(inv); R[n, 3] = (-cost-fee-fnd)/U; R[n, 4] = 2; R[n, 5] = sp0; R[n, 6] = w0; R[n, 7] = q0*price; R[n, 8] = (ptk+lo)*tick
        n += 1
    return n, qt

def metronome(t, tol=.010):
    """сделка робота-метронома: до соседней сделки (из четырёх с каждой стороны) ровно целое число секунд, от 1 до 6, с точностью до 10 мс"""
    r = np.zeros(len(t), bool)
    for j in range(1, 5):
        d = t[j:]-t[:-j]; ok = (d > .9) & (d < 6.1) & (np.abs(d-np.round(d)) <= tol); r[j:] |= ok; r[:-j] |= ok
    return r

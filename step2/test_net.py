"""Ручные случаи для симулятора сетей: считаю в уме и сверяю."""
import sys, os; sys.path.append(os.path.dirname(os.path.abspath(__file__))); import numpy as np, net as X
def go(tr, bb=None, imp=0, jump=False, hold=3000, U=100., n=6000, sb=10., sa=10., fund=(), al=None, lat=3):
    B = np.full(n, 1000, np.int32) if bb is None else bb; tt = np.array([t[0] for t in tr], np.int64); R = np.zeros((99, 9)); a = np.zeros(n, np.bool_) if al is None else al; w = np.zeros(1440)
    c, _ = X.sim(B, B+10, np.full(n, sb), np.full(n, sa), 0, .1, tt, np.array([t[1] for t in tr], np.int64), np.array([t[2] for t in tr], float), w, np.ones(1440, np.bool_), w, a, np.zeros(n, np.int8), np.array([f[0] for f in fund], np.int64), np.array([f[1] for f in fund], float), U, imp, 0., hold, 0 if al is None else 1, 0, lat, 0, 5., R, 0, n, jump); return R[:c]
near = lambda a, b, e=1e-9: abs(a-b) < e
# заявка на покупку 1 шт. по 100,0 стоит за 10 чужими. Продажа 9 — не дошла; ещё 1,5 — исполнено 0,5
assert len(go([(20, 1000, -9.)])) == 0
r = go([(20, 1000, -9.), (30, 1000, -1.5), (40, 1000, -1.), (50, 1010, 10.), (60, 1010, 1.)]); assert len(r) == 1 and near(r[0, 0], 30) and near(r[0, 1], 60) and near(r[0, 3], .5*(101-100-.0002*(100+101))/100, 1e-6), r     # исполнилась часть: остальное снимаю и сразу ставлю выход
r = go([(20, 999, -5.), (50, 1011, 5.)]); assert len(r) == 1 and r[0, 1] == 50 and near(r[0, 3], (1-.0402)/100, 1e-6), r                        # прошли сквозь
assert len(go([(1, 999, -5.), (2, 999, -5.)])) == 0                                                                                              # заявка ещё в пути
r = go([(20, 999, -5.)], hold=100); assert len(r) == 1 and r[0, 1] == 123 and r[0, 4] == 1 and near(r[0, 3], -(.02+.05)/100, 1e-6), r             # не продал за срок: по рынку той же покупки
r = go([(20, 999, -5.)], hold=100, sb=.5); assert r[0, 3] < -.0007-1e-5, r                                                                        # стакан тонкий: хуже
b = np.full(6000, 1000, np.int32); b[25:] = 900; r = go([(20, 999, -5.)], bb=b, hold=100); assert near(r[0, 3], (-10-.02-.045)/100, 1e-6), r      # каток
r = go([(20, 1000, -.4), (21, 1009, .9)], imp=1); assert len(r) == 1 and near(r[0, 3], .4*(100.9-100.1-.0402)/100, 1e-6), r          # на шаг лучше: 1001 и 1009, исполнилась часть 0,4 и сразу вышла
r = go([(20, 1000, -5.), (30, 1010, 5.)], imp=1); assert len(r) == 1 and near(r[0, 3], (100.9-100.1-.0002*201)/100.1, 1e-4), r
r = go([(20, 999, -5.), (50, 1011, 5.)], fund=[(40, .01)]); assert near(r[0, 3], (1-.0402-1.005)/100, 1e-5), r                                    # выплата в пути
b = np.full(6000, 1000, np.int32); b[25:300] = -1; r = go([(20, 999, -5.), (100, 950, -9.)], bb=b, hold=50); assert r[0, 1] == 300, r               # ослеп: жду, пока увижу
b = np.full(6000, 1000, np.int32); b[100:] = 1005; r = go([(102, 1000, -50.)], bb=b); assert len(r) == 0 or r[0, 8] >= 0                          # цена ушла вверх, старая заявка ещё 0,3 с жива
assert len(go([(20, 1000, -5.), (30, 1010, 5.)], imp=1, jump=True)) == 0                                                                           # меня перебили: впереди 10
r = go([(20, 1000, -12.), (30, 1010, 12.)], imp=1, jump=True); assert len(r) == 1 and near(r[0, 3], (100.9-100.1-.0002*201)/100.1, 1e-6), r
print("симулятор: все случаи сошлись")

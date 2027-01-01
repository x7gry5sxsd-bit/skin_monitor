import sys; sys.path.insert(0, "service"); import people as P
B = P.Book(); P.SHARE = 1.; A = "0xabc"; B.mid = {"AAA": 100.}; ps = lambda q, e, liq: {"assetPositions": [{"position": {"coin": "AAA", "szi": str(q), "entryPx": str(e), "liquidationPx": liq, "positionValue": str(abs(q*e)), "leverage": {"value": 10, "type": "cross"}}}] if q else []}
B.meet(A, 1000); B.read(A, ps(0, 0, None), 1000); B.read(A, ps(5, 100, "91"), 1060); g = B.P[A]["pos"]["AAA"]; assert g["t"] == 1060 and g["s"] == 1
for k, m in enumerate((99, 95, 97)): B.marks({"AAA": str(m), "@1": "1"}, 1075+15*k)
B.read(A, ps(10, 98, "92"), 1120); assert g["add_loss"] == 1 and abs(g["lo"]+.05) < 1e-9 and g["uw"] > 0
B.marks({"AAA": "101"}, 1200); B.read(A, ps(0, 0, None), 1260); x = B.done[-1]; assert x["почему"] == "сам" and x["ход"] > 0 and x["вошёл"] == 1060 and A not in str(x) and A not in str(P.view.__doc__)
B.read(A, ps(-3, 100, "109"), 1300); B.marks({"AAA": "109.5"}, 1315); B.read(A, ps(0, 0, None), 1330); assert B.done[-1]["почему"] == "ликвидация"
B.P.clear(); B.meet("0xdef", 1); B.read("0xdef", ps(1, 100, None), 5); assert B.P["0xdef"]["pos"]["AAA"]["t"] is None; P.B = B; P.view(10); print("всё хорошо")

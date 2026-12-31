from tradelib import *
def expo(D, w, lag=1, cu=.002):
    """доля меняется в обе стороны: каждая перемена стоит 0,2%"""
    c = np.abs(np.diff(np.concatenate([np.zeros((D.n, 1)), w[:, :288], np.zeros((D.n, 1))], 1), axis=1)).sum(1)*cu; P = path(D); T = np.clip(5*np.arange(K)+lag, 0, 1445); T[0] = 0; dX = np.diff(P[:, T], axis=1); return (w[:, :288]*dX).sum(1)-(w[:, :288]*fund(D)[:, 1:]).sum(1)-c

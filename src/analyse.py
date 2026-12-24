"""All statistics of the paper from the saved scores (results/*.npz). Writes results/stats.json and prints a summary."""
import json, sys
from scipy.stats import rankdata, hypergeom
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors
from core import *

S = {}; Z = {k: dict(np.load(RES / f"{k}.npz")) for k in ("random", "forward", "sweep", "within", "shuffle", "tuned", "early", "subsets")}
fw = {n: P for n, P in zip(Z["forward"]["names"], Z["forward"]["P"])}; fF = {n: F for n, F in zip(Z["forward"]["names"], Z["forward"]["F"])}
PR = Z["random"]["P"]  # (20, 3, N)
auc, ap = roc_auc_score, average_precision_score
LAST = np.arange(CUT, N); WIN = np.arange(WINDOWS[0][0], N); WF = np.arange(500, N)
_ix = {}


def idx(n, L=30, B=2000):
    if (n, L) not in _ix: _ix[n, L] = boot_idx(n, B, L)
    return _ix[n, L]


def fauc(yy, r):  # ROC-AUC from scores, fast
    k = rankdata(r); a = yy.sum(); return (k[yy == 1].sum() - a * (a + 1) / 2) / (a * (len(yy) - a))


def fap(yy, p):
    o = np.argsort(-p, kind="stable"); q, z = p[o], yy[o]; e = np.r_[np.where(np.diff(q))[0], len(q) - 1]
    tp = np.cumsum(z)[e]; return float((np.diff(np.r_[0, tp]) * tp / (e + 1)).sum() / z.sum())


def stat(runs, plist, L=30, ref=None, B=2000):
    """Mean metric over repetitions in plist, with a moving-block bootstrap; ref: scores to subtract (paired)."""
    yy = y[runs]; pl = [p[runs] for p in plist]; f = lambda i: (np.mean([fap(yy[i], p[i]) for p in pl]), np.mean([fauc(yy[i], p[i]) for p in pl]))
    g = lambda i: (fap(yy[i], ref[runs][i]), fauc(yy[i], ref[runs][i])) if ref is not None else (0, 0)
    a = np.arange(len(yy)); e = f(a); c = g(a); b = []
    for i in idx(len(yy), L, B):
        if yy[i].sum() < 2: continue
        u, v = f(i), g(i); b.append((u[0] - v[0], u[1] - v[1], u[0] / yy[i].mean()))
    q = np.percentile(np.array(b), [2.5, 97.5], axis=0); r = dict(n=len(yy), fail=int(yy.sum()), ap=e[0] - c[0], ap_ci=q[:, 0].tolist(), auc=e[1] - c[1], auc_ci=q[:, 1].tolist())
    if ref is None: r.update(lift=e[0] / yy.mean(), lift_ci=q[:, 2].tolist(), sd_lift=float(np.std([fap(yy, p) for p in pl]) / yy.mean()), sd_auc=float(np.std([fauc(yy, p) for p in pl])))
    return r


from joblib import Memory
stat = Memory(RES / ".cache", verbose=0).cache(stat)
_t = __import__("time").time(); lap = lambda n: print(n, round(__import__("time").time() - _t), "s", flush=True)

# ---- time-only predictors
T = np.arange(N).reshape(-1, 1).astype(float)
def knn(sp, yy=y, k=25):
    p = np.full(N, np.nan)
    for tr, te in sp: p[te] = KNeighborsClassifier(k).fit(T[tr], yy[tr]).predict_proba(T[te])[:, 1]
    return p
TR = np.array([knn(random_folds(s)) for s in range(20)])
trail = np.full(N, np.nan)
for s in range(500, N): trail[s] = y[max(0, s - 50):s].mean()   # failure rate of the 50 preceding runs

# ---- A protocols
def modelA(m):
    A = {M[m]: {k: stat(r, PR[:, m]) for k, r in (("random", np.arange(N)), ("random_wf", WF), ("random_last", LAST), ("random_win", WIN))}}
    for k, runs in (("chrono", LAST), ("windows", WIN), ("wf150", WF), ("wf50", WF), ("wf25", WF), ("wf10", WF), ("slide25", WF), ("block0", np.arange(N)), ("block30", np.arange(N)), ("block100", np.arange(N))):
        A[M[m]][k] = stat(runs, [fw[k][m]])
        fo = fF[k][runs]; p = fw[k][m][runs]; num = den = 0
        for g in set(fo):
            i = fo == g; w = y[runs][i].sum() * (i.sum() - y[runs][i].sum())
            if w: num += w * fauc(y[runs][i], p[i]); den += w
        A[M[m]][k]["auc_infold"] = num / den
    return A[M[m]]
A = dict(zip(M, Parallel(n_jobs=3, verbose=0)(delayed(modelA)(m) for m in range(3))))
A["TIME"] = {"random": stat(np.arange(N), TR), "random_last": stat(LAST, TR), "random_win": stat(WIN, TR), "random_wf": stat(WF, TR), "trail_wf": stat(WF, [trail])}
S["A"] = A

# ---- B paired gaps (random CV minus forward on identical runs)
modelB = lambda m: {f"{k}_L{L}": stat(r, PR[:, m], L=L, ref=fw[k][m]) for k, r in (("chrono", LAST), ("windows", WIN), ("wf150", WF), ("wf25", WF), ("wf10", WF)) for L in ((30, 100) if k in ("chrono", "windows", "wf150") else (30,))}
S["B"] = dict(zip(M, Parallel(n_jobs=3, verbose=0)(delayed(modelB)(m) for m in range(3))))
S["Btime"] = {k: {M[m]: stat(r, PR[:, m], ref=TR.mean(0)) for m in range(3)} for k, r in (("all", np.arange(N)), ("last", LAST))}
print("B", flush=True)
S["perm"] = {k: {M[m]: float((1 + sum(fap(q, fw[k][m][r]) >= fap(y[r], fw[k][m][r]) for q in (np.random.default_rng(i).permutation(y[r]) for i in range(2000)))) / 2001) for m in range(3)} for k, r in (("chrono", LAST), ("windows", WIN), ("wf150", WF), ("wf25", WF), ("wf10", WF))}

lap('before D')
# ---- D within-block label permutation and within-block AUC
W, Y = Z["within"]["P"], Z["within"]["Y"]; D = {}
for m in range(3):
    nl = np.array([fap(Y[r], W[r, m]) / y.mean() for r in range(len(Y))]); na = np.array([fauc(Y[r], W[r, m]) for r in range(len(Y))]); o = A[M[m]]["random"]
    D[M[m]] = dict(null_lift=nl.mean(), null_lift_q=np.percentile(nl, [2.5, 97.5]).tolist(), null_auc=na.mean(), null_auc_q=np.percentile(na, [2.5, 97.5]).tolist(), share_auc=(na.mean() - .5) / (o["auc"] - .5), share_lift=(nl.mean() - 1) / (o["lift"] - 1),
                   p=float((1 + (nl >= o["lift"]).sum()) / (len(nl) + 1)), p_auc=float((1 + (na >= o["auc"]).sum()) / (len(na) + 1)))
    for b in (25, 50, 100):
        D[M[m]][f"w{b}"] = np.mean([within_auc(y, PR[s, m], b) for s in range(20)])
        ii = []; rng = np.random.default_rng(0); nb = N // b + 1; parts = []
        for s in range(0, N, b):   # concordant pairs averaged over the 20 partitions, blocks resampled
            i1, i0 = y[s:s + b] == 1, y[s:s + b] == 0; d = PR[:, m, s:s + b][:, i1][:, :, None] - PR[:, m, s:s + b][:, i0][:, None, :]
            parts.append((((d > 0).sum() + .5 * (d == 0).sum()) / 20, d.size / 20))
        parts = np.array(parts, float); bs = [parts[j].sum(0) for j in (rng.integers(0, len(parts), len(parts)) for _ in range(2000))]
        D[M[m]][f"w{b}_ci"] = np.percentile([u / v for u, v in bs if v], [2.5, 97.5]).tolist()
    D[M[m]]["wf25_w50"] = within_auc(y[WF], fw["wf25"][m][WF], 50, 500)
S["D"] = D

lap('before E')
# ---- E block length
sw = Z["sweep"]; E = {}
for m in range(3):
    E[M[m]] = [dict(b=1, lift=A[M[m]]["random"]["lift"], sd=A[M[m]]["random"]["sd_lift"], auc=A[M[m]]["random"]["auc"], sda=A[M[m]]["random"]["sd_auc"])]
    for i, b in enumerate(sw["B"]):
        l = [lift(y, sw["P"][i, r, m]) for r in range(10)]; a = [auc(y, sw["P"][i, r, m]) for r in range(10)]; E[M[m]].append(dict(b=int(b), lift=np.mean(l), sd=np.std(l), auc=np.mean(a), sda=np.std(a)))
    E[M[m]].append(dict(b=313, lift=A[M[m]]["block0"]["lift"], sd=0, auc=A[M[m]]["block0"]["auc"], sda=0))
E["TIME"] = []
for b in (1, 5, 10, 25, 50, 100, 313):
    q = [knn(random_folds(s) if b == 1 else block_folds(b, s) if b < 313 else contiguous(0)) for s in range(10 if b < 313 else 1)]
    E["TIME"].append(dict(b=b, lift=np.mean([lift(y, p) for p in q]), sd=np.std([lift(y, p) for p in q]), auc=np.mean([auc(y, p) for p in q]), sda=np.std([auc(y, p) for p in q])))
S["E"] = E

lap('before F')
# ---- F shuffled order
sh = Z["shuffle"]; S["F"] = {M[m]: {} for m in range(3)}
for m in range(3):
    v = np.array([[(lambda i: (lift(y[q][i], sh["P"][r, k, m][i]), auc(y[q][i], sh["P"][r, k, m][i])))(~np.isnan(sh["P"][r, k, m])) for k in range(4)] for r, q in enumerate(sh["Q"])])
    c = np.array([lift(y[q][CUT:], sh["P"][r, 0, m][CUT:]) - lift(y[q][CUT:], sh["P"][r, 2, m][CUT:]) for r, q in enumerate(sh["Q"])]); ca = np.array([auc(y[q][CUT:], sh["P"][r, 0, m][CUT:]) - auc(y[q][CUT:], sh["P"][r, 2, m][CUT:]) for r, q in enumerate(sh["Q"])])
    S["F"][M[m]] = dict(lift=v[..., 0].mean(0).tolist(), sd=v[..., 0].std(0, ddof=1).tolist(), auc=v[..., 1].mean(0).tolist(), auc_sd=v[..., 1].std(0, ddof=1).tolist(), gap=c.mean(), gap_sd=c.std(ddof=1), gapa=ca.mean(), gapa_sd=ca.std(ddof=1))

lap('before G')
# ---- G tuned
tp = Z["tuned"]["P"]; S["G"] = {M[m]: dict(random=stat(np.arange(N), [tp[0, m]]), chrono=stat(LAST, [tp[1, m]]), random_last=stat(LAST, [tp[0, m]]), gap=stat(LAST, [tp[0, m]], ref=tp[1, m])) for m in range(3)}

lap('before H')
# ---- H drift: KS with a block-permutation null, and sensor subsets
sb = Z["subsets"]; ok = sb["ok"]; Xo = X[:, ok]; b50 = np.arange(N) // 50; nb = b50.max() + 1; rng = np.random.default_rng(0)
labs = np.zeros((2001, N), bool); labs[0, CUT:] = True
for r in range(1, 2001):
    g = np.zeros(nb, bool); g[rng.choice(nb, round(nb * .3), replace=False)] = True; labs[r] = g[b50]
ks = np.zeros((2001, len(ok)), np.float32)
for c in range(len(ok)):
    v = ~np.isnan(Xo[:, c]); x = Xo[v, c]; o = np.argsort(x, kind="stable"); last = np.r_[np.diff(x[o]) > 0, True]; l = labs[:, v][:, o]
    F1 = np.cumsum(l, 1, dtype=np.float32); n1 = F1[:, -1:]; F0 = np.arange(1, len(x) + 1, dtype=np.float32) - F1; ks[:, c] = np.abs(F1 / np.maximum(n1, 1) - F0 / np.maximum(len(x) - n1, 1))[:, last].max(1)
pv = (1 + (ks[1:] >= ks[0]).sum(0)) / 2001; so = np.argsort(pv); th = np.where(pv[so] <= .05 * np.arange(1, len(pv) + 1) / len(pv))[0]; sig = np.zeros(len(pv), bool); sig[so[:th.max() + 1 if len(th) else 0]] = True
from scipy.stats import ks_2samp
nn = lambda v: v[~np.isnan(v)]; iid = np.array([ks_2samp(nn(Xo[:CUT, c]), nn(Xo[CUT:, c])).pvalue for c in range(len(ok))])
_, _, rk = None, None, None
Xa = Xo[:CUT]; med = np.nanmedian(Xa, 0); mi = mutual_info_classif(np.where(np.isnan(Xa), med, Xa), y[:CUT], random_state=0); top = np.argsort(-mi, kind="stable")[:40]
pos = {c: i for i, c in enumerate(ok)}; st = [pos[c] for c in sb["stable"]]; dr = [pos[c] for c in sb["drift"]]
P = sb["P"][:, :, LAST]; yl = y[LAST]; q = lambda sl, m: [(fap(yl, p) / yl.mean(), fauc(yl, p)) for p in P[sl, m]]
S["H"] = dict(n=len(ok), iid=int((iid < .05 / len(ok)).sum()), block_fdr=int(sig.sum()), block_nominal=int((pv < .05).sum()), top_iid=int((iid[top] < .05 / len(ok)).sum()), top_block=int(sig[top].sum()), median_ks=float(np.median(ks[0])), max_ks=float(ks[0].max()), null_ks=float(np.median(ks[1:])),
              ks_st=float(ks[0][st].mean()), ks_dr=float(ks[0][dr].mean()), n_st=len(st), n_dr=len(dr),
              sub={M[m]: dict(stable=q(slice(0, 1), m)[0], drift=[np.mean(q(slice(1, 21), m), 0).tolist(), np.std(q(slice(1, 21), m), 0, ddof=1).tolist()], rand=[np.mean(q(slice(21, 41), m), 0).tolist(), np.std(q(slice(21, 41), m), 0, ddof=1).tolist()]) for m in range(3)})

lap('before I')
# ---- I costs on the same 471 runs, threshold always taken from the first 70%
ths = np.linspace(0, 1, 201); ea = Z["early"]["P"]; cost = lambda p, yy, th, c: c * ((p < th) & (yy == 1)).sum() + ((p >= th) & (yy == 0)).sum(); I = []
R70 = np.arange(CUT); fo = ~np.isnan(ea[5, 0]) & (np.arange(N) < CUT)
for m in range(3):
    for c in (5, 10, 20, 50):
        pick = lambda p, r: ths[int(np.argmin([cost(p[r], y[r], h, c) for h in ths]))]
        triv = min(c * y[LAST].sum(), (y[LAST] == 0).sum()); o = [cost(PR[s, m][LAST], y[LAST], pick(PR[s, m], R70), c) for s in range(20)]
        fr = [cost(fw["chrono"][m][LAST], y[LAST], pick(ea[s, m], R70), c) for s in range(5)]; ff = cost(fw["chrono"][m][LAST], y[LAST], pick(ea[5, m], np.where(fo)[0]), c)
        allr = [min(cost(PR[s, m], y, h, c) for h in ths) for s in range(20)]; tA = min(c * y.sum(), (y == 0).sum())
        I.append(dict(m=M[m], c=c, trivial=int(triv), opt=float(np.mean(allr) / tA - 1), rnd=float(np.mean(o) / triv - 1), fwd=float(np.mean(fr) / triv - 1), fwd_f=float(ff / triv - 1)))
S["I"] = I
# screening rule
c1 = int(N * .6); J = []
for m in range(3):
    p = ea[6, m]; v = np.arange(c1, CUT); F2 = lambda h: 5 * ((p[v] >= h) & (y[v] == 1)).sum() / (4 * y[v].sum() + (p[v] >= h).sum()); u = np.unique(p[v]); h = u[int(np.argmax([F2(x) for x in u]))]
    f = p[LAST] >= h; k, K, hit = int(f.sum()), int(y[LAST].sum()), int((f & (y[LAST] == 1)).sum()); J.append(dict(m=M[m], flagged=k, caught=hit, exp=K * k / len(LAST), p=float(hypergeom.sf(hit - 1, len(LAST), K, k)), val_fail=int(y[v].sum())))
S["J"] = J

lap('before K')
# ---- K monitoring baselines (good runs of the training period only)
def monitor(sp):
    out = np.full((5, N), np.nan)
    for tr, te in sp:
        g = tr[y[tr] == 0]; k = np.isnan(X[g]).mean(0) <= .5; a, b = X[g][:, k], X[te][:, k]; md = np.nanmedian(a, 0); a = np.where(np.isnan(a), md, a); b = np.where(np.isnan(b), md, b); sd = a.std(0); w = sd > 1e-12; mu = a.mean(0)
        a, b = (a[:, w] - mu[w]) / sd[w], (b[:, w] - mu[w]) / sd[w]; pc = PCA(.9, random_state=0).fit(a); sa, s_ = pc.transform(a), pc.transform(b); L = pc.explained_variance_
        t2, qg = (s_ ** 2 / L).sum(1), ((b - pc.inverse_transform(s_)) ** 2).sum(1); t2a, qa = (sa ** 2 / L).sum(1), ((a - pc.inverse_transform(sa)) ** 2).sum(1)
        out[:, te] = [t2, qg, t2 / np.quantile(t2a, .99) + qg / np.quantile(qa, .99), NearestNeighbors(n_neighbors=5).fit(sa).kneighbors(s_)[0].mean(1), -IsolationForest(n_estimators=300, random_state=0).fit(a).score_samples(b)]
    return out
KN = ["Hotelling $T^2$", "SPE ($Q$)", "Combined index", "$k$-NN distance", "Isolation forest"]
mc, mw = monitor([(np.arange(CUT), LAST)]), monitor(forward(150)); S["K"] = {KN[i]: dict(chrono=stat(LAST, [mc[i]]), wf=stat(WF, [mw[i]])) for i in range(5)}
nmde = lambda f, g: 2.802 * np.sqrt((f + g + 1) / (12 * f * g)) + .5
_f = y[:-1] == 1; S["cluster"] = dict(after_fail=float(y[1:][_f].mean()), after_pass=float(y[1:][~_f].mean()), n_after=int(y[1:][_f].sum()), n_fail=int(_f.sum()), first500=float(y[:500].mean()), rest=float(y[500:].mean()), val=int(y[c1:CUT].sum()))
# expected share of failures directly after a failure if the order inside blocks of 50 runs were random
_r = np.random.default_rng(0); _e = []
for _ in range(2000):
    q = y.copy()
    for s in range(0, N, 50): q[s:s + 50] = _r.permutation(q[s:s + 50])
    _e.append(q[1:][q[:-1] == 1].mean())
S["cluster"].update(null=float(np.mean(_e)), p=float((1 + sum(v >= S["cluster"]["after_fail"] for v in _e)) / 2001))
S["power"] = dict(last=nmde(26, 445), wf=nmde(45, 1022))
S["time"] = dict(d30=float(np.median([(t[i + 30] - t[i]).total_seconds() / 86400 for i in range(N - 30)])), d100=float(np.median([(t[i + 100] - t[i]).total_seconds() / 86400 for i in range(N - 100)])), d50=float(np.median([(t[i + 50] - t[i]).total_seconds() / 86400 for i in range(N - 50)])))
json.dump(S, open(RES / "stats.json", "w"), indent=1, default=float); print("stats written")

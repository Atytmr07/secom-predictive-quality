"""Prediction runs for the paper. Usage: python exp.py <part> [jobs]. Saves raw scores to results/<part>.npz; analyse.py computes all statistics."""
import sys, time
import numpy as np
from joblib import Parallel, delayed
from sklearn.model_selection import ParameterSampler, TimeSeriesSplit, StratifiedKFold
from scipy.stats import loguniform
from core import *

part = sys.argv[1]; J = int(sys.argv[2]) if len(sys.argv) > 2 else 4; t0 = time.time()
save = lambda **k: np.savez_compressed(RES / f"{part}.npz", **k)

if part == "random":      # 20 repetitions of stratified random 5-fold CV
    P, F = run_schemes([(random_folds(s), None, None) for s in range(20)], J); save(P=P, F=F)

elif part == "forward":   # chronological split, three windows, walk-forward with different retraining intervals, contiguous blocks with gaps
    a = np.arange
    S = {"chrono": [(a(CUT), a(CUT, N))], "windows": [(a(s), a(s, e)) for s, e in WINDOWS], "wf150": forward(150), "wf50": forward(50), "wf25": forward(25), "wf10": forward(10),
         "slide25": forward(25, window=500), "block0": contiguous(0), "block30": contiguous(30), "block100": contiguous(100)}
    P, F = run_schemes([(v, None, None) for v in S.values()], J); save(P=P, F=F, names=np.array(list(S)))

elif part == "sweep":     # block length used to build the folds
    B = [5, 10, 25, 50, 100]; R = 10
    P, F = run_schemes([(block_folds(b, s), None, None) for b in B for s in range(R)], J); save(P=P.reshape(len(B), R, 3, N), F=F.reshape(len(B), R, N), B=np.array(B))

elif part == "within":    # labels permuted inside blocks of 50 runs: local failure rate kept, sensor-failure link inside a block removed
    R = 50; Y = np.array([y] * R)
    for r in range(R):
        rng = np.random.default_rng(1000 + r)
        for s in range(0, N, 50): Y[r, s:s + 50] = rng.permutation(Y[r, s:s + 50])
    P, F = run_schemes([(random_folds(r, Y[r]), Y[r], None) for r in range(R)], J); save(P=P, F=F, Y=Y)

elif part == "shuffle":   # run order destroyed
    R = 10; Q = np.array([np.random.default_rng(100 + r).permutation(N) for r in range(R)]); S = []
    for q in Q:
        S += [(random_folds(0, y[q]), y[q], X[q]), (contiguous(0), y[q], X[q]), ([(np.arange(CUT), np.arange(CUT, N))], y[q], X[q]), (forward(150), y[q], X[q])]
    P, F = run_schemes(S, J); save(P=P.reshape(R, 4, 3, N), F=F.reshape(R, 4, N), Q=Q)

elif part == "tuned":     # nested tuning, 10 random configurations per model
    K = [10, 20, 40, 80]
    SP = {"LR": {"k": K, "C": loguniform(1e-3, 1)}, "RF": {"k": K, "min_samples_leaf": [1, 3, 5, 10], "max_features": ["sqrt", .2, .5]},
          "XGB": {"k": K, "max_depth": [2, 3, 5], "learning_rate": [.02, .05, .1], "n_estimators": [150, 300], "subsample": [.6, .8, 1.], "colsample_bytree": [.4, .6, .8]}}
    CF = {m: list(ParameterSampler(SP[m], 10, random_state=0)) for m in M}

    def inner(tr, va):
        a, b, r = prep(X[tr], y[tr], X[va]); o = np.zeros((3, 10))
        for i, m in enumerate(M):
            for j, c in enumerate(CF[m]):
                c = dict(c); s = r[:c.pop("k")]; o[i, j] = average_precision_score(y[va], make(m, y[tr], **c).fit(a[:, s], y[tr]).predict_proba(b[:, s])[:, 1])
        return o
    outer = random_folds(0) + [(np.arange(CUT), np.arange(CUT, N))]
    jobs = [(o, tr[a], tr[b]) for o, (tr, _) in enumerate(outer) for a, b in (StratifiedKFold(3, shuffle=True, random_state=0).split(tr, y[tr]) if o < 5 else TimeSeriesSplit(3).split(tr))]
    sc = Parallel(n_jobs=J, batch_size=1)(delayed(inner)(a, b) for _, a, b in jobs)
    best = np.array([np.mean([s for (o, _, _), s in zip(jobs, sc) if o == k], 0).argmax(1) for k in range(6)])

    def final(o):
        tr, te = outer[o]; a, b, r = prep(X[tr], y[tr], X[te]); out = []
        for i, m in enumerate(M):
            c = dict(CF[m][best[o, i]]); s = r[:c.pop("k")]; out.append(make(m, y[tr], **c).fit(a[:, s], y[tr]).predict_proba(b[:, s])[:, 1])
        return np.array(out)
    fin = Parallel(n_jobs=min(J, 6))(delayed(final)(o) for o in range(6)); P = np.full((2, 3, N), np.nan)
    for o in range(6): P[0 if o < 5 else 1][:, outer[o][1]] = fin[o]
    save(P=P, best=best)

elif part == "early":     # scores inside the first 70% only (threshold selection) and the 60/10/30 screening design
    a = np.arange; S = []
    for s in range(5): S.append(([(q, w) for q, w in StratifiedKFold(5, shuffle=True, random_state=s).split(np.zeros(CUT), y[:CUT])], None, None))
    S.append(([(q, w) for q, w in forward(50) if w.max() < CUT + 50 and w.min() < CUT], None, None)); c1 = int(N * .6)
    S.append(([(a(c1), a(c1, N))], None, None)); P, F = run_schemes(S, J); save(P=P, F=F)

elif part == "subsets":   # sensor subsets labelled from the training period; all evaluated on the last 30%
    from scipy.stats import ks_2samp
    ok = np.where((np.isnan(X).mean(0) <= .5) & np.array([len(np.unique(c[~np.isnan(c)])) > 1 for c in X.T]))[0]; h = CUT // 2
    nn = lambda v: v[~np.isnan(v)]
    pv = np.array([ks_2samp(nn(X[:h, c]), nn(X[h:CUT, c])).pvalue for c in ok]); st, dr = ok[pv >= .05], ok[pv < .05 / len(ok)]
    rng = np.random.default_rng(0); n = len(st); sets = [st] + [rng.choice(dr, n, replace=False) for _ in range(20)] + [rng.choice(ok, n, replace=False) for _ in range(20)]
    P, F = run_schemes([([(np.arange(CUT), np.arange(CUT, N))], None, X[:, c]) for c in sets], J); save(P=P, n_stable=len(st), n_drift=len(dr), n_all=len(ok), stable=st, drift=dr, ok=ok)

print(part, "done in %.0f s" % (time.time() - t0))

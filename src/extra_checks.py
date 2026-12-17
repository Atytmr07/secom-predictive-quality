"""Two additional checks added after a literature (grey-literature) search.
A) Purged blocked cross-validation: training runs within `gap` runs of the test block are removed.
B) Screening operating point: threshold maximising F2 on a validation slice (60-70% of runs), applied to the last 30%,
   with a hypergeometric test of whether the flagged set contains more failures than a random flagged set of the same size."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy.stats import hypergeom
from sklearn.base import clone
from sklearn.model_selection import KFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import fbeta_score
from protocols import MODELS, N, X, y, pooled, summarize

rows = []
idx_time = np.arange(N).reshape(-1, 1) / N
yv = y.values
for gap in (0, 30, 100):
    splits = []
    for tr, te in KFold(5, shuffle=False).split(X):
        lo, hi = te.min(), te.max()
        splits.append((tr[(tr < lo - gap) | (tr > hi + gap)], te))
    for name, pipe in MODELS.items():
        i, p = pooled(splits, pipe); summarize(name, f"Blocked 5-fold, gap {gap}", i, p, rows)
    # time-only predictor under the same purged splits
    ps, ids = [], []
    for tr, te in splits:
        ps.append(KNeighborsClassifier(25).fit(idx_time[tr], yv[tr]).predict_proba(idx_time[te])[:, 1]); ids.append(te)
    summarize("Run index only (kNN)", f"Blocked 5-fold, gap {gap}", np.concatenate(ids), np.concatenate(ps), rows)
    print("gap", gap, "done", flush=True)
pd.DataFrame(rows).round(3).to_csv("../reports/purged_blocked_cv.csv", index=False)

# ---- B) screening operating point
c1, c2 = int(N * .6), int(N * .7); out = []
for name, pipe in MODELS.items():
    m = clone(pipe).fit(X.iloc[:c1], y.iloc[:c1])
    pv = m.predict_proba(X.iloc[c1:c2])[:, 1]; pt = m.predict_proba(X.iloc[c2:])[:, 1]
    ths = np.unique(pv)
    f2 = [fbeta_score(y.iloc[c1:c2], pv >= th, beta=2, zero_division=0) for th in ths]
    th = ths[int(np.argmax(f2))]; flag = pt >= th; yt = yv[c2:]
    n, K, k = len(yt), int(yt.sum()), int(flag.sum()); hit = int((flag & (yt == 1)).sum())
    out.append(dict(model=name, threshold=round(float(th), 4), flagged=k, flagged_share=round(k / n, 3), failures=K, caught=hit,
                    recall=round(hit / K, 3), precision=round(hit / k, 3) if k else np.nan,
                    enrichment=round((hit / k) / (K / n), 2) if k else np.nan,
                    expected_hits_random=round(K * k / n, 1), p_hypergeom=round(float(hypergeom.sf(hit - 1, n, K, k)), 3)))
o = pd.DataFrame(out); o.to_csv("../reports/screening_operating_point.csv", index=False); print(o.to_string(index=False))
print(pd.DataFrame(rows).round(2).to_string(index=False))

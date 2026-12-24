"""Shared evaluation core for the paper (results/).

Every data-dependent step, including the missing-value filter and the XGBoost class weight, is fitted on the
training runs of a split only. The preprocessing and the mutual-information ranking are computed once per split and
shared by the three classifiers.
"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("MKL_NUM_THREADS", "1")
import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from xgboost import XGBClassifier
from data import load_secom

RES = Path(__file__).resolve().parent.parent / "results"; RES.mkdir(exist_ok=True)
X_df, y_s, t = load_secom()
X, y = X_df.values.astype(float), y_s.values
N, CUT = len(y), int(len(y) * .7)
WINDOWS = [(int(N * .4), int(N * .6)), (int(N * .6), int(N * .8)), (int(N * .8), N)]
M = ["LR", "RF", "XGB"]; NAMES = {"LR": "Logistic regression", "RF": "Random forest", "XGB": "XGBoost"}


def prep(Xtr, ytr, Xte):
    """Filter (>50% missing, constant), median imputation, standardisation, MI ranking; all from training runs."""
    keep = np.isnan(Xtr).mean(0) <= .5
    a, b = Xtr[:, keep], Xte[:, keep]
    med = np.nanmedian(a, 0); a = np.where(np.isnan(a), med, a); b = np.where(np.isnan(b), med, b)
    sd = a.std(0); v = sd > 1e-12; mu = a.mean(0)
    a, b = (a[:, v] - mu[v]) / sd[v], (b[:, v] - mu[v]) / sd[v]
    mi = mutual_info_classif(a, ytr, random_state=0)
    return a, b, np.argsort(-mi, kind="stable")


def make(name, ytr, seed=0, **kw):
    if name == "LR": return LogisticRegression(**{**dict(C=.05, class_weight="balanced", max_iter=2000), **kw})
    if name == "RF": return RandomForestClassifier(**{**dict(n_estimators=300, min_samples_leaf=3, class_weight="balanced_subsample", n_jobs=1, random_state=seed), **kw})
    w = (ytr == 0).sum() / max((ytr == 1).sum(), 1)
    return XGBClassifier(**{**dict(n_estimators=300, max_depth=3, learning_rate=.05, subsample=.8, colsample_bytree=.6, scale_pos_weight=w, eval_metric="aucpr", random_state=seed, n_jobs=1), **kw})


def fit_predict(tr, te, yy=None, XX=None, k=40):
    """Scores of the three models for the runs `te`, trained on the runs `tr`. Returns array (3, len(te))."""
    yy = y if yy is None else yy; XX = X if XX is None else XX
    a, b, r = prep(XX[tr], yy[tr], XX[te]); s = r[:k]
    return np.array([make(m, yy[tr]).fit(a[:, s], yy[tr]).predict_proba(b[:, s])[:, 1] for m in M])


def run_schemes(schemes, jobs=4):
    """schemes: list of (splits, labels or None, X or None). Returns one (3, N) score matrix (NaN = not predicted) and fold ids per scheme."""
    tasks = [(i, f, tr, te, yy, XX) for i, (sp, yy, XX) in enumerate(schemes) for f, (tr, te) in enumerate(sp)]
    out = Parallel(n_jobs=jobs, batch_size=1)(delayed(fit_predict)(tr, te, yy, XX) for _, _, tr, te, yy, XX in tasks)
    P = np.full((len(schemes), 3, N), np.nan); F = np.full((len(schemes), N), -1)
    for (i, f, _, te, _, _), p in zip(tasks, out): P[i][:, te] = p; F[i][te] = f
    return P, F


def random_folds(seed, yy=None): return list(StratifiedKFold(5, shuffle=True, random_state=seed).split(np.zeros(N), y if yy is None else yy))


def block_folds(b, seed):
    """Five folds built from contiguous blocks of b runs that are assigned to folds at random (balanced number of blocks)."""
    g = np.arange(N) // b; nb = g.max() + 1; rng = np.random.default_rng(seed)
    f = (np.arange(nb) % 5)[rng.permutation(nb)][g]
    return [(np.where(f != j)[0], np.where(f == j)[0]) for j in range(5)]


def contiguous(gap=0):
    e = np.linspace(0, N, 6).astype(int); a = np.arange(N)
    return [(a[(a < s - gap) | (a >= q + gap)], np.arange(s, q)) for s, q in zip(e[:-1], e[1:])]


def forward(step, start=500, window=None):
    return [(np.arange(0 if window is None else max(0, s - window), s), np.arange(s, min(s + step, N))) for s in range(start, N, step)]


def lift(yy, p): return average_precision_score(yy, p) / yy.mean()


def within_auc(yy, p, b, offset=0):
    """Share of (fail, pass) pairs ranked correctly, counting only pairs inside the same block of b consecutive runs."""
    g = (offset) // b; num = den = 0.0
    for s in range(offset, offset + len(yy), b):
        i = slice(s - offset, s - offset + b); q, z = p[i], yy[i]; a, c = q[z == 1], q[z == 0]
        if len(a) and len(c):
            d = a[:, None] - c[None]; num += (d > 0).sum() + .5 * (d == 0).sum(); den += d.size
    return num / den


def boot_idx(n, B=2000, L=30, seed=0):
    rng = np.random.default_rng(seed); k = int(np.ceil(n / L))
    return [np.concatenate([np.arange(s, s + L) for s in rng.integers(0, n - L + 1, k)])[:n] for _ in range(B)]

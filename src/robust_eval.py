"""Güçlendirilmiş değerlendirme (SECOM):
 (a) Aynı test koşuları üzerinde eşleştirilmiş protokol karşılaştırması (rastgele/blok CV vs kronolojik),
     zaman bağımlılığını dikkate alan hareketli-blok bootstrap ile.
 (b) Çok başlangıç noktalı (multi-origin) kronolojik değerlendirme: 3 ardışık, çakışmayan test penceresi.
 (c) Permütasyon testi: kronolojik tahmin şanstan iyi mi?
 (d) Adversarial validation: eğitim ve test dönemlerini sensörlerden ayırt etmek ne kadar kolay? (kovaryat kayması)
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold, KFold, cross_val_predict
from sklearn.metrics import average_precision_score, roc_auc_score
from models import models, X, y

N = len(X); yv = y.values
MODELS = {k: models[k] for k in ["LogReg (class_weight)", "RandomForest", "XGBoost"]}
LAB = {"LogReg (class_weight)": "Logistic regression", "RandomForest": "Random forest", "XGBoost": "XGBoost"}
rng = np.random.default_rng(0)
BLOCK, B = 30, 1000


def block_idx(n, L=BLOCK):
    """Hareketli-blok bootstrap indeksi (zaman bağımlılığını korur)."""
    k = int(np.ceil(n / L)); st = rng.integers(0, n - L + 1, k)
    return np.concatenate([np.arange(s, s + L) for s in st])[:n]


def ap(yy, p): return average_precision_score(yy, p)


# ---------------------------------------------------------------- tahminler
def oof(pipe, splitter):
    p = np.zeros(N)
    for tr, te in splitter.split(X, y):
        p[te] = clone(pipe).fit(X.iloc[tr], y.iloc[tr]).predict_proba(X.iloc[te])[:, 1]
    return p


def chrono(pipe, start, end):
    m = clone(pipe).fit(X.iloc[:start], y.iloc[:start]); return m.predict_proba(X.iloc[start:end])[:, 1]


# pencereler: eğitim [0,o), test [o, o+0.2N) — çakışmayan 3 pencere
origins = [int(N * f) for f in (0.4, 0.6, 0.8)]
windows = [(o, min(o + int(N * .2), N)) for o in origins]
windows[-1] = (windows[-1][0], N)
single = (int(N * .7), N)  # ana kronolojik bölme (Tablo: 70/30)

rows_pair, rows_multi, rows_perm = [], [], []
for name, pipe in MODELS.items():
    p_rand = oof(pipe, StratifiedKFold(5, shuffle=True, random_state=0))
    p_blk = oof(pipe, KFold(5, shuffle=False))

    # ---------- (a) 70/30 penceresi: aynı koşular, eşleştirilmiş
    s, e = single; yy = yv[s:e]; base = yy.mean()
    p_ch = chrono(pipe, s, e)
    preds = {"Random CV": p_rand[s:e], "Blocked CV": p_blk[s:e], "Chronological": p_ch}
    idxs = [block_idx(len(yy)) for _ in range(B)]
    idxs = [i for i in idxs if yy[i].sum() > 0]
    for k, p in preds.items():
        v = [ap(yy[i], p[i]) for i in idxs]
        rows_pair.append(dict(model=LAB[name], protocol=k, window=f"last 30% (n={len(yy)}, {int(yy.sum())} failures)", prauc=ap(yy, p), lift=ap(yy, p) / base,
                              lo=np.percentile(v, 2.5) / base, hi=np.percentile(v, 97.5) / base))
    for k in ("Random CV", "Blocked CV"):
        d = [ap(yy[i], preds[k][i]) - ap(yy[i], p_ch[i]) for i in idxs]
        rows_pair.append(dict(model=LAB[name], protocol=f"Gap: {k} minus Chronological (PR-AUC)", window="same runs", prauc=ap(yy, preds[k]) - ap(yy, p_ch),
                              lift=np.nan, lo=np.percentile(d, 2.5), hi=np.percentile(d, 97.5)))
    # permütasyon testi
    obs = ap(yy, p_ch); perm = [ap(rng.permutation(yy), p_ch) for _ in range(2000)]
    rows_perm.append(dict(model=LAB[name], window="last 30%", observed_prauc=obs, base_rate=base, p_value=(1 + sum(v >= obs for v in perm)) / 2001))

    # ---------- (b) çok başlangıçlı
    pooled_y, pooled_c, pooled_r = [], [], []
    for (s, e) in windows:
        yy = yv[s:e]; p_c = chrono(pipe, s, e); p_r = p_rand[s:e]
        rows_multi.append(dict(model=LAB[name], train_end=s, test_window=f"{s}-{e}", n=e - s, failures=int(yy.sum()), base=yy.mean(),
                               prauc_chrono=ap(yy, p_c), lift_chrono=ap(yy, p_c) / yy.mean(), prauc_random=ap(yy, p_r), lift_random=ap(yy, p_r) / yy.mean()))
        pooled_y.append(yy); pooled_c.append(p_c); pooled_r.append(p_r)
    Y, C, R_ = map(np.concatenate, (pooled_y, pooled_c, pooled_r))
    bi = [block_idx(len(Y)) for _ in range(B)]; bi = [i for i in bi if Y[i].sum() > 0]
    gap = [ap(Y[i], R_[i]) - ap(Y[i], C[i]) for i in bi]
    rows_multi.append(dict(model=LAB[name], train_end="pooled", test_window="3 windows", n=len(Y), failures=int(Y.sum()), base=Y.mean(),
                           prauc_chrono=ap(Y, C), lift_chrono=ap(Y, C) / Y.mean(), prauc_random=ap(Y, R_), lift_random=ap(Y, R_) / Y.mean(),
                           gap_prauc=ap(Y, R_) - ap(Y, C), gap_lo=np.percentile(gap, 2.5), gap_hi=np.percentile(gap, 97.5)))
    print(name, "done", flush=True)

pair = pd.DataFrame(rows_pair).round(3); multi = pd.DataFrame(rows_multi).round(3); perm = pd.DataFrame(rows_perm).round(4)
pair.to_csv("../reports/paired_protocol_gap.csv", index=False); multi.to_csv("../reports/multi_origin.csv", index=False); perm.to_csv("../reports/permutation_tests.csv", index=False)
print(pair.to_string(index=False)); print(multi.to_string(index=False)); print(perm.to_string(index=False))

# ---------------------------------------------------------------- (d) adversarial validation
def adv_auc(a, b):
    Z = pd.concat([X.iloc[a], X.iloc[b]]); lab = np.r_[np.zeros(len(a)), np.ones(len(b))]
    Zi = pd.DataFrame(SimpleImputer(strategy="median").fit_transform(Z))
    clf = RandomForestClassifier(300, min_samples_leaf=3, n_jobs=-1, random_state=0)
    p = cross_val_predict(clf, Zi, lab, cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    return roc_auc_score(lab, p)


rows = []
cut = single[0]
rows.append(dict(comparison="Chronological: first 70% vs last 30%", adversarial_auc=adv_auc(np.arange(cut), np.arange(cut, N))))
for (s, e) in windows:
    rows.append(dict(comparison=f"Training runs 0-{s} vs test window {s}-{e}", adversarial_auc=adv_auc(np.arange(s), np.arange(s, e))))
perm_idx = np.random.default_rng(1).permutation(N)
rows.append(dict(comparison="Control: random 70/30 assignment", adversarial_auc=adv_auc(perm_idx[:cut], perm_idx[cut:])))
adv = pd.DataFrame(rows).round(3); adv.to_csv("../reports/adversarial_validation.csv", index=False); print(adv.to_string(index=False))

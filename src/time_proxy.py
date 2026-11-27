"""Mekanizma testi: Yalnızca zaman (çalışma sırası) bilgisini kullanan model, rastgele CV'de neden iyi görünür?
Kusur oranı zamanla değiştiği (ilk 500 koşuda %11.8, sonrasında %4.2) ve sensörler dönemleri neredeyse mükemmel ayırt ettirdiği için
komşu koşulardan 'yerel kusur oranı' öğrenmek mümkündür. Bu sadece zamansal karışıklığı (temporal confounding) gösterir."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.neighbors import KNeighborsClassifier
from sklearn.model_selection import StratifiedKFold, KFold
from sklearn.metrics import average_precision_score
from data import load_secom

X, y, t = load_secom(); N = len(y); yv = y.values
idx = np.arange(N).reshape(-1, 1) / N  # yalnızca zaman sırası
rng = np.random.default_rng(0); L, B = 30, 1000
ap = average_precision_score


def knn_oof(splitter, k=25):
    p = np.zeros(N)
    for tr, te in splitter.split(idx, yv):
        p[te] = KNeighborsClassifier(k).fit(idx[tr], yv[tr]).predict_proba(idx[te])[:, 1]
    return p


def block_ci(yy, p, base):
    v = []
    for _ in range(B):
        st = rng.integers(0, len(yy) - L + 1, int(np.ceil(len(yy) / L))); i = np.concatenate([np.arange(s, s + L) for s in st])[:len(yy)]
        if yy[i].sum() > 0: v.append(ap(yy[i], p[i]))
    return np.percentile(v, [2.5, 97.5]) / base


rows = []
cut = int(N * .7)
p_r = knn_oof(StratifiedKFold(5, shuffle=True, random_state=0)); p_b = knn_oof(KFold(5, shuffle=False))
p_c = KNeighborsClassifier(25).fit(idx[:cut], yv[:cut]).predict_proba(idx[cut:])[:, 1]
for name, yy, p in (("Random stratified 5-fold (all runs)", yv, p_r), ("Blocked 5-fold (all runs)", yv, p_b), ("Chronological 70/30 (last 30%)", yv[cut:], p_c)):
    base = yy.mean(); lo, hi = block_ci(yy, p, base)
    rows.append(dict(protocol=name, runs=len(yy), base_rate=base, prauc=ap(yy, p), lift=ap(yy, p) / base, lift_lo=lo, lift_hi=hi))
r = pd.DataFrame(rows).round(3); r.to_csv("../reports/time_only_baseline.csv", index=False); print(r.to_string(index=False))

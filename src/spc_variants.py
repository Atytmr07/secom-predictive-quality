"""RQ3 genişletme: Tek bir SPC yapılandırması yerine birden çok çok-değişkenli izleme/anomali yöntemi.
Hepsi yalnızca eğitim dönemindeki SAĞLAM koşulardan öğrenilir. Değerlendirme: (i) 70/30 kronolojik, (ii) 3 pencereli çok başlangıçlı."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score, roc_auc_score
from models import X, y

N = len(X); yv = y.values; rng = np.random.default_rng(0); L, B = 30, 1000


def fit_score(tr_idx, te_idx):
    good = tr_idx[yv[tr_idx] == 0]
    imp = SimpleImputer(strategy="median").fit(X.iloc[good]); keep = ~np.isnan(imp.statistics_)
    Z = lambda idx: imp.transform(X.iloc[idx])
    sc = StandardScaler().fit(Z(good)); z = lambda idx: sc.transform(Z(idx))
    pca = PCA(0.90).fit(z(good)); k = pca.n_components_
    S = lambda idx: pca.transform(z(idx))
    out = {}
    s = S(te_idx); out["Hotelling T² (PCA, 90% var.)"] = (s ** 2 / pca.explained_variance_).sum(1)
    rec = pca.inverse_transform(s); out["SPE / Q statistic (PCA residual)"] = ((z(te_idx) - rec) ** 2).sum(1)
    t2 = out["Hotelling T² (PCA, 90% var.)"]; q = out["SPE / Q statistic (PCA residual)"]
    t2g = (S(good) ** 2 / pca.explained_variance_).sum(1); qg = ((z(good) - pca.inverse_transform(S(good))) ** 2).sum(1)
    out["Combined index (T²/UCL + SPE/UCL)"] = t2 / np.quantile(t2g, .99) + q / np.quantile(qg, .99)
    nn = NearestNeighbors(n_neighbors=6).fit(S(good)); d, _ = nn.kneighbors(S(te_idx), n_neighbors=5)
    out["k-NN distance in PCA space (k=5; He & Wang, 2007 style)"] = d.mean(1)
    iso = IsolationForest(n_estimators=300, random_state=0).fit(z(good)); out["Isolation Forest (good runs only)"] = -iso.score_samples(z(te_idx))
    return out


def pooled(windows):
    scores, ys = {}, []
    for s, e in windows:
        o = fit_score(np.arange(s), np.arange(s, e)); ys.append(yv[s:e])
        for k, v in o.items(): scores.setdefault(k, []).append(v)
    return {k: np.concatenate(v) for k, v in scores.items()}, np.concatenate(ys)


def summarize(label, S, yy):
    rows = []; base = yy.mean()
    bi = []
    for _ in range(B):
        st = rng.integers(0, len(yy) - L + 1, int(np.ceil(len(yy) / L))); i = np.concatenate([np.arange(s, s + L) for s in st])[:len(yy)]
        if yy[i].sum() > 0: bi.append(i)
    for k, p in S.items():
        v = [average_precision_score(yy[i], p[i]) / yy[i].mean() for i in bi]; r = [roc_auc_score(yy[i], p[i]) for i in bi]
        rows.append(dict(evaluation=label, method=k, n=len(yy), failures=int(yy.sum()), prauc=average_precision_score(yy, p), lift=average_precision_score(yy, p) / base, lift_lo=np.percentile(v, 2.5), lift_hi=np.percentile(v, 97.5),
                         roc=roc_auc_score(yy, p), roc_lo=np.percentile(r, 2.5), roc_hi=np.percentile(r, 97.5)))
    return rows


cut = int(N * .7)
S1, y1 = pooled([(cut, N)])
origins = [int(N * f) for f in (0.4, 0.6, 0.8)]; wins = [(o, min(o + int(N * .2), N)) for o in origins]; wins[-1] = (wins[-1][0], N)
S3, y3 = pooled(wins)
r = pd.DataFrame(summarize("Chronological 70/30", S1, y1) + summarize("Three-window multi-origin (pooled)", S3, y3)).round(3)
r.to_csv("../reports/spc_variants.csv", index=False); print(r.to_string(index=False))

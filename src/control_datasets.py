"""Kontrol veri setleri: Protokol farkının (optimism gap) bir yöntem artefaktı olmadığını göstermek için.
 - AI4I 2020 (sentetik, durağan): ÖNCEDEN beklenti = protokol farkı yok (negatif kontrol).
 - Gas Sensor Array Drift (UCI 224; 36 ay, 10 parti, bilinen güçlü drift): beklenti = büyük fark (pozitif kontrol).
Bunlar 'kusur tahmini' çalışmaları değil, değerlendirme yaklaşımının doğrulama (kontrol) deneyleridir."""
import warnings; warnings.filterwarnings("ignore")
import glob, re
import numpy as np, pandas as pd
from pathlib import Path
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, KFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.metrics import average_precision_score, f1_score, accuracy_score
from xgboost import XGBClassifier

D = Path("../data/raw_extra"); rng = np.random.default_rng(0)


def block_ci(fn, yy, p, L, B=500):
    v = []
    for _ in range(B):
        st = rng.integers(0, len(yy) - L + 1, int(np.ceil(len(yy) / L))); i = np.concatenate([np.arange(s, s + L) for s in st])[:len(yy)]
        try: v.append(fn(yy[i], p[i]))
        except Exception: pass
    return np.percentile(v, [2.5, 97.5])


def run(name, Xdf, y, mk_models, metric, higher_label, wf_groups, L):
    """metric(y, proba)->float. wf_groups: dizi (örnek başına grup) -> walk-forward bu gruplara göre (grup g test, <g eğitim)."""
    N = len(y); yv = np.asarray(y); rows = []
    cut = int(N * .7)
    for mname, mk in mk_models.items():
        sp = {}
        sp["Random stratified 5-fold"] = list(StratifiedKFold(5, shuffle=True, random_state=0).split(Xdf, yv))
        sp["Blocked 5-fold"] = list(KFold(5, shuffle=False).split(Xdf))
        sp["Chronological 70/30"] = [(np.arange(cut), np.arange(cut, N))]
        wf = []
        for g in sorted(set(wf_groups))[1:]:
            tr = np.where(np.asarray(wf_groups) < g)[0]; te = np.where(np.asarray(wf_groups) == g)[0]
            if len(tr) >= 100 and len(te) > 0: wf.append((tr, te))
        sp["Walk-forward"] = wf
        for pr, splits in sp.items():
            idx, ps = [], []
            for tr, te in splits:
                m = clone(mk()).fit(Xdf.iloc[tr], yv[tr] if not hasattr(y, "iloc") else y.iloc[tr]); idx.append(te); ps.append(m.predict_proba(Xdf.iloc[te]))
            idx = np.concatenate(idx); P = np.vstack(ps); yy = yv[idx]
            val = metric(yy, P); lo, hi = block_ci(metric, yy, P, L)
            rows.append(dict(dataset=name, model=mname, protocol=pr, n_eval=len(yy), metric=higher_label, value=val, lo=lo, hi=hi,
                             base=(yy.mean() if higher_label == "prauc" else np.nan), lift=(val / yy.mean() if higher_label == "prauc" else np.nan)))
            print(name, mname, pr, round(val, 3), flush=True)
    return rows


# ------------------------------------------------------------------ AI4I
a = pd.read_csv(D / "ai4i/ai4i2020.csv").sort_values("UDI").reset_index(drop=True)
feat = ["Type", "Air temperature [K]", "Process temperature [K]", "Rotational speed [rpm]", "Torque [Nm]", "Tool wear [min]"]
Xa, ya = a[feat], a["Machine failure"]
pre = lambda: ColumnTransformer([("t", OneHotEncoder(), ["Type"]), ("n", StandardScaler(), feat[1:])])
ai4i_models = {
    "Logistic regression": lambda: Pipeline([("p", pre()), ("m", LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000))]),
    "Random forest": lambda: Pipeline([("p", pre()), ("m", RandomForestClassifier(300, min_samples_leaf=3, class_weight="balanced_subsample", n_jobs=-1, random_state=0))]),
    "XGBoost": lambda: Pipeline([("p", pre()), ("m", XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=.8, colsample_bytree=.8, scale_pos_weight=(ya == 0).sum() / (ya == 1).sum(), random_state=0, n_jobs=-1))]),
}
bin_metric = lambda yy, P: average_precision_score(yy, P[:, 1])
groups_a = (np.arange(len(a)) // 1000)  # 10 ardışık blok (UDI sırası)
rows = run("AI4I 2020 (synthetic, stationary)", Xa, ya, ai4i_models, bin_metric, "prauc", groups_a, L=100)

# ------------------------------------------------------------------ Gas drift
frames = []
for b in range(1, 11):
    for line in open(D / f"gas/Dataset/batch{b}.dat"):
        parts = line.split(); row = {int(k): float(v) for k, v in (t.split(":") for t in parts[1:])}; row["label"] = int(parts[0]) - 1; row["batch"] = b; frames.append(row)
g = pd.DataFrame(frames); yg = g["label"]; Xg = g.drop(columns=["label", "batch"]); Xg.columns = [f"f{c}" for c in Xg.columns]
gas_models = {
    "Logistic regression": lambda: Pipeline([("s", StandardScaler()), ("m", LogisticRegression(C=1.0, max_iter=3000))]),
    "Random forest": lambda: Pipeline([("s", StandardScaler()), ("m", RandomForestClassifier(300, min_samples_leaf=1, n_jobs=-1, random_state=0))]),
    "XGBoost": lambda: Pipeline([("s", StandardScaler()), ("m", XGBClassifier(n_estimators=200, max_depth=4, learning_rate=0.1, subsample=.8, colsample_bytree=.8, random_state=0, n_jobs=-1))]),
}
f1m = lambda yy, P: f1_score(yy, P.argmax(1), average="macro")
rows += run("Gas Sensor Array Drift (10 batches)", Xg, yg, gas_models, f1m, "macro-F1", g["batch"].values, L=200)

r = pd.DataFrame(rows).round(3); r.to_csv("../reports/control_datasets.csv", index=False)
print(r.to_string(index=False))

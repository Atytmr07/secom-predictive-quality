"""Negatif kontrol: SECOM koşularının sırasını rastgele karıştır; zamansal yapı yok edilir.
Protokol farkı gerçekten zamansal yapıdan geliyorsa (eğitim boyutu/artefakt değil), karıştırılmış veride fark ortadan kalkmalıdır."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, KFold
from sklearn.metrics import average_precision_score
from models import models, X, y

N = len(X); LAB = {"LogReg (class_weight)": "Logistic regression", "RandomForest": "Random forest", "XGBoost": "XGBoost"}
cut = int(N * .7); rows = []
for name in LAB:
    pipe = models[name]
    for seed in range(10):
        perm = np.random.default_rng(100 + seed).permutation(N)
        Xp = X.iloc[perm].reset_index(drop=True); yp = y.iloc[perm].reset_index(drop=True)
        sp = {"Random stratified 5-fold": list(StratifiedKFold(5, shuffle=True, random_state=seed).split(Xp, yp)),
              "Blocked 5-fold": list(KFold(5, shuffle=False).split(Xp)),
              "Chronological 70/30": [(np.arange(cut), np.arange(cut, N))],
              "Walk-forward": [(np.arange(s), np.arange(s, min(s + 150, N))) for s in range(500, N - 1, 150)]}
        for pr, splits in sp.items():
            idx, ps = [], []
            for tr, te in splits:
                m = clone(pipe).fit(Xp.iloc[tr], yp.iloc[tr]); idx.append(te); ps.append(m.predict_proba(Xp.iloc[te])[:, 1])
            idx = np.concatenate(idx); p = np.concatenate(ps); yy = yp.values[idx]
            rows.append(dict(model=LAB[name], protocol=pr, perm=seed, lift=average_precision_score(yy, p) / yy.mean()))
        print(name, seed, flush=True)
d = pd.DataFrame(rows); d.to_csv("../reports/permuted_order_runs.csv", index=False)
s = d.groupby(["model", "protocol"]).lift.agg(["mean", "std"]).round(3).reset_index().rename(columns={"mean": "lift_mean", "std": "lift_sd"})
s.to_csv("../reports/permuted_order_control.csv", index=False); print(s.to_string(index=False))

"""İç içe (nested) hiperparametre ayarı: 'modeller ayarlanmadı' itirazını gidermek için.
Rastgele protokol: dış 5-fold stratified, iç 3-fold stratified. Kronolojik protokol: eğitim dönemi içinde ileri zincirli (TimeSeriesSplit) iç doğrulama."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy.stats import loguniform
from sklearn.base import clone
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, TimeSeriesSplit
from sklearn.metrics import average_precision_score
from models import models, X, y

N = len(X); cut = int(N * .7)
LAB = {"LogReg (class_weight)": "Logistic regression", "RandomForest": "Random forest", "XGBoost": "XGBoost"}
SPACE = {
    "LogReg (class_weight)": {"sel__k": [10, 20, 40, 80], "m__C": loguniform(1e-3, 1e0)},
    "RandomForest": {"sel__k": [10, 20, 40, 80], "m__min_samples_leaf": [1, 3, 5, 10], "m__max_features": ["sqrt", 0.2, 0.5]},
    "XGBoost": {"sel__k": [10, 20, 40, 80], "m__max_depth": [2, 3, 5], "m__learning_rate": [0.02, 0.05, 0.1], "m__n_estimators": [150, 300], "m__subsample": [0.6, 0.8, 1.0], "m__colsample_bytree": [0.4, 0.6, 0.8]},
}


def tune(pipe, name, Xtr, ytr, inner):
    s = RandomizedSearchCV(clone(pipe), SPACE[name], n_iter=10, scoring="average_precision", cv=inner, random_state=0, n_jobs=1, refit=True)
    return s.fit(Xtr, ytr)


base = pd.read_csv("../reports/protocol_comparison.csv"); rows = []
for name in SPACE:
    pipe = models[name]
    # rastgele protokol (iç içe)
    p = np.zeros(N); chosen = []
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=0).split(X, y):
        s = tune(pipe, name, X.iloc[tr], y.iloc[tr], StratifiedKFold(3, shuffle=True, random_state=0)); p[te] = s.predict_proba(X.iloc[te])[:, 1]; chosen.append(s.best_params_)
    ap_r = average_precision_score(y, p); b_r = y.mean()
    # kronolojik protokol
    s = tune(pipe, name, X.iloc[:cut], y.iloc[:cut], TimeSeriesSplit(3)); pc = s.predict_proba(X.iloc[cut:])[:, 1]
    yy = y.iloc[cut:]; ap_c = average_precision_score(yy, pc); b_c = yy.mean()
    u = base[base.model == name].set_index("protocol")
    rows.append(dict(model=LAB[name], protocol="Random stratified 5-fold (nested tuning)", base_rate=b_r, untuned_lift=u.loc["Random stratified 5-fold", "lift"], tuned_prauc=ap_r, tuned_lift=ap_r / b_r))
    rows.append(dict(model=LAB[name], protocol="Chronological 70/30 (forward-chaining tuning)", base_rate=b_c, untuned_lift=u.loc["Chronological 70/30", "lift"], tuned_prauc=ap_c, tuned_lift=ap_c / b_c))
    print(name, "chrono best params:", s.best_params_, flush=True)
r = pd.DataFrame(rows).round(3); r.to_csv("../reports/tuned_protocol_comparison.csv", index=False); print(r.to_string(index=False))

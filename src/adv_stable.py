"""Adversarial validation yalnızca 'stabil' etiketli (eğitim dönemi içinden) sensörlerle: bu sensörler hâlâ dönemi ele veriyor mu?"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy.stats import ks_2samp
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
from models import X

X = X.loc[:, X.nunique() > 1]; N = len(X); cut = int(N * .7); half = cut // 2
pv = pd.Series({c: ks_2samp(X[c].iloc[:half].dropna(), X[c].iloc[half:cut].dropna()).pvalue for c in X.columns})
stable = pv.index[pv >= 0.05]; drifting = pv.index[pv < 0.05 / len(pv)]
rng = np.random.default_rng(0); rows = []
lab = np.r_[np.zeros(cut), np.ones(N - cut)]
def auc(cols):
    Z = pd.DataFrame(SimpleImputer(strategy="median").fit_transform(X[list(cols)]))
    p = cross_val_predict(RandomForestClassifier(300, min_samples_leaf=3, n_jobs=-1, random_state=0), Z, lab, cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    return roc_auc_score(lab, p)
rows.append(dict(sensor_set="Stable sensors (labelled within the training period)", n_sensors=len(stable), adversarial_auc=auc(stable)))
rows.append(dict(sensor_set="Drifting sensors (random 101 of them)", n_sensors=101, adversarial_auc=auc(rng.choice(drifting, 101, replace=False))))
rows.append(dict(sensor_set="Random 101 of all 446 sensors", n_sensors=101, adversarial_auc=auc(rng.choice(X.columns, 101, replace=False))))
r = pd.DataFrame(rows).round(3); r.to_csv("../reports/adversarial_by_sensor_set.csv", index=False); print(r.to_string(index=False))

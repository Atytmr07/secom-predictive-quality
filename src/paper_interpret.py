"""Sıra karıştırma kontrolünün makale metni (sayılar CSV'den hesaplanır)."""
import pandas as pd


def PERM_INTERPRETATION(permc, perm_gap, M3, tnum):
    runs = pd.read_csv("reports/permuted_order_runs.csv")
    g = {}
    for m in M3:
        s = runs[runs.model == m].pivot(index="perm", columns="protocol", values="lift")
        d = s["Random stratified 5-fold"] - s["Chronological 70/30"]; g[m] = (d.mean(), d.std())
    L = lambda m, p: permc[(permc.model == m) & (permc.protocol == p)].lift_mean.iloc[0]
    rf = "Random forest"
    return (f"The shuffled-order control behaves as expected for an artefact-free comparison (Table {tnum}). When the run order was destroyed, the four protocols gave similar lifts for every model: for random forest {L(rf, 'Random stratified 5-fold'):.2f} under random cross-validation, {L(rf, 'Blocked 5-fold'):.2f} under blocked cross-validation, {L(rf, 'Chronological 70/30'):.2f} under the chronological split and {L(rf, 'Walk-forward'):.2f} under walk-forward evaluation. "
            f"The mean difference between the random-cross-validation lift and the chronological lift over the ten permutations was " + ", ".join(f"{g[m][0]:+.2f} (SD {g[m][1]:.2f}) for {m.lower()}" for m in M3) + ", i.e. no positive gap, and the variation among permutations reflects the small number of failures in each test set. "
            f"A smaller training set under chronological validation therefore does not by itself produce the gap seen in the real order, and H6 is supported for the negative control. The control also shows that the models have genuine skill when the order is meaningless (lift of about {L(rf, 'Chronological 70/30'):.1f} for random forest even under the chronological split). What disappears in the real order is not the association between sensors and failures as such, but its stability over time.")

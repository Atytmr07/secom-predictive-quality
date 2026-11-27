"""Makale figürleri (2): eşleştirilmiş fark, mekanizma, kontrol deneyleri. Yalnızca reports/*.csv içindeki gerçek sonuçlardan."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
R = "../reports/"
C = {"Logistic regression": "#7a8aa0", "Random forest": "#2f5fd0", "XGBoost": "#d9822b"}
plt.rcParams.update({"font.family": "serif", "font.size": 9})
clean = lambda ax: [ax.spines[s].set_visible(False) for s in ("top", "right")]

# ---- Fig: paired same-runs comparison
d = pd.read_csv(R + "paired_protocol_gap.csv"); d = d[~d.protocol.str.startswith("Gap")]
fig, ax = plt.subplots(figsize=(7.2, 4)); w = .26; order = ["Random CV", "Blocked CV", "Chronological"]
for j, m in enumerate(C):
    s = d[d.model == m].set_index("protocol").loc[order]
    ax.bar(np.arange(3) + (j - 1) * w, s.lift, w, color=C[m], label=m, yerr=[s.lift - s.lo, s.hi - s.lift], capsize=2.5, error_kw=dict(lw=1))
ax.axhline(1, color="k", ls="--", lw=1, label="Random guessing (lift = 1)")
ax.set_xticks(range(3)); ax.set_xticklabels(["Random stratified CV", "Blocked CV", "Chronological split"]); ax.set_ylabel("Lift on the same 471 runs (26 failures)")
ax.set_title("Same test runs, different protocols (95% moving-block bootstrap intervals)", fontsize=9.5); ax.legend(frameon=False, fontsize=8); clean(ax)
plt.tight_layout(); plt.savefig(R + "fig_paired.png", dpi=200); plt.close()

# ---- Fig: mechanism (time-only baseline and adversarial validation)
t = pd.read_csv(R + "time_only_baseline.csv").set_index("protocol"); p = pd.read_csv(R + "protocol_comparison.csv")
rows = [("Run index only\n(k-NN)", t.loc["Random stratified 5-fold (all runs)"], "#444444")]
for m, lab in (("LogReg (class_weight)", "Logistic\nregression"), ("RandomForest", "Random\nforest"), ("XGBoost", "XGBoost")):
    r = p[(p.model == m) & (p.protocol == "Random stratified 5-fold")].iloc[0]; rows.append((lab + "\n(590 sensors)", r, C[{"LogReg (class_weight)": "Logistic regression", "RandomForest": "Random forest", "XGBoost": "XGBoost"}[m]]))
adv = pd.read_csv(R + "adversarial_validation.csv")
fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9), gridspec_kw={"width_ratios": [1.1, 1]})
for i, (lab, r, c) in enumerate(rows):
    ax[0].bar(i, r["lift"], .6, color=c, yerr=[[r["lift"] - r["lift_lo"]], [r["lift_hi"] - r["lift"]]], capsize=3)
ax[0].axhline(1, color="k", ls="--", lw=1); ax[0].set_xticks(range(len(rows))); ax[0].set_xticklabels([r[0] for r in rows], fontsize=7.5)
ax[0].set_ylabel("Lift under random 5-fold CV"); ax[0].set_title("(a) A predictor that sees only the run order\n    rivals sensor-based models", fontsize=9.5); clean(ax[0])
labs = ["First 70% vs\nlast 30%", "Runs 0–626 vs\n626–939", "Runs 0–940 vs\n940–1253", "Runs 0–1253 vs\n1253–1567", "Random 70/30\n(control)"]
ax[1].bar(range(5), adv.adversarial_auc, .6, color=["#2f5fd0"] * 4 + ["#b0b8c4"]); ax[1].axhline(.5, color="k", ls="--", lw=1)
ax[1].set_ylim(0.4, 1.02); ax[1].set_xticks(range(5)); ax[1].set_xticklabels(labs, fontsize=7.5); ax[1].set_ylabel("ROC-AUC of early-vs-late classifier")
ax[1].set_title("(b) Early and late runs are almost perfectly\n    separable from the sensors", fontsize=9.5); clean(ax[1])
plt.tight_layout(); plt.savefig(R + "fig_mechanism.png", dpi=200); plt.close()

# ---- Fig: control experiments
import os
if os.path.exists(R + "permuted_order_control.csv"):
    pc = pd.read_csv(R + "permuted_order_control.csv"); gas = pd.read_csv(R + "control_datasets.csv"); gas = gas[gas.dataset.str.startswith("Gas")]
    protos = ["Random stratified 5-fold", "Blocked 5-fold", "Chronological 70/30", "Walk-forward"]; short = ["Random\nCV", "Blocked\nCV", "Chrono-\nlogical", "Walk-\nforward"]
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9))
    for j, m in enumerate(C):
        s = pc[pc.model == m].set_index("protocol").loc[protos]
        ax[0].bar(np.arange(4) + (j - 1) * .26, s.lift_mean, .26, color=C[m], yerr=s.lift_sd, capsize=2.5, label=m, error_kw=dict(lw=1))
        g = gas[gas.model == m].set_index("protocol").loc[protos]
        ax[1].bar(np.arange(4) + (j - 1) * .26, g.value, .26, color=C[m], yerr=[g.value - g.lo, g.hi - g.value], capsize=2.5, label=m, error_kw=dict(lw=1))
    ax[0].axhline(1, color="k", ls="--", lw=1); ax[0].set_ylabel("Lift (mean ± SD over 10 permutations)"); ax[0].set_title("(a) SECOM with shuffled run order (negative control)", fontsize=9.5)
    ax[1].set_ylim(0, 1.05); ax[1].set_ylabel("Macro-F1"); ax[1].set_title("(b) Gas Sensor Array Drift (positive control)", fontsize=9.5); ax[0].legend(frameon=False, fontsize=7.5)
    for a in ax: a.set_xticks(range(4)); a.set_xticklabels(short); clean(a)
    plt.tight_layout(); plt.savefig(R + "fig_controls.png", dpi=200); plt.close()
print("figures2 ok")

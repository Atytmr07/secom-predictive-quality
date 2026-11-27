import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

steps = [
    "Problem definition and research gap\n(random validation vs future production)",
    "Data: UCI SECOM (1,567 runs, 590 sensors, timestamps)\n+ control data: shuffled-order SECOM, Gas Sensor Array Drift, AI4I 2020",
    "Preprocessing inside training folds only\nimputation, variance filter, scaling, mutual-information selection",
    "Models: Logistic Regression, Random Forest, XGBoost\n(default and nested-tuned)  +  SPC / anomaly baselines",
    "Validation protocols\nrandom CV · blocked CV · chronological split · walk-forward",
    "Paired same-runs comparison, multi-origin windows,\nblock bootstrap, permutation tests",
    "Mechanism tests: run-index-only predictor,\nadversarial validation, drift (KS) and sensor subsets",
    "Evaluation: PR-AUC, lift, ROC-AUC, cost analysis\n(threshold fixed on earlier runs)",
    "Results → answers to RQ1–RQ5; discussion; limitations",
]
fig, ax = plt.subplots(figsize=(8.4, 8.2)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(-0.3, len(steps) * 1.25)
for i, t in enumerate(steps):
    y = (len(steps) - 1 - i) * 1.25
    ax.add_patch(FancyBboxPatch((0.4, y), 9.2, 0.92, boxstyle="round,pad=0.05", fc="white", ec="black", lw=1.2))
    ax.text(5, y + 0.46, t, ha="center", va="center", fontsize=10.5)
    if i < len(steps) - 1:
        ax.annotate("", xy=(5, y - 0.3), xytext=(5, y), arrowprops=dict(arrowstyle="-|>", color="black", lw=1.3))
plt.tight_layout(); plt.savefig("../reports/flowchart.png", dpi=150)

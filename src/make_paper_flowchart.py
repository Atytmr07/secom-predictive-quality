"""Colour study-design diagram for the paper (Figure 1). Text stays black; colour is used only to group steps."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

cols = [
    ("Data and preparation", "#DCE9F7", "#2F6DB5", [
        "SECOM: 1,567 runs, 590 sensors,\ntimestamps, 6.6% failures",
        "Control data: shuffled-order SECOM,\nGas Sensor Array Drift, AI4I 2020",
        "Pipeline fitted on training data only:\nimputation, variance filter,\nscaling, mutual-information selection",
        "Models: logistic regression,\nrandom forest, XGBoost\n(default and nested-tuned)"]),
    ("Evaluation design", "#FCE8D2", "#D9822B", [
        "Validation protocols: random CV,\nblocked CV, purged blocked CV,\nchronological split, walk-forward",
        "Paired same-runs comparison and\nthree consecutive test windows",
        "Uncertainty: moving-block bootstrap,\npermutation tests",
        "Cost view: threshold fixed on\nearlier runs; screening point"]),
    ("Mechanism and diagnostics", "#DDF0DC", "#3C9A47", [
        "Time-only predictor\n(run index, no sensors)",
        "Adversarial validation:\nearly versus late runs",
        "Drift (KS test), stable and\ndrifting sensor subsets",
        "Five SPC and anomaly baselines;\nshuffled-order and gas-drift controls"]),
]
fig, ax = plt.subplots(figsize=(10.4, 6.5)); ax.axis("off"); ax.set_xlim(0, 30.6); ax.set_ylim(-0.9, 12.6)
for c, (title, fill, edge, boxes) in enumerate(cols):
    x = 0.3 + c * 10.3
    ax.text(x + 4.6, 12.0, title, ha="center", va="center", fontsize=11.5, fontweight="bold", color="black")
    for i, t in enumerate(boxes):
        y = 8.6 - i * 3.0
        ax.add_patch(FancyBboxPatch((x, y), 9.2, 2.3, boxstyle="round,pad=0.05,rounding_size=0.25", fc=fill, ec=edge, lw=1.6))
        ax.text(x + 4.6, y + 1.15, t, ha="center", va="center", fontsize=8.6, color="black")
        if i < len(boxes) - 1:
            ax.annotate("", xy=(x + 4.6, y - 0.55), xytext=(x + 4.6, y - 0.05), arrowprops=dict(arrowstyle="-|>", color=edge, lw=1.5))
    if c < 2:
        ax.annotate("", xy=(x + 10.25, 6.0), xytext=(x + 9.3, 6.0), arrowprops=dict(arrowstyle="-|>", color="#444444", lw=1.8))
plt.tight_layout(); plt.savefig("reports/fig_design.png", dpi=220)
print("ok")

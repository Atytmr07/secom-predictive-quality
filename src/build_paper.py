"""Tables, figures and number macros of the paper from results/stats.json. Output: paper_latex/{tables,figures,numbers.tex}."""
import json, csv
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from data import load_secom

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "paper_latex"; (OUT / "tables").mkdir(exist_ok=True); (OUT / "figures").mkdir(exist_ok=True)
S = json.load(open(ROOT / "results/stats.json")); A = S["A"]; M = ["LR", "RF", "XGB"]; NM = {"LR": "Logistic regression", "RF": "Random forest", "XGB": "XGBoost", "TIME": "Run index only"}
neg = lambda s: s.replace("-", "$-$")
f = lambda v, d=2: neg(f"{round(v, d) + 0.0:.{d}f}"); ci = lambda v, d=2: f"[{f(v[0], d)}, {f(v[1], d)}]"


def tab(name, caption, spec, head, rows, note="", size="\\small"):
    s = ["\\begin{table}[" + ("H" if name in ("protocols_lift", "tuned", "shuffle", "subsets") else "tbp") + "]", "\\centering", size, f"\\caption{{{caption}}}\\label{{tab:{name}}}", f"\\begin{{tabular}}{{@{{}}{spec}@{{}}}}", "\\toprule", head + " \\\\", "\\midrule"]
    s += [r if r.startswith(("\\mid", "\\add", "\\multi")) else r + " \\\\" for r in rows] + ["\\bottomrule", "\\end{tabular}"]
    if note: s.append("\\par\\vspace{3pt}\\begin{minipage}{\\linewidth}\\footnotesize " + note + "\\end{minipage}")
    (OUT / f"tables/{name}.tex").write_text("\n".join(s + ["\\end{table}"]) + "\n", encoding="utf8")


# ---------------------------------------------------------------- tables
def prow(lab, k, time=None, d="auc"):
    v = A["LR"][k]; c = lambda x: f"{f(x[d], 2)} {ci(x[d + '_ci'], 2)}"
    return f"{lab} & {v['n']:,} & {v['fail']} & " + " & ".join(c(A[m][k]) for m in M) + " & " + (c(A["TIME"][time]) if time else "--")
P = [("Random 5-fold, all runs", "random", "random"), ("Blocked 5-fold, all runs", "block0", None), None,
     ("Random 5-fold, last 30\\%", "random_last", "random_last"), ("Chronological, last 30\\%", "chrono", None), None,
     ("Random 5-fold, last 60\\%", "random_win", "random_win"), ("Three windows, last 60\\%", "windows", None), None,
     ("Random 5-fold, runs 501--1,567", "random_wf", "random_wf"), ("Walk-forward, every 150 runs", "wf150", None), ("Walk-forward, every 50 runs", "wf50", None), ("Walk-forward, every 25 runs", "wf25", None), ("Walk-forward, every 10 runs", "wf10", "trail_wf")]
H = "Protocol and evaluated runs & Runs & Fail. & Logistic regression & Random forest & XGBoost & Time only"
for d, n, t_ in (("auc", "protocols", "ROC-AUC"), ("lift", "protocols_lift", "Lift (PR-AUC divided by the failure rate of the evaluated runs)")):
    tab(n, f"{t_} under random and forward validation, with 95\\% moving-block bootstrap intervals. Groups separated by a rule contain the same evaluated runs.", "lrrllll", H, ["\\midrule" if p is None else prow(*p, d=d) for p in P],
        "Random 5-fold: mean over 20 random partitions. Time only: $k$-nearest neighbours on the run index under random validation; for the last row, the failure rate of the preceding 50 runs, which assumes that labels are available immediately.", "\\scriptsize")
B = S["B"]; L = [("Chronological, last 30\\%", "chrono_L30"), ("Three windows, last 60\\%", "windows_L30"), ("Walk-forward, every 150 runs", "wf150_L30"), ("Walk-forward, every 25 runs", "wf25_L30"), ("Walk-forward, every 10 runs", "wf10_L30")]
rows = []
for d, t_, q in (("auc", "ROC-AUC", 2), ("ap", "PR-AUC", 3)):
    rows.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{Difference in {t_}}}}} \\\\"); rows += [f"{l} & " + " & ".join(f"{f(B[m][k][d], q)} {ci(B[m][k][d + '_ci'], q)}" for m in M) for l, k in L]
    if d == "auc": rows.append("\\addlinespace")
tab("gaps", "Paired optimism: score under random 5-fold validation (mean over 20 partitions) minus score of the forward protocol on the same runs, with 95\\% moving-block bootstrap intervals.", "llll", "Forward protocol & Logistic regression & Random forest & XGBoost", rows)
D = S["D"]; rows = []
for lab, g in (("ROC-AUC, random 5-fold", lambda m: f"{f(A[m]['random']['auc'])}"), ("ROC-AUC, labels permuted within blocks", lambda m: f"{f(D[m]['null_auc'])} {ci(D[m]['null_auc_q'])}"), ("\\quad share of excess ROC-AUC reproduced", lambda m: f"{100 * D[m]['share_auc']:.0f}\\%"),
               ("Lift, random 5-fold", lambda m: f(A[m]["random"]["lift"])), ("Lift, labels permuted within blocks", lambda m: f"{f(D[m]['null_lift'])} {ci(D[m]['null_lift_q'])}"), ("\\quad share of excess lift reproduced", lambda m: f"{100 * D[m]['share_lift']:.0f}\\%"),
               ("Within-block ROC-AUC, blocks of 25 runs", lambda m: f"{f(D[m]['w25'])} {ci(D[m]['w25_ci'])}"), ("Within-block ROC-AUC, blocks of 50 runs", lambda m: f"{f(D[m]['w50'])} {ci(D[m]['w50_ci'])}"), ("Within-block ROC-AUC, blocks of 100 runs", lambda m: f"{f(D[m]['w100'])} {ci(D[m]['w100_ci'])}")):
    rows.append(lab + " & " + " & ".join(g(m) for m in M))
rows.insert(6, "\\addlinespace"); rows.insert(3, "\\addlinespace")
tab("mechanism", "Decomposition of apparent skill under random validation. Permuting labels within blocks of 50 consecutive runs keeps the local failure rate and removes every other link between sensors and failures (mean and 2.5--97.5\\% range of 50 permutations). Within-block ROC-AUC compares only failed and passed runs of the same block.", "llll", "Quantity & Logistic regression & Random forest & XGBoost", rows)
I = {(r["m"], r["c"]): r for r in S["I"]}; pc = lambda v: (neg(f"{100 * v:+.0f}") if abs(v) >= 0.005 else "0") + "\\%"
tab("cost", "Inspection cost relative to the better trivial strategy (inspect nothing or inspect everything). Negative values are savings. Columns 4--6 refer to the same last 471 runs and use a threshold chosen on the first 70\\% of runs.", "llrrrr",
    "Model & $C_{FN}/C_{FP}$ & Random, all runs, & Random scores, & Forward scores, & Forward scores, \\\\ & & same-data threshold & earlier threshold & random threshold & forward threshold",
    [f"{NM[m] if c == 5 else ''} & {c} & {pc(I[m, c]['opt'])} & {pc(I[m, c]['rnd'])} & {pc(I[m, c]['fwd'])} & {pc(I[m, c]['fwd_f'])}" for m in M for c in (5, 10, 20, 50)],
    "`Random threshold': chosen on random 5-fold scores of the first 70\\% of runs (mean over 5 partitions). `Forward threshold': chosen on walk-forward scores inside the first 70\\%.", "\\footnotesize")
K = S["K"]; c = lambda x: f"{f(x['lift'])} {ci(x['lift_ci'])} & {f(x['auc'])} {ci(x['auc_ci'])}"
tab("spc", "Monitoring and anomaly-detection baselines fitted to earlier passed runs only, with 95\\% moving-block bootstrap intervals.", "lllll", " & \\multicolumn{2}{l}{Chronological (471 runs, 26 failures)} & \\multicolumn{2}{l}{Walk-forward (1,067 runs, 45 failures)} \\\\ Method & Lift & ROC-AUC & Lift & ROC-AUC", [f"{k} & {c(v['chrono'])} & {c(v['wf'])}" for k, v in K.items()], size="\\footnotesize")
G = S["G"]; tab("tuned", "Nested hyperparameter tuning (ROC-AUC). The last column is the paired difference on the last 30\\% of runs.", "lllll", "Model & Random, all runs & Random, last 30\\% & Chronological, last 30\\% & Difference", [f"{NM[m]} & " + " & ".join(f"{f(G[m][k]['auc'])} {ci(G[m][k]['auc_ci'])}" for k in ("random", "random_last", "chrono", "gap")) for m in M], size="\\footnotesize")
F = S["F"]; q = lambda m, i: f"{f(F[m]['auc'][i])} ({f(F[m]['auc_sd'][i])})"
tab("shuffle", "Negative control: ROC-AUC after the run order was shuffled. Mean (standard deviation) over ten shuffles; the last column is the paired difference on the last 30\\% of the shuffled order.", "llllll", "Model & Random 5-fold & Blocked 5-fold & First 70\\%/last 30\\% & Walk-forward & Random minus 70/30", [f"{NM[m]} & " + " & ".join(q(m, i) for i in range(4)) + f" & {f(F[m]['gapa'])} ({f(F[m]['gapa_sd'])})" for m in M], size="\\footnotesize")
h = S["H"]["sub"]; w = lambda v: f"{f(v[0][1])} ({f(v[1][1])})"
tab("subsets", "ROC-AUC on the last 30\\% of runs for models restricted to 101 sensors. Mean (standard deviation) over 20 draws for the drifting and random subsets; the stable set has exactly 101 sensors.", "llll", "Model & Stable sensors & Drifting sensors & Random sensors", [f"{NM[m]} & {f(h[m]['stable'][1])} & {w(h[m]['drift'])} & {w(h[m]['rand'])}" for m in M])

# ---------------------------------------------------------------- macros
g = pd.read_csv(ROOT / "reports/control_datasets.csv"); gv = lambda ds, m, p: g[g.dataset.str.startswith(ds) & (g.model == m) & (g.protocol == p)].iloc[0].value
adv = pd.read_csv(ROOT / "reports/adversarial_validation.csv").adversarial_auc; advs = pd.read_csv(ROOT / "reports/adversarial_by_sensor_set.csv").adversarial_auc
mac = {}
for m in M:
    for k, n in (("random", "Rand"), ("random_last", "RandLast"), ("random_wf", "RandWf"), ("chrono", "Chr"), ("windows", "Win"), ("wf150", "WfA"), ("wf25", "WfC"), ("wf10", "WfD"), ("block0", "Blk"), ("block100", "Gap"), ("slide25", "Slide")):
        mac[f"{m}{n}Auc"] = f(A[m][k]["auc"]); mac[f"{m}{n}Lift"] = f(A[m][k]["lift"]); mac[f"{m}{n}AucCI"] = f"{f(A[m][k]['auc_ci'][0])} to {f(A[m][k]['auc_ci'][1])}"; mac[f"{m}{n}Ap"] = f(A[m][k]["ap"], 3)
    mac[f"{m}RandLastSd"] = f(A[m]["random_last"]["sd_lift"])
    for k, n in (("chrono", "Chr"), ("windows", "Win"), ("wf150", "WfA"), ("wf25", "WfC"), ("wf10", "WfD")):
        v = B[m][k + "_L30"]; mac[f"{m}Gap{n}Auc"] = f(v["auc"]); mac[f"{m}Gap{n}AucCI"] = f"{f(v['auc_ci'][0])} to {f(v['auc_ci'][1])}"; mac[f"{m}Gap{n}Ap"] = f(v["ap"], 3); mac[f"{m}Gap{n}ApCI"] = f"{f(v['ap_ci'][0], 3)} to {f(v['ap_ci'][1], 3)}"
    mac[f"{m}Share"] = f"{100 * D[m]['share_auc']:.0f}"; mac[f"{m}NullAuc"] = f(D[m]["null_auc"]); mac[f"{m}Within"] = f(D[m]["w50"]); mac[f"{m}WithinCI"] = f"{f(D[m]['w50_ci'][0])} to {f(D[m]['w50_ci'][1])}"
for k, n in (("random", "TimeRand"), ("random_last", "TimeLast"), ("random_wf", "TimeWf"), ("trail_wf", "Trail")): mac[n + "Auc"] = f(A["TIME"][k]["auc"]); mac[n + "Lift"] = f(A["TIME"][k]["lift"]); mac[n + "AucCI"] = f"{f(A['TIME'][k]['auc_ci'][0])} to {f(A['TIME'][k]['auc_ci'][1])}"
hh = S["H"]; mac.update(KSn=hh["n"], KSiid=hh["iid"], KSiidPct=f"{100 * hh['iid'] / hh['n']:.0f}", KSfdr=hh["block_fdr"], KSnom=hh["block_nominal"], KSnomPct=f"{100 * hh['block_nominal'] / hh['n']:.0f}", KStop=hh["top_iid"], KSmed=f(hh["median_ks"]), KSnull=f(hh["null_ks"]), KSmax=f(hh["max_ks"]), NStable=hh["n_st"], NDrift=hh["n_dr"], KSst=f(hh["ks_st"]), KSdr=f(hh["ks_dr"]),
            MdeLast=f(S["power"]["last"]), MdeWf=f(S["power"]["wf"]), DaysThirty=f"{S['time']['d30']:.1f}", DaysFifty=f"{S['time']['d50']:.1f}", DaysHundred=f"{S['time']['d100']:.1f}", AdvAll=f(adv[0]), AdvCtl=f(adv[4]), AdvStable=f(advs[0]))
for m, n in (("Random forest", "RF"), ("XGBoost", "XGB"), ("Logistic regression", "LR")):
    mac[f"Gas{n}Rand"] = f(gv("Gas", m, "Random stratified 5-fold")); mac[f"Gas{n}Wf"] = f(gv("Gas", m, "Walk-forward")); mac[f"Aif{n}Rand"] = f(gv("AI4I", m, "Random stratified 5-fold")); mac[f"Aif{n}Wf"] = f(gv("AI4I", m, "Walk-forward"))
c_ = S["cluster"]; mac.update(ClAfter=f"{100 * c_['after_fail']:.1f}", ClPass=f"{100 * c_['after_pass']:.1f}", ClNull=f"{100 * c_['null']:.1f}", ClP=f(c_["p"], 3), ClN=c_["n_after"], ClFail=c_["n_fail"], ValFail=c_["val"])
for r in S["J"]: mac[f"Scr{r['m']}Flag"] = r["flagged"]; mac[f"Scr{r['m']}Hit"] = r["caught"]; mac[f"Scr{r['m']}Exp"] = f(r["exp"], 1); mac[f"Scr{r['m']}P"] = f(r["p"])
(OUT / "numbers.tex").write_text("% generated by src/build_paper.py\n" + "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in mac.items()) + "\n", encoding="utf8")

# ---------------------------------------------------------------- figures
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": .7, "legend.frameon": False, "pdf.fonttype": 42})
C = {"LR": "#0072B2", "RF": "#D55E00", "XGB": "#009E73", "TIME": "#555555"}; MK = {"LR": "o", "RF": "s", "XGB": "^", "TIME": "D"}
sv = lambda fig, n: (fig.savefig(OUT / f"figures/{n}.pdf", bbox_inches="tight"), plt.close(fig))
X, y, t = load_secom(); wk = pd.DataFrame({"t": t, "y": y}).set_index("t").resample("W").y.agg(["mean", "size", "sum"]); wk = wk[wk["size"] > 0]
fig, ax = plt.subplots(2, 1, figsize=(6.3, 3.3), sharex=True, gridspec_kw={"height_ratios": [2, 1], "hspace": .12}); n, k = wk["size"], wk["sum"]; z = 1.96; ph = k / n; den = 1 + z * z / n; mid = (ph + z * z / (2 * n)) / den; hw = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
ax[0].errorbar(wk.index, 100 * ph, yerr=[100 * np.maximum(ph - mid + hw, 0), 100 * np.maximum(mid + hw - ph, 0)], fmt="o-", color=C["LR"], ms=4, lw=1.1, capsize=2, elinewidth=.8); ax[0].axhline(100 * y.mean(), color="#777", ls="--", lw=.8); ax[0].text(1.01, 100 * y.mean(), "overall\n6.6%", transform=ax[0].get_yaxis_transform(), ha="left", va="center", color="#444", fontsize=8); ax[0].set_ylabel("Failure rate (%)")
ax[1].bar(wk.index, n, width=5, color="#B8C4CE"); ax[1].set_ylabel("Runs per week"); c0 = t[int(len(y) * .7)]
for a in ax: a.axvline(c0, color="k", lw=.8, ls=":")
ax[0].text(c0, ax[0].get_ylim()[1] * .97, " 70/30 split", va="top", fontsize=8); sv(fig, "fig_timeline")

fig, ax = plt.subplots(1, 3, figsize=(6.5, 2.7), sharey=True); GR = [("Last 30% of runs", [("random_last", "Random\n5-fold"), ("chrono", "Chrono-\nlogical")]), ("Last 60% of runs", [("random_win", "Random\n5-fold"), ("windows", "Three\nwindows")]), ("Runs 501–1,567", [("random_wf", "Random\n5-fold"), ("wf150", "Forward\n150"), ("wf25", "Forward\n25"), ("wf10", "Forward\n10")])]
for a, (ti, ks) in zip(ax, GR):
    for j, m in enumerate(M):
        xx = np.arange(len(ks)) + (j - 1) * .2; v = [A[m][k] for k, _ in ks]; e = [q_["auc"] for q_ in v]; a.errorbar(xx, e, yerr=[[u - q_["auc_ci"][0] for u, q_ in zip(e, v)], [q_["auc_ci"][1] - u for u, q_ in zip(e, v)]], fmt=MK[m], color=C[m], ms=4.5, capsize=2, elinewidth=.9, label=NM[m])
    a.axhline(.5, color="#777", ls="--", lw=.8); a.set_xticks(range(len(ks)), [l for _, l in ks], fontsize=7.5); a.set_title(ti, fontsize=9); a.set_xlim(-.5, len(ks) - .5)
ax[0].set_ylabel("ROC-AUC (95% interval)"); hd, lb = ax[0].get_legend_handles_labels(); fig.legend(hd, lb, ncol=3, loc="lower center", bbox_to_anchor=(.5, -.1)); fig.tight_layout(); sv(fig, "fig_paired")

E = S["E"]; fig, ax = plt.subplots(figsize=(4.8, 2.9))
for m in M + ["TIME"]:
    x = [r["b"] for r in E[m]]; ax.errorbar(x, [r["auc"] for r in E[m]], yerr=[r["sda"] for r in E[m]], fmt=MK[m] + ("--" if m == "TIME" else "-"), color=C[m], ms=4, lw=1.1, capsize=2, elinewidth=.8, label=NM[m])
ax.axhline(.5, color="#777", ls="--", lw=.8); ax.set_xscale("log"); ax.set_xticks([1, 5, 10, 25, 50, 100, 313], ["1\n(random)", "5", "10", "25", "50", "100", "313\n(blocked)"]); ax.minorticks_off(); ax.set_xlabel("Block length used to build the folds (runs)"); ax.set_ylabel("ROC-AUC, all runs"); ax.legend(fontsize=7.5, ncol=2); sv(fig, "fig_blocklength")

fig, ax = plt.subplots(figsize=(4.8, 2.5))
for i, m in enumerate(M):
    a_, n_ = A[m]["random"]["auc"] - .5, D[m]["null_auc"] - .5; ax.barh(2 - i, n_, left=.5, color="#9AA5B1", height=.55, label="Local failure rate (labels permuted in blocks)" if i == 0 else None); ax.barh(2 - i, a_ - n_, left=.5 + n_, color=C["LR"], height=.55, label="Remaining sensor–failure association" if i == 0 else None)
ax.set_yticks([2, 1, 0], [NM[m] for m in M]); ax.set_xlabel("ROC-AUC"); ax.set_xlim(.5, .75); ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(.45, -.22), ncol=1); sv(fig, "fig_decomposition")
# schematic of the validation protocols; proportions follow the real run counts, the random folds are drawn as 5% cells
fig, ax = plt.subplots(figsize=(6.3, 3.0)); TR, TE, NO = C["LR"], C["RF"], "#E9ECEF"; rs = np.random.default_rng(3)
def row(y0, segs, h=.7):
    for a_, b_, c__ in segs: ax.barh(y0, b_ - a_, left=a_, height=h, color=c__, edgecolor="white", lw=.4)
cells = np.ones(40, int); cells[rs.choice(40, 8, replace=False)] = 2
rows_ = [("Random 5-fold (one fold)", [(i / 40, (i + 1) / 40, TE if v == 2 else TR) for i, v in enumerate(cells)]), ("Blocked 5-fold (one fold)", [(0, .4, TR), (.4, .6, TE), (.6, 1, TR)]), ("Chronological 70/30", [(0, .7, TR), (.7, 1, TE)]),
         ("Three windows", [(0, .4, TR), (.4, .6, TE), (.6, 1, NO)]), ("", [(0, .6, TR), (.6, .8, TE), (.8, 1, NO)]), ("", [(0, .8, TR), (.8, 1, TE)]),
         ("Walk-forward (every 150 runs)", [(0, .32, TR), (.32, .415, TE), (.415, 1, NO)]), ("", [(0, .415, TR), (.415, .51, TE), (.51, 1, NO)]), ("", [(0, .51, TR), (.51, .606, TE), (.606, 1, NO)])]
ys, yy = [], 0
for i, (lab, sg) in enumerate(rows_):
    yy -= 0 if i == 0 else (1.35 if lab else .82); ys.append(yy); row(yy, sg)
    if lab: ax.text(-.015, yy, lab, ha="right", va="center", fontsize=8.5)
ax.text(.5, ys[-1] - .85, "$\\cdots$ continued to the last run", ha="center", va="center", fontsize=8)
ax.annotate("", xy=(1, ys[-1] - 1.35), xytext=(0, ys[-1] - 1.35), arrowprops=dict(arrowstyle="->", lw=.8)); ax.text(.5, ys[-1] - 1.75, "Production sequence (run 1 to 1,567)", ha="center", va="center", fontsize=8.5)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c__) for c__ in (TR, TE, NO)], ["Training runs", "Evaluated runs", "Not used in this step"], ncol=3, loc="lower center", bbox_to_anchor=(.5, 1.0), fontsize=8); ax.set_xlim(0, 1); ax.set_ylim(ys[-1] - 2.1, .5); ax.axis("off"); sv(fig, "fig_protocols")
print("tables, figures and", len(mac), "numbers written")

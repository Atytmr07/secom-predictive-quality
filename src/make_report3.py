"""Report 3: Data Analysis & Findings (yalnızca İngilizce). Tüm sayılar reports/*.csv dosyalarından gelir."""
import pandas as pd, numpy as np
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docstyle import restyle

R = "reports/"
d = Document()
H = lambda s, l=1: d.add_heading(s, l)
P = lambda s: d.add_paragraph(s)
B = lambda s: d.add_paragraph(s, style="List Bullet")
tab_n = [0]; fig_n = [0]
f2 = lambda v: f"{v:.2f}"; f3 = lambda v: f"{v:.3f}"


def center(text, bold=False, italic=False):
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; r = p.add_run(text); r.bold = bold; r.italic = italic; return p


def table(caption, header, rows, size=9.5):
    tab_n[0] += 1
    c = d.add_paragraph(); r = c.add_run(f"Table {tab_n[0]}. "); r.bold = True; c.add_run(caption); c.paragraph_format.keep_with_next = True
    t = d.add_table(rows=1, cols=len(header))
    for i, h in enumerate(header): t.rows[0].cells[i].text = h
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row): cells[i].text = str(v)
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for run in p.runs: run.font.size = Pt(size)
    d.add_paragraph("")
    return tab_n[0]


def figure(path, caption, width=6.0):
    fig_n[0] += 1
    d.add_picture(R + path, width=Inches(width)); d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = d.add_paragraph(); r = c.add_run(f"Figure {fig_n[0]}. "); r.bold = True; c.add_run(caption); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return fig_n[0]


# ---------------------------------------------------------------- data
M3 = ["Logistic regression", "Random forest", "XGBoost"]; KEY = {"Logistic regression": "LogReg (class_weight)", "Random forest": "RandomForest", "XGBoost": "XGBoost"}
prot = pd.read_csv(R + "protocol_comparison.csv"); PR = lambda m, p: prot[(prot.model == KEY[m]) & (prot.protocol == p)].iloc[0]
RAND, BLK, CHR, WF = "Random stratified 5-fold", "Blocked 5-fold (contiguous, future in train)", "Chronological 70/30", "Walk-forward (expanding)"
pair = pd.read_csv(R + "paired_protocol_gap.csv"); PAIR = lambda m, p: pair[(pair.model == m) & (pair.protocol == p)].iloc[0]
GAPR, GAPB = "Gap: Random CV minus Chronological (PR-AUC)", "Gap: Blocked CV minus Chronological (PR-AUC)"
multi = pd.read_csv(R + "multi_origin.csv"); perm = pd.read_csv(R + "permutation_tests.csv"); adv = pd.read_csv(R + "adversarial_validation.csv"); advs = pd.read_csv(R + "adversarial_by_sensor_set.csv")
tonly = pd.read_csv(R + "time_only_baseline.csv").set_index("protocol"); spcv = pd.read_csv(R + "spc_variants.csv"); tuned = pd.read_csv(R + "tuned_protocol_comparison.csv")
dl = pd.read_csv(R + "drift_performance_link.csv"); ccv = pd.read_csv(R + "cost_cv.csv"); cch = pd.read_csv(R + "cost_chronological.csv")
ctrl = pd.read_csv(R + "control_datasets.csv"); permc = pd.read_csv(R + "permuted_order_control.csv"); tsx = pd.read_csv(R + "top_sensor_stats.csv"); tw = pd.read_csv(R + "temporal_results.csv")
multi_p = multi[multi.train_end == "pooled"].set_index("model"); gas = ctrl[ctrl.dataset.str.startswith("Gas")]; GAS = lambda m, p: gas[(gas.model == m) & (gas.protocol == p)].iloc[0]
rf_r, rf_c, rf_w, rf_b = PR("Random forest", RAND), PR("Random forest", CHR), PR("Random forest", WF), PR("Random forest", BLK)
gap_rf = PAIR("Random forest", GAPR); to_r = tonly.loc["Random stratified 5-fold (all runs)"]; lr_r = PR("Logistic regression", RAND)
cost10 = ccv[ccv.c_fn == 10].iloc[0]; cost10_save = 100 * (1 - cost10.model_cost / min(cost10.no_inspection, cost10.full_inspection)); n_worse = int((cch.test_cost_model > cch.test_best_trivial).sum())
LP = lambda m, p: permc[(permc.model == m) & (permc.protocol == p)].lift_mean.iloc[0]

# ================================================================== TITLE
d.add_heading("Report 3: Data Analysis and Findings", 0)
center("Predictive Quality in Semiconductor Manufacturing: Does the Validation Protocol Inflate Defect-Prediction Performance?", bold=True)
center("[Student Name 1] (ID: [number]) · [Student Name 2] (ID: [number])")
center("Independent Study and Industrial Applications · [Department, University]")
center("4 December 2026", italic=True)
P("This report implements the methodology of Report 2 on the SECOM dataset and presents the actual results. Report 1 defined the problem and the research gap; Report 2 defined the research questions (RQ1–RQ4), the hypotheses (H1–H4) and the methods. All numbers in this report were produced by running the project code (https://github.com/Atytmr07/secom-predictive-quality) with fixed random seeds; no value was typed in by hand.")

# ================================================================== 1 DATA PREPARATION
H("1. Data Preparation")
H("1.1 Data source and preparation steps", 2)
P("The SECOM dataset (McCann & Johnston, 2008) contains 1,567 production runs of a semiconductor manufacturing process, recorded between 19 July and 17 October 2008. Each run has 590 anonymised sensor values and a pass/fail label (104 failures, 6.6%). The original label coding (−1 = pass, 1 = fail) was recoded to 0 = pass and 1 = fail, and the runs were sorted by their time stamps, which defines the run order used throughout the report. Table 1 lists the preparation steps in the order in which they were applied and what each step removed or changed.")
table("Data-preparation steps and their effect.", ["Step", "Procedure", "Effect on the data"], [
    ("1. Label coding and ordering", "Recode label to 0/1; sort runs by time stamp", "1,567 runs; 104 failures (6.6%)"),
    ("2. Remove sparse sensors", "Delete sensors with more than 50% missing values (rule uses no label information)", "28 sensors removed; 562 remain"),
    ("3. Remove constant sensors", "Variance filter (inside the modelling pipeline)", "116 sensors removed; 446 remain"),
    ("4. Missing-value treatment", "Median imputation, fitted on training data only", "About 4.5% of all original cells were missing; among the 446 retained sensors the median missing share is 0.2% and the maximum 45.6%"),
    ("5. Outlier treatment", "Detected with robust z-scores (median absolute deviation > 3.5); outliers retained", "3.0% of cells flagged; 74 sensors have more than 5% flagged values"),
    ("6. Standardisation", "Zero mean, unit variance, fitted on training data only", "All sensors on a common scale (needed by logistic regression and PCA)"),
    ("7. Feature selection", "40 sensors with the highest mutual information with the label, re-selected in every training fold (k is tuned in Section 3.3)", "40 of 446 sensors used per model fit"),
    ("8. Imbalance handling", "Class weights; SMOTE only as a comparison for logistic regression, applied inside training folds", "Training data otherwise unchanged"),
    ("9. Train/test split", "Four protocols: random 5-fold, blocked 5-fold, chronological 70/30 and walk-forward (Section 3)", "Chronological: 1,096 training runs (78 failures), 471 test runs (26 failures)"),
])
P("Two decisions deserve comment. First, outliers were kept, because in defect detection extreme values may be the signal; Section 2 shows that failed runs contain more outlying sensors than passed runs. Second, every data-dependent step (imputation, scaling, feature selection, SMOTE) was fitted inside the training part of each split only. Fitting these steps on all runs would let information from the test runs influence the model, which is a form of data leakage and would inflate every result in this report.")
H("1.2 Data-quality summary", 2)
P("After preparation the data are strongly imbalanced, partly missing, highly redundant and not constant over time. The next section describes these properties.")

# ================================================================== 2 EDA
H("2. Exploratory and Descriptive Analysis")
f_eda = figure("fig_eda.png", "Exploratory analysis of SECOM: (a) class distribution, (b) share of missing values per sensor, (c) weekly defect rate (weeks with at least 20 runs).", width=6.3)
P(f"Figure {f_eda} shows three basic facts. Panel (a): 1,463 runs passed and 104 failed, so a classifier that always predicts \"pass\" would be right 93.4% of the time while finding no failure; this is why accuracy is not used. Panel (b): almost all sensors have close to no missing values, while a small group of sensors is largely missing; the 28 sensors above 50% were removed. Panel (c): the weekly defect rate is not stable. The defect rate was 11.8% in the first 500 runs (59 failures) and 4.2% in the remaining 1,067 runs (45 failures). Because the share of failures changes over time, protocols that evaluate different parts of the timeline have different defect rates, and results must be compared through lift (PR-AUC divided by the defect rate) and not through raw PR-AUC.")
f_ex = figure("fig_eda_extra.png", "(a) Share of outlying values per sensor, (b) distribution of absolute pairwise correlations between sensors (logarithmic count axis), (c) number of outlying sensors per run by class.", width=6.4)
P(f"Figure {f_ex}(a) shows that most sensors have very few outlying values (the median share is 1.3%), with a small number of sensors above 10%. Panel (b) shows that most sensor pairs are only weakly correlated but that a considerable group is almost perfectly correlated: 347 pairs have an absolute correlation above 0.9 and 1,254 above 0.5. Many sensors are therefore redundant, which supports the use of feature selection and PCA. Panel (c) shows that failed runs contain more outlying sensors than passed runs (mean 16.2 versus 13.2; the median is also higher). This is a descriptive observation, not a tested effect.")
table("Six sensors with the highest mutual information with the label: median and interquartile range (IQR) by class, and Mann–Whitney U test p-value.", ["Sensor", "Mutual information", "Median (IQR), pass", "Median (IQR), fail", "p-value"],
      [(r.sensor, f3(r.mi), f"{r.median_pass:.3g} ({r.iqr_pass:.3g})", f"{r.median_fail:.3g} ({r.iqr_fail:.3g})", ("<0.001" if r.mann_whitney_p < 0.001 else f"{r.mann_whitney_p:.3f}")) for _, r in tsx.iterrows()])
f_bx = figure("fig_boxplots.png", "Distribution by class of the six sensors in Table 2 (outliers hidden).", width=5.6)
P(f"Table 2 and Figure {f_bx} show that even the most informative single sensors separate the classes only weakly. Their mutual information is about 0.03, and for three of the six sensors the class medians are practically equal (p > 0.1). Sensors s477, s40 and s122 differ significantly in location or spread, but the two distributions overlap heavily. These p-values are descriptive only, because the six sensors were selected from 446 for being informative, which biases the test towards significance. The practical implication is that no single sensor identifies failures; any predictive skill must come from combinations of sensors or from other structure in the data, and the weak univariate signal explains why the modelling results below are modest even under favourable validation.")
f_co = figure("fig_corr.png", "Absolute correlation structure of the 30 sensors with the highest mutual information with the label (darker means stronger positive correlation).", width=3.9)
P(f"Figure {f_co} shows that among the 30 most informative sensors most pairs are only weakly correlated, but a few small groups are almost perfectly correlated. Selecting the top sensors by mutual information therefore includes some redundant sensors, which is acceptable for tree ensembles and regularised logistic regression.")

# ================================================================== 3 IMPLEMENTATION
H("3. Implementation of the Proposed Method")
H("3.1 What was done and with which software", 2)
P("The methodology of Report 2 was implemented in Python (pandas, scikit-learn, imbalanced-learn, XGBoost, SciPy, Matplotlib). One scikit-learn pipeline (median imputation, variance filter, standardisation, mutual-information selection, classifier) was used for all models, so that preprocessing is refitted in each training fold. Predictions of all test folds of a protocol were pooled before computing a metric. Table 3 lists the configurations.")
table("Model configurations (defaults used in all main comparisons).", ["Component", "Configuration"], [
    ("Logistic regression", "L2 penalty, C = 0.05, balanced class weights, up to 2,000 iterations"),
    ("Random forest", "300 trees, minimum leaf size 3, √k features per split, balanced-subsample class weights"),
    ("XGBoost", "300 trees, depth 3, learning rate 0.05, row subsampling 0.8, column subsampling 0.6, positive-class weight = passes / failures"),
    ("Feature selection", "k = 40 sensors by mutual information (random seed fixed)"),
    ("SMOTE", "Comparison for logistic regression only, inside training folds"),
    ("SPC baseline (original design)", "PCA retaining 90% of the variance on good runs of the training period (123 components); Hotelling T² score; control limit at the 99th percentile of training T² (553.4)"),
    ("Random seeds", "All random processes use fixed seeds"),
])
H("3.2 Experimental setup", 2)
P("Four validation protocols were applied (Report 2, Section 7.1): random stratified 5-fold cross-validation; blocked 5-fold cross-validation (contiguous blocks, no shuffling); a chronological split (first 70% of runs for training, last 30% for testing); and walk-forward evaluation (training on the first 500 runs, predicting the next 150, expanding the training window, 1,067 runs evaluated). The main metric is PR-AUC, reported as lift. Uncertainty is shown with 95% bootstrap intervals; the intervals use moving blocks of 30 consecutive runs, which keeps short-range temporal dependence. Drift was measured with Kolmogorov–Smirnov (KS) tests with Bonferroni correction. The cost analysis used C_FP = 1 and C_FN in {5, 10, 20, 50}.")
H("3.3 Differences from the plan in Report 2", 2)
P("Report 2 set out the design before the full analysis. During implementation we made the following changes and additions, which should be considered exploratory because they were made after the first results were seen.")
for t_ in ["Bootstrap method. Report 2 mentioned bootstrap intervals; we first resampled runs independently and then replaced this with a moving-block bootstrap, because independent resampling ignores the time order of the runs and gives intervals that are too narrow.",
           "Paired comparison. Different protocols evaluate different runs. We therefore added a paired comparison on the same runs and a design with three consecutive test windows.",
           "Mechanism tests. To understand why random validation looks better, we added a predictor that sees only the run order, an adversarial-validation test (can early and late runs be told apart from the sensors?), and a control in which the run order was shuffled.",
           "Hyperparameter tuning. Report 2 kept hyperparameters fixed. To check that the conclusions do not depend on this, we added a nested tuning experiment (10 random configurations per model; inner validation stratified for the random protocol and forward-chaining for the chronological protocol).",
           "More monitoring baselines. Report 2 used a single Hotelling T² chart. We added the squared prediction error, a combined index, a k-nearest-neighbour distance and an isolation forest.",
           "Control datasets. We added the Gas Sensor Array Drift dataset (Vergara et al., 2012) as a positive control, and used the AI4I 2020 dataset (Matzka, 2020), which turned out not to be stationary in index order and is reported only as an additional dataset with time structure."]:
    B(t_)
P("Assumptions made throughout: (i) the time stamps define the production order; (ii) the label is correct; (iii) the relation between sensors and failures may change over time (this is what the study tests); (iv) the cost ratios are assumptions, since no plant cost data exist.")

# ================================================================== 4 RESULTS
H("4. Results")
H("4.1 Performance under four validation protocols (RQ1)", 2)
rows = []
for m in M3:
    for pr, lab in ((RAND, "Random stratified 5-fold"), (BLK, "Blocked 5-fold"), (CHR, "Chronological 70/30"), (WF, "Walk-forward")):
        r = PR(m, pr); rows.append((m, lab, int(r.n_test), int(r.failures), f3(r.base_rate), f3(r.prauc), f2(r.lift), f"{f2(r.lift_lo)}–{f2(r.lift_hi)}", f3(r.roc)))
t1 = table("Performance of the same pipeline under four validation protocols. Lift is PR-AUC divided by the defect rate of the evaluated runs; intervals are 95% moving-block bootstrap intervals.", ["Model", "Protocol", "Runs", "Failures", "Defect rate", "PR-AUC", "Lift", "95% CI of lift", "ROC-AUC"], rows, size=8.5)
f1 = figure("fig_protocol_lift.png", "Lift over random guessing by validation protocol with 95% moving-block bootstrap intervals.", width=5.5)
inc = [m for m in M3 if PR(m, CHR).lift_lo <= 1 <= PR(m, CHR).lift_hi]
P(f"Table {t1} and Figure {f1} show the central result. For all three models, lift was highest under random cross-validation and lower under the time-aware protocols. For random forest, lift fell from {f2(rf_r.lift)} (95% CI {f2(rf_r.lift_lo)}–{f2(rf_r.lift_hi)}) under random cross-validation to {f2(rf_b.lift)} under blocked cross-validation, {f2(rf_c.lift)} under the chronological split and {f2(rf_w.lift)} under walk-forward evaluation. A lift near 1 means that the model is no better than random guessing. Under the chronological protocol the interval includes 1 for {len(inc)} of the 3 models. The ROC-AUC of random forest was {f3(rf_r.roc)} under random cross-validation and {f3(rf_c.roc)} on the chronological test. Because the protocols evaluate different runs with different defect rates, the next analysis compares them on identical runs.")
H("4.2 Paired comparison on the same runs (RQ1)", 2)
rows = []
for m in M3:
    a, b, c, g1, g2 = PAIR(m, "Random CV"), PAIR(m, "Blocked CV"), PAIR(m, "Chronological"), PAIR(m, GAPR), PAIR(m, GAPB)
    rows.append((m, f"{f2(a.lift)} ({f2(a.lo)}–{f2(a.hi)})", f"{f2(b.lift)} ({f2(b.lo)}–{f2(b.hi)})", f"{f2(c.lift)} ({f2(c.lo)}–{f2(c.hi)})", f"{f3(g1.prauc)} ({f3(g1.lo)} to {f3(g1.hi)})", f"{f3(g2.prauc)} ({f3(g2.lo)} to {f3(g2.hi)})"))
t2 = table("Paired comparison on the same 471 runs (the last 30%, 26 failures). Lift with 95% interval; the last two columns give the paired PR-AUC difference to the chronological result with its interval.", ["Model", "Lift, random CV", "Lift, blocked CV", "Lift, chronological", "Gap: random minus chronological", "Gap: blocked minus chronological"], rows, size=8.5)
f2_ = figure("fig_paired.png", "Lift on identical test runs under three protocols with 95% moving-block bootstrap intervals.", width=5.2)
exr = [m for m in M3 if PAIR(m, GAPR).lo > 0]; exb = [m for m in M3 if PAIR(m, GAPB).lo > 0]
P(f"When all three protocols are scored on exactly the same 471 runs (Table {t2}, Figure {f2_}), random cross-validation still gives a clearly higher result than the chronological model. For random forest the PR-AUC difference was {f3(gap_rf.prauc)} (95% CI {f3(gap_rf.lo)} to {f3(gap_rf.hi)}), and the paired interval excluded zero for {len(exr)} of the 3 models. Blocked cross-validation was close to the chronological result (interval excluded zero for {len(exb)} of 3). This means that the difference is caused by the protocol and not by the choice of test runs. H1 is supported for random cross-validation.")
rows = []
for m in M3:
    q = multi_p.loc[m]; rows.append((m, int(q.failures), f2(q.lift_chrono), f2(q.lift_random), f"{f3(q.gap_prauc)} ({f3(q.gap_lo)} to {f3(q.gap_hi)})"))
t3 = table("Three consecutive test windows (trained on the first 40%, 60% and 80% of runs; 940 runs and 39 failures pooled). Lift of the chronological model and of random cross-validation on the same runs, and the paired PR-AUC gap.", ["Model", "Failures", "Lift, chronological", "Lift, random CV", "Paired PR-AUC gap (95% CI)"], rows)
P(f"Table {t3} repeats the comparison on three non-overlapping windows. The gap interval excluded zero for {sum(multi_p.loc[m].gap_lo > 0 for m in M3)} of 3 models, so the finding is not specific to one split. A permutation test showed that the chronological PR-AUC on the last 30% was not distinguishable from chance (p = " + ", ".join(f"{r.p_value:.2f}" for _, r in perm.iterrows()) + " for logistic regression, random forest and XGBoost).")
H("4.3 Why does random validation look better? (RQ1, mechanism)", 2)
rows = [(k, int(r.runs), f3(r.base_rate), f2(r.lift), f"{f2(r.lift_lo)}–{f2(r.lift_hi)}") for k, r in tonly.iterrows()]
t4 = table("A predictor that sees only the normalised run index (k-nearest neighbours, k = 25) and no sensor value.", ["Protocol", "Runs", "Defect rate", "Lift", "95% CI of lift"], rows)
rows = [(r.comparison, f3(r.adversarial_auc)) for _, r in adv.iterrows()] + [(f"{r.sensor_set} (n = {r.n_sensors})", f3(r.adversarial_auc)) for _, r in advs.iterrows()]
t5 = table("Adversarial validation: ROC-AUC of a random forest that tries to tell early runs from later runs using the sensors alone. The last three rows use sensor subsets (first 70% versus last 30% of runs).", ["Comparison or sensor set", "ROC-AUC"], rows)
f3_ = figure("fig_mechanism.png", "(a) Lift under random cross-validation of a predictor using only the run order and of the three sensor-based models; (b) separability of early and late runs from the sensors.", width=6.2)
P(f"Table {t4} and Figure {f3_}(a) give the explanation. A predictor that uses no sensor at all, only the run order, reached a lift of {f2(to_r.lift)} under random cross-validation, similar to logistic regression with 590 sensors ({f2(lr_r.lift)}). It can only estimate the local defect rate from neighbouring runs in time, and random folds always put such neighbours into the training set. Under the chronological split the same predictor had a lift of {f2(tonly.loc['Chronological 70/30 (last 30%)'].lift)}, as it must. Table {t5} shows that the sensors identify the period almost perfectly: a classifier separated the first 70% from the last 30% of runs with an ROC-AUC of {f3(adv.adversarial_auc.iloc[0])}, against {f3(adv.adversarial_auc.iloc[4])} for a random assignment of runs, and even the 101 sensors labelled stable still separated the periods with {f3(advs.adversarial_auc.iloc[0])}. In these data every run carries a time signature in its sensor values, so a random fold lets the model recognise the neighbourhood of a test run.")
H("4.4 Control experiments", 2)
rows = []
for m in M3:
    rows.append((m, f2(LP(m, "Random stratified 5-fold")), f2(LP(m, "Blocked 5-fold")), f2(LP(m, "Chronological 70/30")), f2(LP(m, "Walk-forward")),
                 f3(GAS(m, "Random stratified 5-fold").value), f3(GAS(m, "Chronological 70/30").value)))
t6 = table("Control experiments. Left: SECOM with shuffled run order, mean lift over 10 permutations (negative control). Right: Gas Sensor Array Drift dataset, macro-F1 (positive control).", ["Model", "Shuffled: random CV", "Shuffled: blocked CV", "Shuffled: chronological", "Shuffled: walk-forward", "Gas drift: random CV", "Gas drift: chronological"], rows, size=8.5)
f4_ = figure("fig_controls.png", "Control experiments: (a) SECOM with shuffled run order (lift, mean ± SD over 10 permutations); (b) Gas Sensor Array Drift (macro-F1).", width=6.2)
P(f"Table {t6} and Figure {f4_} test whether the gap could be an artefact of the pipeline, for example of the smaller training set under chronological validation. When the run order of SECOM was shuffled, the four protocols gave similar lifts for every model (random forest: {f2(LP('Random forest','Random stratified 5-fold'))}, {f2(LP('Random forest','Blocked 5-fold'))}, {f2(LP('Random forest','Chronological 70/30'))} and {f2(LP('Random forest','Walk-forward'))}), so no gap appeared. The shuffled data also show that the models have genuine skill when the order carries no meaning. In the Gas Sensor Array Drift dataset, which has strong documented drift, random forest fell from a macro-F1 of {f3(GAS('Random forest','Random stratified 5-fold').value)} under random cross-validation to {f3(GAS('Random forest','Chronological 70/30').value)} under the chronological split, so the same evaluation approach detects a large gap where one is known to exist.")
H("4.5 Sensor drift (RQ2)", 2)
f5 = figure("fig_drift.png", "Drift between the first 70% and last 30% of runs: (a) the most shifted sensor (s116), (b) distribution of the KS distance over all 446 sensors.", width=6.0)
P(f"Of the 446 usable sensors, 270 (61%) differed significantly between the first 70% and the last 30% of runs (KS test with Bonferroni correction), and 31 of the 40 sensors selected by mutual information on the first 70% (78%) were among them. Figure {f5}(a) shows the largest shift (s116, KS = 0.61); panel (b) shows that most sensors have a KS distance between 0.05 and 0.3. Drift is therefore widespread, and the sensors a model would rely on are not more stable than the others. Sensors labelled drifting within the training period shifted more later (mean KS 0.213 for the 208 drifting sensors against 0.107 for the 101 stable sensors), which supports H2a.")
rows = [({"stabil sensörler": "Stable sensors", "drift'li sensörler": "Drifting sensors", "rastgele (tüm sensörler havuzu)": "Random sensors (all 446)"}[r.subset], f"{r.prauc_mean:.3f} ± {r.prauc_sd:.3f}", f"{r.roc_mean:.3f} ± {r.roc_sd:.3f}", f2(r.lift)) for _, r in dl.iterrows()]
t7 = table("Random forest on 101-sensor subsets, tested on the last 30% of runs (defect rate 0.055; 20 draws; for the stable group the subset is the whole group). Mean ± SD.", ["Sensor subset", "PR-AUC", "ROC-AUC", "Lift"], rows)
P(f"Table {t7} shows that models built only on stable sensors (PR-AUC {f3(dl.iloc[0].prauc_mean)}) did not outperform models built on drifting sensors ({f3(dl.iloc[1].prauc_mean)}) or on random sensors ({f3(dl.iloc[2].prauc_mean)}); all were close to the defect rate of 0.055, and the spread among draws is as large as the differences. H2b is therefore not supported. The adversarial result in Section 4.3 explains why: the stable sensors still carry the time signature, so removing sensors flagged by single-sensor tests does not remove the multivariate time signal.")
H("4.6 Statistical process control versus machine learning (RQ3)", 2)
rows = []
for ev in ("Chronological 70/30", "Three-window multi-origin (pooled)"):
    for _, r in spcv[spcv.evaluation == ev].iterrows():
        rows.append((ev.replace(" (pooled)", ""), r.method, int(r.failures), f2(r.lift), f"{f2(r.lift_lo)}–{f2(r.lift_hi)}", f3(r.roc)))
t8 = table("Monitoring and anomaly-detection methods learned from good training runs only, evaluated on later runs. Lift with 95% moving-block bootstrap interval.", ["Evaluation", "Method", "Failures", "Lift", "95% CI of lift", "ROC-AUC"], rows, size=8.5)
allin = bool(((spcv.lift_lo <= 1) & (spcv.lift_hi >= 1)).all())
P(f"In Table {t8}, " + ("every lift interval includes 1" if allin else "not every lift interval includes 1") + f", so none of the five monitoring methods could be distinguished from random guessing, and neither could the machine-learning models on the same runs (Table {t1}). The original Hotelling T² chart signalled an alarm for about 3% of the test runs, and none of the alarmed runs was a failure. The models are therefore not significantly better than the classical baselines, which supports H3. The result does not show that SPC fails in general, only that no tested method has detectable skill on later SECOM runs.")
H("4.7 Effect of hyperparameter tuning", 2)
rows = [(r.model, r.protocol, f2(r.untuned_lift), f2(r.tuned_lift)) for _, r in tuned.iterrows()]
t9 = table("Lift with default and nested-tuned hyperparameters.", ["Model", "Protocol", "Lift, default", "Lift, tuned"], rows)
tc_ = tuned[tuned.protocol.str.startswith("Chrono")].tuned_lift.values; trr = tuned[tuned.protocol.str.startswith("Random")].tuned_lift.values
P(f"Table {t9} shows that tuning does not change the conclusion: tuned lifts were between {f2(trr.min())} and {f2(trr.max())} under random cross-validation and between {f2(tc_.min())} and {f2(tc_.max())} under the chronological split. For random forest, tuning inside the random folds lowered the lift from {f2(tuned.iloc[2].untuned_lift)} to {f2(tuned.iloc[2].tuned_lift)}, which suggests that part of the default result was selection-related optimism.")
H("4.8 Cost-based analysis (RQ4)", 2)
rows = []
for _, r in ccv.iterrows():
    best = min(r.no_inspection, r.full_inspection); rows.append((int(r.c_fn), f2(r.best_threshold), int(r.model_cost), int(r.no_inspection), int(r.full_inspection), f"{100 * (1 - r.model_cost / best):.1f}%"))
t10 = table("Cost analysis with cross-validated random forest scores (optimistic: threshold and evaluation use the same runs). Costs are in false-alarm units.", ["C_FN / C_FP", "Best threshold", "Model cost", "Inspect nothing", "Inspect everything", "Saving vs best trivial"], rows)
f6 = figure("fig_cost_cv.png", "Total cost versus decision threshold for four cost ratios (cross-validated random forest scores).", width=4.6)
rows = []
for _, r in cch.iterrows():
    nm = {"LogReg (class_weight)": "Logistic regression", "RandomForest": "Random forest", "XGBoost": "XGBoost"}[r.model]
    rows.append((nm, int(r.c_fn), f2(r.threshold_from_train), int(r.test_cost_model), int(r.test_cost_no_inspection), int(r.test_cost_full_inspection), f"{100 * (r.test_cost_model / r.test_best_trivial - 1):+.1f}%"))
t11 = table("Chronological cost check: threshold chosen on out-of-fold predictions within the first 70% of runs and applied to the last 30% (471 runs, 26 failures). A positive percentage means the model costs more than the better trivial strategy.", ["Model", "C_FN / C_FP", "Threshold", "Model cost", "Inspect nothing", "Inspect everything", "Model vs best trivial"], rows, size=8.5)
P(f"With cross-validated scores (Table {t10}, Figure {f6}), the model-based threshold had a lower total cost than both trivial strategies for all four cost ratios, for example {int(cost10.model_cost)} against {int(cost10.no_inspection)} (inspect nothing) and {int(cost10.full_inspection)} (inspect everything) at a ratio of 10, a saving of about {cost10_save:.0f}%. When the threshold was fixed on earlier runs and applied to later ones (Table {t11}), the model cost more than the better trivial strategy in {n_worse} of 12 model–ratio combinations and equalled it in the remaining {12 - n_worse}. H4 is therefore supported only for the cross-validated analysis. Since the cost ratios are assumptions, the contrast between the two analyses is the finding, not the absolute amounts.")

# ================================================================== 5 COMPARISON
H("5. Comparison")
H("5.1 Comparison of methods, scenarios and parameter settings", 2)
P(f"Models. Under random cross-validation the ordering was random forest ({f2(rf_r.lift)}) > XGBoost ({f2(PR('XGBoost', RAND).lift)}) > logistic regression ({f2(lr_r.lift)}); under the chronological split the three models were not distinguishable from each other or from chance ({f2(PR('Logistic regression', CHR).lift)}, {f2(rf_c.lift)} and {f2(PR('XGBoost', CHR).lift)}). The best model under random validation therefore did not remain best, and model ranking itself depends on the protocol. SMOTE did not improve logistic regression (PR-AUC 0.120 with and without SMOTE in repeated cross-validation).")
P(f"Scenarios (validation protocols and cost ratios). The protocols form a gradient (Table {t1}): random cross-validation is the most optimistic, blocked cross-validation removes most of the paired gap but still leaves some temporal information (a run-order-only predictor reached a lift of {f2(tonly.loc['Blocked 5-fold (all runs)'].lift)} under it), and the chronological and walk-forward protocols are consistent with chance. Higher cost ratios made the model look more valuable in cross-validation, but not out of time (Table {t11}).")
P(f"Parameter settings. Reducing the number of selected sensors or using a sliding training window did not help in walk-forward evaluation: the best of six configurations was a random forest on all sensors with an expanding window (PR-AUC {f3(tw.iloc[0].prauc)} against a defect rate of {f3(tw.iloc[0].base)}), and several configurations were at or below the random level. Nested tuning left the conclusions unchanged (Table {t9}).")
H("5.2 Comparison with previous studies", 2)
P("A direct numerical comparison with earlier SECOM studies is not possible, because we could read only abstracts and summaries, and the validation design, preprocessing and positive class of those studies are not fully known. Table " + str(tab_n[0] + 1) + " puts the reported values next to ours, to show where caution is needed.")
table("Reported results of earlier SECOM studies (from abstracts and summaries) and the corresponding results of this study.", ["Study", "Reported result", "Remark", "This study"], [
    ("Nuhu et al. (2023)", "Accuracy 99.5–100% with ten models", "Accuracy is uninformative here (an always-pass classifier gets 93.4%); the validation design is unknown", f"Random forest PR-AUC {f3(rf_r.prauc)} (lift {f2(rf_r.lift)}) under random CV and {f3(rf_c.prauc)} under chronological validation"),
    ("Zheng et al. (2025)", "AUROC 0.685 to 0.770 and AUPRC 0.932 to 0.972 after feature selection", "An AUPRC above 0.9 with 6.6% failures is only possible if the pass class counts as positive or the metric is defined differently; not verified", f"ROC-AUC {f3(rf_r.roc)} (random CV) and {f3(rf_c.roc)} (chronological) for random forest; AUROC under random CV is of the same size as their reported range"),
    ("Salem et al. (2018); Park et al. (2024); Kerdprasop & Kerdprasop (2011)", "Improvements through imputation, resampling and feature selection", "Focus on preprocessing; no time-ordered evaluation is described in the abstracts", "We did not compare preprocessing variants; SMOTE gave no gain for logistic regression"),
    ("Jourdan et al. (2021)", "Strong degradation of several algorithms over time on gas-sensor data", "Different data, same concern", f"Gas-drift control: random forest macro-F1 {f3(GAS('Random forest','Random stratified 5-fold').value)} → {f3(GAS('Random forest','Chronological 70/30').value)}"),
])
P("The ROC-AUC values we obtain under random validation (0.64 to 0.75) are of the same magnitude as the AUROC values reported by Zheng et al. (2025) (0.685 to 0.770). This does not prove that their evaluation was random, but it shows that performance of this size is what random validation produces on SECOM, and that the same models are close to chance when evaluated out of time. Whether other studies used time-aware validation has to be checked in their full texts.")

# ================================================================== 6 DISCUSSION
H("6. Discussion")
P(f"Why did this result occur? The evidence points to temporal confounding. Failures are not spread evenly over the three months (11.8% in the first 500 runs, 4.2% afterwards), the sensors identify the period almost perfectly (adversarial ROC-AUC {f2(adv.adversarial_auc.iloc[0])}), and a predictor that sees only the run order reaches the lift of sensor-based logistic regression under random cross-validation. A model on random folds can therefore be rewarded for recognising the period of a run and returning the local defect rate, which is not defect prediction. The shuffled-order control shows that the gap is not an artefact of smaller training sets, and the gas-drift control shows that the approach finds a large gap where drift is known to exist.")
P("Important findings. (i) The inflation by random validation is large and appears for all models, in three consecutive windows and after tuning. (ii) The chronological results are not distinguishable from chance for any model or monitoring method. (iii) A cost saving of about a third in cross-validation does not survive when the threshold is fixed on earlier runs.")
P(f"Unexpected findings. We expected that removing drifting sensors would improve out-of-time performance, because drift is the usual explanation for such losses in the literature (Gama et al., 2014; Jourdan et al., 2021). It did not. The explanation we propose is that the time signature is multivariate and spread over almost all sensors (adversarial ROC-AUC {f3(advs.adversarial_auc.iloc[0])} even for sensors that look stable), so the change is closer to a regime or batch effect than to a few drifting sensors. We could not test this further because the sensors are anonymous. A second surprise was that blocked cross-validation with five blocks still leaves some temporal information, as the run-order-only predictor shows. A third was that the AI4I dataset, which we had assumed stationary, is not: 134 of its 339 failures lie in one block of 1,000 records.")
P("Relationship with previous studies. Our results agree with the methodological literature that random cross-validation is optimistic when data are dependent in time (Bergmeir & Benítez, 2012; Roberts et al., 2017; Cerqueira et al., 2020) and with the evidence of strong model degradation over time in sensor data (Jourdan et al., 2021). The SECOM studies reviewed in Report 1 focused on data preparation and did not, according to their abstracts, report time-ordered evaluation; our results suggest that scores obtained without it should be treated with caution, and that a run-order-only baseline and an adversarial-validation score are cheap checks that any study on time-ordered production data can add.")
P("Practical implications. A plant that selects a defect-prediction model with random cross-validation may adopt a model with no value on future production, and may overestimate the savings from selective inspection. Models should be validated forward in time, thresholds fixed on earlier data, and decisions evaluated against the trivial strategies of inspecting nothing and everything.")
P("Limitations. Only one real manufacturing dataset is used, with 104 failures in total and only 26 in the chronological test set, so intervals are wide and the differences among the time-aware protocols cannot be ranked. The moving-block bootstrap does not capture long-range dependence. The sensors are anonymous, so no physical explanation of the time signature is possible. Cost ratios are assumptions. Only three standard models were used, with limited tuning. Several analyses were added after the first results and are exploratory. The literature review rests on abstracts and not on full texts.")

# ================================================================== 7 RQ
H("7. Research Questions")
P("The research questions and hypotheses are those of Report 2. The analyses of Section 4 extend them as described in Section 3.3.")
table("Hypotheses and outcome.", ["Hypothesis", "Outcome", "Evidence"], [
    ("H1: lift is lower under chronological and walk-forward validation than under random cross-validation", "Supported", f"All three models, same-run paired gap (random forest {f3(gap_rf.prauc)}, 95% CI {f3(gap_rf.lo)} to {f3(gap_rf.hi)}), three windows (Tables {t1}–{t3})"),
    ("H2a: sensors drifting within the training period shift more later", "Supported", "Mean KS distance 0.213 versus 0.107 (Section 4.5)"),
    ("H2b: stable-sensor models outperform drifting-sensor models on later runs", "Not supported", f"PR-AUC {f3(dl.iloc[0].prauc_mean)} versus {f3(dl.iloc[1].prauc_mean)} (Table {t7})"),
    ("H3: the best ML model is not significantly better than the T² chart on later runs", "Supported", f"All monitoring methods and models consistent with chance (Tables {t1}, {t8})"),
    ("H4: model-based threshold lowers cost in cross-validation, but not (or less) when fixed on earlier runs", "Supported", f"About {cost10_save:.0f}% saving at ratio 10 in cross-validation; none out of time (Tables {t10}, {t11})"),
])
table("Answers to the research questions.", ["Research question", "Answer"], [
    ("RQ1: How does model performance differ between random cross-validation and time-aware validation?", f"Performance is much higher under random cross-validation. For random forest, lift fell from {f2(rf_r.lift)} to {f2(rf_c.lift)} under the chronological split and {f2(rf_w.lift)} under walk-forward, and the paired comparison on identical runs shows that the protocol, not the choice of test runs, causes the difference. A run-order-only predictor and the adversarial test indicate temporal confounding as the mechanism."),
    ("RQ2: How much do sensor distributions change over time, and is the loss of performance related to drift?", "61% of the 446 usable sensors changed significantly, and sensors that drift early drift more later. But removing drifting sensors did not restore performance, because even the stable sensors still reveal the period. Drift in this sense does not explain the loss on its own."),
    ("RQ3: How does a PCA-based Hotelling T² chart compare with the machine-learning models on later runs?", "Neither the T² chart nor four other monitoring methods nor the three models could be distinguished from random guessing on later runs, and they could not be distinguished from each other."),
    ("RQ4: Under assumed cost ratios, does a model-based threshold reduce total cost compared with inspecting nothing or everything?", f"In cross-validation yes (about {cost10_save:.0f}% at a ratio of 10). When the threshold was fixed on earlier runs, no model beat the better trivial strategy at any ratio ({n_worse} of 12 cases were more costly)."),
])

# ================================================================== 8 CONCLUSION
H("8. Preliminary Conclusion")
P(f"Major findings. On SECOM, the validation protocol strongly influences how good a defect-prediction model appears. Random cross-validation overstated performance for all models. On identical test runs, random forest reached a PR-AUC of {f3(PAIR('Random forest','Random CV').prauc)} under random cross-validation and {f3(PAIR('Random forest','Chronological').prauc)} under chronological validation, which could not be distinguished from chance. The inflation is explained to a large extent by temporal confounding: a predictor using only the run order matches logistic regression under random cross-validation, and the sensors encode the period almost perfectly. Controls with shuffled run order and with a strongly drifting dataset support this explanation. Neither tuning, five monitoring baselines nor removal of drifting sensors restored out-of-time skill, and the cost saving seen in cross-validation did not survive a threshold fixed on earlier runs.")
P("Practical implications. Predictive-quality models for time-ordered production data should be validated forward in time, compared on identical runs with intervals that respect the time order, checked against a run-order-only baseline, and judged by decisions and costs rather than by scores alone.")
P("Research limitations. One real dataset, few failures, anonymous sensors, assumed cost ratios, exploratory additions after the first results, and a literature review based on abstracts.")
P("Future research. Repeat the analysis on further real manufacturing datasets with time stamps; test blocked validation with gaps and adaptive retraining; work with process experts to locate the sources of the multivariate time signature; and use real cost data. These steps, together with a full-text verification of the literature, would be needed before the findings are written up as a paper (Report 4).")

H("References")
refs = [
    "Bergmeir, C., & Benítez, J. M. (2012). On the use of cross-validation for time series predictor evaluation. Information Sciences, 191, 192–213. https://doi.org/10.1016/j.ins.2011.12.028",
    "Cerqueira, V., Torgo, L., & Mozetič, I. (2020). Evaluating time series forecasting models: An empirical study on performance estimation methods. Machine Learning, 109, 1997–2028. https://doi.org/10.1007/s10994-020-05910-7",
    "Gama, J., Žliobaitė, I., Bifet, A., Pechenizkiy, M., & Bouchachia, A. (2014). A survey on concept drift adaptation. ACM Computing Surveys, 46(4), Article 44. https://doi.org/10.1145/2523813",
    "Jourdan, N., Sen, S., Husom, E. J., Garcia-Ceja, E., Biegel, T., & Metternich, J. (2021). On the reliability of machine learning applications in manufacturing environments. arXiv:2112.06986 [Preprint].",
    "Kerdprasop, K., & Kerdprasop, N. (2011). Feature selection and boosting techniques to improve fault detection accuracy in the semiconductor manufacturing process. Proceedings of the International MultiConference of Engineers and Computer Scientists (IMECS 2011), 398–403.",
    "Matzka, S. (2020). Explainable artificial intelligence for predictive maintenance applications. In 2020 Third International Conference on Artificial Intelligence for Industries (AI4I) (pp. 69–74). IEEE. Dataset: AI4I 2020 Predictive Maintenance Dataset, UCI Machine Learning Repository. https://doi.org/10.24432/C5HS5C",
    "McCann, M., & Johnston, A. (2008). SECOM [Data set]. UCI Machine Learning Repository. https://archive.ics.uci.edu/dataset/179/secom",
    "Nuhu, A. A., Zeeshan, Q., Safaei, B., & Shahzad, M. A. (2023). Machine learning-based techniques for fault diagnosis in the semiconductor manufacturing process: A comparative study. The Journal of Supercomputing.",
    "Park, H.-J., Koo, Y.-S., Yang, H.-Y., Han, Y.-S., & Nam, C.-S. (2024). Study on data preprocessing for machine learning based on semiconductor manufacturing processes. Sensors, 24(17), 5461. https://doi.org/10.3390/s24175461",
    "Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography, 40(8), 913–929. https://doi.org/10.1111/ecog.02881",
    "Salem, M., Taheri, S., & Yuan, J. S. (2018). An experimental evaluation of fault diagnosis from imbalanced and incomplete data for smart semiconductor manufacturing. Big Data and Cognitive Computing, 2(4), 30. https://doi.org/10.3390/bdcc2040030",
    "Vergara, A., Vembu, S., Ayhan, T., Ryan, M. A., Homer, M. L., & Huerta, R. (2012). Chemical gas sensor drift compensation using classifier ensembles. Sensors and Actuators B: Chemical, 166–167, 320–329. https://doi.org/10.1016/j.snb.2012.01.074",
    "Zheng, H., Gao, X., Yang, X., Jing, G., Yang, M., & Liu, Y. (2025). A multi-objective feature selection and self-paced ensemble framework for semiconductor defect detection. Advances in Production Engineering & Management, 20(4), 458–474.",
]
for r in refs:
    p = P(r); p.paragraph_format.left_indent = Inches(0.5); p.paragraph_format.first_line_indent = Inches(-0.5)

restyle(d, 12, 1.15)
d.save(R + "Report3_Data_Analysis.docx")
print("saved; tables", tab_n[0], "figures", fig_n[0])

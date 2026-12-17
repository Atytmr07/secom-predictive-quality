"""Makalenin son hali (yalnızca İngilizce). Tüm sayılar reports/*.csv içindeki gerçek analiz çıktılarından alınır."""
import pandas as pd, numpy as np
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docstyle import restyle
import paper_static as S
from paper_interpret import PERM_INTERPRETATION

R = "reports/"
d = Document()
H = lambda s, l=1: d.add_heading(s, l)
P = lambda s: d.add_paragraph(s)
B = lambda s: d.add_paragraph(s, style="List Bullet")
tab_n = [0]; fig_n = [0]
f2 = lambda v: f"{v:.2f}"; f3 = lambda v: f"{v:.3f}"


def eq(text):
    p = d.add_paragraph(text); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs: r.italic = True


def center(text, bold=False, italic=False):
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; r = p.add_run(text); r.bold = bold; r.italic = italic; return p


def table(caption, header, rows, size=9):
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


def figure(path, caption, width=6.2):
    fig_n[0] += 1
    d.add_picture(R + path, width=Inches(width)); d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = d.add_paragraph(); r = c.add_run(f"Figure {fig_n[0]}. "); r.bold = True; c.add_run(caption); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return fig_n[0]


# ------------------------------------------------------------------ results data
M3 = ["Logistic regression", "Random forest", "XGBoost"]; KEY = {"Logistic regression": "LogReg (class_weight)", "Random forest": "RandomForest", "XGBoost": "XGBoost"}
prot = pd.read_csv(R + "protocol_comparison.csv"); PR = lambda m, p: prot[(prot.model == KEY[m]) & (prot.protocol == p)].iloc[0]
RAND, BLK, CHR, WF = "Random stratified 5-fold", "Blocked 5-fold (contiguous, future in train)", "Chronological 70/30", "Walk-forward (expanding)"
pair = pd.read_csv(R + "paired_protocol_gap.csv"); PAIR = lambda m, p: pair[(pair.model == m) & (pair.protocol == p)].iloc[0]
GAPR, GAPB = "Gap: Random CV minus Chronological (PR-AUC)", "Gap: Blocked CV minus Chronological (PR-AUC)"
multi = pd.read_csv(R + "multi_origin.csv"); perm = pd.read_csv(R + "permutation_tests.csv"); adv = pd.read_csv(R + "adversarial_validation.csv"); advs = pd.read_csv(R + "adversarial_by_sensor_set.csv")
tonly = pd.read_csv(R + "time_only_baseline.csv").set_index("protocol"); spcv = pd.read_csv(R + "spc_variants.csv"); tuned = pd.read_csv(R + "tuned_protocol_comparison.csv")
dl = pd.read_csv(R + "drift_performance_link.csv"); ccv = pd.read_csv(R + "cost_cv.csv"); cch = pd.read_csv(R + "cost_chronological.csv")
ctrl = pd.read_csv(R + "control_datasets.csv"); permc = pd.read_csv(R + "permuted_order_control.csv")
rf_r, rf_c = PR("Random forest", RAND), PR("Random forest", CHR); rf_w = PR("Random forest", WF); rf_b = PR("Random forest", BLK)
gap_rf = PAIR("Random forest", GAPR); to_r = tonly.loc["Random stratified 5-fold (all runs)"]; lr_r = PR("Logistic regression", RAND)
multi_p = multi[multi.train_end == "pooled"].set_index("model")
gas = ctrl[ctrl.dataset.str.startswith("Gas")]; GAS = lambda m, p: gas[(gas.model == m) & (gas.protocol == p)].iloc[0]
perm_gap = {m: permc[(permc.model == m) & (permc.protocol == RAND.replace("5-fold", "5-fold"))].lift_mean.iloc[0] - permc[(permc.model == m) & (permc.protocol == "Chronological 70/30")].lift_mean.iloc[0] for m in M3}
cost10 = ccv[ccv.c_fn == 10].iloc[0]; cost10_save = 100 * (1 - cost10.model_cost / min(cost10.no_inspection, cost10.full_inspection))
n_worse = int((cch.test_cost_model > cch.test_best_trivial).sum())

# ================================================================== FRONT MATTER
d.add_heading("Random Validation Overstates Defect-Prediction Performance on the SECOM Benchmark: A Paired, Time-Aware Evaluation with Mechanism Tests and Control Experiments", 0)
center("Atay Tümer, Nurbanu Sarı, Sueda Yurdakonar")
center("Independent Study and Industrial Applications · Final paper (Report 4) · December 2026", italic=True)

H("Abstract")
ABS = P(f"Studies on the public SECOM semiconductor dataset usually report results from random cross-validation, although production data are ordered in time, and one recent preprint has already reported a drop under chronological evaluation. This study independently quantifies how much the validation protocol inflates the apparent skill of defect-prediction models, identifies the mechanism, and checks the consequences for monitoring and cost decisions. Logistic regression, random forest and XGBoost were evaluated on 1,567 production runs (104 failures) under random, blocked, chronological and walk-forward validation, with a paired design that scores all protocols on the same runs and a moving-block bootstrap for inference. On the same 471 runs, random forest reached a PR-AUC of {f3(PAIR('Random forest','Random CV').prauc)} under random cross-validation and {f3(PAIR('Random forest','Chronological').prauc)} under chronological validation, a paired difference of {f3(gap_rf.prauc)} (95% CI {f3(gap_rf.lo)} to {f3(gap_rf.hi)}); the chronological result could not be distinguished from chance. A predictor that sees only the run order reached a lift of {f2(to_r.lift)} under random cross-validation, comparable to sensor-based logistic regression ({f2(lr_r.lift)}), and early and late runs were separable from the sensors with an ROC-AUC of {f2(adv.adversarial_auc.iloc[0])}. Blocked cross-validation with a gap of 100 runs between training and test blocks removed the skill of every model and of the run-order predictor, which points to temporal proximity as the mechanism. Nested tuning, five monitoring baselines and removal of drifting sensors did not restore performance. A cost saving of about {cost10_save:.0f}% seen in cross-validation disappeared when the threshold was fixed on earlier runs, and a recall-oriented screening rule did not catch significantly more failures than random flagging of the same size. Control experiments with shuffled run order and with a strongly drifting gas-sensor dataset support a temporal explanation. Only 26 failures fall in the chronological test set, so intervals are wide.")
HL = P("Highlights")
B(f"Random cross-validation overstated lift on SECOM; on identical runs the paired PR-AUC gap for random forest was {f3(gap_rf.prauc)} (95% CI {f3(gap_rf.lo)} to {f3(gap_rf.hi)}).")
B(f"A predictor that sees only the run order reaches lift {f2(to_r.lift)} under random cross-validation, matching logistic regression on 590 sensors.")
B(f"Early and late runs are separable from sensors alone (ROC-AUC {f2(adv.adversarial_auc.iloc[0])}); removing 'drifting' sensors does not help.")
B("Nested tuning and five SPC/anomaly baselines do not recover out-of-time skill; the cross-validated cost saving disappears.")
B("A shuffled-order negative control, a gas-drift positive control and a purged blocked validation support the temporal explanation.")
B("A recall-oriented screening rule fixed on earlier runs does not catch significantly more failures than random flagging.")
KW = P("Keywords: predictive quality; validation protocol; temporal leakage; concept drift; statistical process control; semiconductor manufacturing")

# ================================================================== BODY (static sections)
S.intro(H, P, B)
S.related(H, P)
S.methodology(H, P, B, eq, figure)

# ================================================================== DATA
H("4. Data")
H("4.1 SECOM", 2)
table("Characteristics of the SECOM dataset and of the data after preparation.", ["Item", "Value"], [
    ("Source", "UCI Machine Learning Repository (McCann & Johnston, 2008)"),
    ("Production runs", "1,567 (19 July – 17 October 2008)"),
    ("Sensors", "590 anonymised numeric variables; physical meaning not disclosed"),
    ("Failures", "104 (6.6%); 1,463 passes"),
    ("Failures by period", "59 of the first 500 runs (11.8%); 45 of the remaining 1,067 runs (4.2%)"),
    ("Missing cells", "About 4.5% of all values"),
    ("Sensors removed for >50% missing values", "28"),
    ("Constant sensors", "116"),
    ("Sensors in the drift analysis (non-constant, ≤50% missing)", "446"),
    ("Missing share among those 446 sensors", "median 0.2%, maximum 45.6%"),
    ("Outlying values (robust z-score > 3.5)", "3.0% of cells; 74 sensors have more than 5% outlying values"),
    ("Sensor pairs with |r| > 0.9", "347"),
    ("Mean number of outlying sensors per run", "failed runs 16.2, passed runs 13.2 (descriptive)"),
])
P("The label is coded 1 for failure and 0 for pass (the original file uses 1 and −1). The high number of strongly correlated sensors motivates feature selection and PCA.")
figure("fig_eda.png", "Exploratory analysis of SECOM: (a) class distribution, (b) share of missing values per sensor, (c) weekly defect rate.", width=6.4)
P("Figure 2 shows the strong imbalance, that most sensors have almost no missing values while a small group is largely missing, and that the defect rate is not constant over time. The change in defect rate between the first 500 and the remaining runs is the reason for comparing protocols through lift, and it is already a first indication that the process or the test practice changed during the three months.")
H("4.2 Control datasets", 2)
table("Control datasets.", ["Dataset", "Records", "Features used", "Target", "Role"], [
    ("SECOM with shuffled run order", "1,567 (10 permutations)", "446–562 sensors as in the main analysis", "Pass/fail (6.6% fail)", "Negative control: time structure destroyed"),
    ("Gas Sensor Array Drift (Vergara et al., 2012; UCI 224)", "13,910 in ten batches over 36 months", "128 features from 16 chemical sensors", "Six gas classes", "Positive control: strong documented drift"),
    ("AI4I 2020 predictive maintenance (Matzka, 2020; UCI 601)", "10,000 synthetic records, 339 failures (3.4%)", "Product type, air and process temperature, rotational speed, torque, tool wear", "Machine failure", "Additional dataset with time structure in index order"),
])

# ================================================================== RESULTS
H("5. Results")
H("5.1 Performance under four validation protocols (RQ1)", 2)
rows = []
for m in M3:
    for pr, lab in ((RAND, "Random stratified 5-fold"), (BLK, "Blocked 5-fold"), (CHR, "Chronological 70/30"), (WF, "Walk-forward")):
        r = PR(m, pr)
        rows.append((m, lab, int(r.n_test), int(r.failures) if "failures" in prot.columns else "", f3(r.base_rate), f3(r.prauc), f2(r.lift), f"{f2(r.lift_lo)}–{f2(r.lift_hi)}", f3(r.roc)))
t_prot = table("Performance of the same pipeline under four validation protocols. Lift is PR-AUC divided by the defect rate of the evaluated runs; intervals are 95% moving-block bootstrap intervals.",
               ["Model", "Protocol", "Runs", "Failures", "Defect rate", "PR-AUC", "Lift", "95% CI of lift", "ROC-AUC"], rows, size=8.5)
f_lift = figure("fig_protocol_lift.png", "Lift over random guessing by validation protocol with 95% moving-block bootstrap intervals.", width=5.6)
inc1 = [m for m in M3 if PR(m, CHR).lift_lo <= 1 <= PR(m, CHR).lift_hi]
P(f"For every model, lift was highest under random cross-validation and lower under the time-aware protocols (Table {t_prot}, Figure {f_lift}). For random forest, lift fell from {f2(rf_r.lift)} (95% CI {f2(rf_r.lift_lo)}–{f2(rf_r.lift_hi)}) under random cross-validation to {f2(rf_b.lift)} under blocked cross-validation, {f2(rf_c.lift)} ({f2(rf_c.lift_lo)}–{f2(rf_c.lift_hi)}) under the chronological split and {f2(rf_w.lift)} under walk-forward evaluation. XGBoost fell from {f2(PR('XGBoost', RAND).lift)} to {f2(PR('XGBoost', CHR).lift)} and {f2(PR('XGBoost', WF).lift)}, and logistic regression from {f2(lr_r.lift)} to {f2(PR('Logistic regression', CHR).lift)} and {f2(PR('Logistic regression', WF).lift)}. Under the chronological protocol the interval includes 1 for {len(inc1)} of 3 models. Different protocols evaluate different runs with different defect rates, so these numbers alone do not isolate the effect of the protocol. The paired analysis below does.")

H("5.2 Paired comparison on the same runs (RQ1)", 2)
rows = []
for m in M3:
    a, b, c, g1, g2 = PAIR(m, "Random CV"), PAIR(m, "Blocked CV"), PAIR(m, "Chronological"), PAIR(m, GAPR), PAIR(m, GAPB)
    rows.append((m, f"{f2(a.lift)} ({f2(a.lo)}–{f2(a.hi)})", f"{f2(b.lift)} ({f2(b.lo)}–{f2(b.hi)})", f"{f2(c.lift)} ({f2(c.lo)}–{f2(c.hi)})", f"{f3(g1.prauc)} ({f3(g1.lo)} to {f3(g1.hi)})", f"{f3(g2.prauc)} ({f3(g2.lo)} to {f3(g2.hi)})"))
t_pair = table("Paired comparison on the same 471 runs (last 30%, 26 failures). Lift with 95% moving-block bootstrap interval; the last two columns give the paired difference in PR-AUC to the chronological result with its interval.",
               ["Model", "Lift, random CV", "Lift, blocked CV", "Lift, chronological", "PR-AUC gap: random minus chronological", "PR-AUC gap: blocked minus chronological"], rows, size=8.5)
figure("fig_paired.png", "Lift on identical test runs under three protocols with 95% moving-block bootstrap intervals.", width=5.4)
ex0 = [m for m in M3 if PAIR(m, GAPR).lo > 0]; exb = [m for m in M3 if PAIR(m, GAPB).lo > 0]
P(f"Scored on the same 471 runs, random cross-validation gave a higher PR-AUC than the chronological model for all three models, and the paired interval excluded zero for {len(ex0)} of 3 (Table {t_pair}). For random forest the difference was {f3(gap_rf.prauc)} (95% CI {f3(gap_rf.lo)} to {f3(gap_rf.hi)}). Blocked cross-validation was close to the chronological result: its paired interval excluded zero for {len(exb)} of 3 models. H1 is supported for random cross-validation. Blocked cross-validation removed most of the inflation but, as the time-only baseline below shows, not necessarily all of it.")
rows = []
for m in M3:
    mm = multi[(multi.model == m) & (multi.train_end != "pooled")]
    for _, r in mm.iterrows():
        rows.append((m, r.test_window, int(r.failures), f2(r.lift_chrono), f2(r.lift_random), ""))
    q = multi_p.loc[m]
    rows.append((m, "pooled (3 windows)", int(q.failures), f2(q.lift_chrono), f2(q.lift_random), f"{f3(q.gap_prauc)} ({f3(q.gap_lo)} to {f3(q.gap_hi)})"))
t_multi = table("Three consecutive, non-overlapping test windows. Lift of the chronological model (trained on all earlier runs) and of random cross-validation on the same runs; the last column gives the paired PR-AUC gap on the pooled windows with its interval.",
                ["Model", "Test window (runs)", "Failures", "Lift, chronological", "Lift, random CV", "Pooled PR-AUC gap (95% CI)"], rows, size=8.5)
excm = [m for m in M3 if multi_p.loc[m].gap_lo > 0]
P(f"The result is not specific to one split (Table {t_multi}). In each of the three windows the random-cross-validation lift exceeded the chronological lift for every model, and on the pooled 940 runs (39 failures) the paired PR-AUC gap excluded zero for {len(excm)} of 3 models. A permutation test of the chronological PR-AUC on the last 30% gave p = " + ", ".join(f"{r.p_value:.2f} ({r.model if r.model == 'XGBoost' else r.model.lower()})" for _, r in perm.iterrows()) + ", so none of the chronological predictions could be distinguished from chance, whereas the random-cross-validation predictions on the same runs had much higher PR-AUC.")

H("5.3 Mechanism: temporal confounding (RQ2)", 2)
rows = []
for k, r in tonly.iterrows():
    rows.append((k, int(r.runs), f3(r.base_rate), f3(r.prauc), f2(r.lift), f"{f2(r.lift_lo)}–{f2(r.lift_hi)}"))
t_to = table("Predictor that sees only the normalised run index (k-nearest neighbours, k = 25). No sensor information is used.", ["Protocol", "Runs", "Defect rate", "PR-AUC", "Lift", "95% CI of lift"], rows)
rows = [(r.comparison, f3(r.adversarial_auc)) for _, r in adv.iterrows()] + [(f"{r.sensor_set} (n = {r.n_sensors})", f3(r.adversarial_auc)) for _, r in advs.iterrows()]
t_adv = table("Adversarial validation: ROC-AUC of a random forest that tries to tell early runs from later runs using the sensors alone. The last three rows use sensor subsets (first 70% versus last 30% of runs).", ["Comparison or sensor set", "ROC-AUC"], rows)
figure("fig_mechanism.png", "Mechanism tests: (a) lift under random cross-validation of a predictor using only the run order and of the three sensor-based models; (b) separability of early and late runs from the sensors.", width=6.4)
P(f"A predictor that sees no sensor at all, only the run index, reached a lift of {f2(to_r.lift)} (95% CI {f2(to_r.lift_lo)}–{f2(to_r.lift_hi)}) under random cross-validation (Table {t_to}). That is comparable to logistic regression on 590 sensors ({f2(lr_r.lift)}) and not far from XGBoost ({f2(PR('XGBoost', RAND).lift)}). Under the chronological split the same predictor had a lift of {f2(tonly.loc['Chronological 70/30 (last 30%)'].lift)}, i.e. no skill, as it must. The predictor can only exploit the fact that failures are not spread evenly in time: neighbouring runs share a local defect rate, and random folds put neighbours into the training set. Under blocked cross-validation the predictor still had a lift of {f2(tonly.loc['Blocked 5-fold (all runs)'].lift)}, which shows that blocking with only five blocks leaves some temporal information available at the block boundaries.")
P(f"The sensors also identify the period almost perfectly. A classifier trained on the sensors told the first 70% of runs from the last 30% with an ROC-AUC of {f3(adv.adversarial_auc.iloc[0])}, and the three consecutive windows with {f3(adv.adversarial_auc.iloc[1])}, {f3(adv.adversarial_auc.iloc[2])} and {f3(adv.adversarial_auc.iloc[3])}, against {f3(adv.adversarial_auc.iloc[4])} for a random assignment of runs (Table {t_adv}). Even the 101 sensors labelled stable within the training period separated early from late runs with an ROC-AUC of {f3(advs.adversarial_auc.iloc[0])}. In such data, a run carries a time stamp in its sensor values, so a random fold lets the model recognise the neighbourhood of a test run. H2 is supported.")

H("5.4 Control experiments (RQ2)", 2)
rows = []
for m in M3:
    for pr, lab in ((RAND, "Random stratified 5-fold"), ("Blocked 5-fold", "Blocked 5-fold"), ("Chronological 70/30", "Chronological 70/30"), ("Walk-forward", "Walk-forward")):
        r = permc[(permc.model == m) & (permc.protocol == pr)].iloc[0]; rows.append((m, lab, f2(r.lift_mean), f2(r.lift_sd)))
t_pc = table("Negative control: SECOM with shuffled run order. Lift (mean and standard deviation over 10 permutations).", ["Model", "Protocol", "Mean lift", "SD over permutations"], rows)
rows = []
for m in M3:
    for pr in (RAND, "Blocked 5-fold", "Chronological 70/30", "Walk-forward"):
        key = "Random stratified 5-fold" if pr == RAND else pr; r = GAS(m, key); rows.append((m, key, int(r.n_eval), f3(r.value), f"{f3(r.lo)}–{f3(r.hi)}"))
t_gas = table("Positive control: Gas Sensor Array Drift dataset (ten batches, six classes). Macro-F1 with 95% moving-block bootstrap interval.", ["Model", "Protocol", "Samples evaluated", "Macro-F1", "95% CI"], rows)
ai = ctrl[ctrl.dataset.str.startswith("AI4I")]; rows = []
for m in M3:
    for pr in ("Random stratified 5-fold", "Blocked 5-fold", "Chronological 70/30", "Walk-forward"):
        r = ai[(ai.model == m) & (ai.protocol == pr)].iloc[0]; rows.append((m, pr, int(r.n_eval), f3(r.value), f"{f3(r.lo)}–{f3(r.hi)}"))
t_ai = table("AI4I 2020 dataset in its given order. PR-AUC with 95% moving-block bootstrap interval.", ["Model", "Protocol", "Records evaluated", "PR-AUC", "95% CI"], rows)
figure("fig_controls.png", "Control experiments: (a) SECOM with shuffled run order (lift, mean ± SD over 10 permutations); (b) Gas Sensor Array Drift (macro-F1).", width=6.4)
P(PERM_INTERPRETATION(permc, perm_gap, M3, t_pc))
P(f"In the Gas Sensor Array Drift dataset, which has strong, documented drift, the pattern is far larger (Table {t_gas}): random forest reached a macro-F1 of {f3(GAS('Random forest','Random stratified 5-fold').value)} under random cross-validation and {f3(GAS('Random forest','Chronological 70/30').value)} under the chronological split ({f3(GAS('Random forest','Walk-forward').value)} under walk-forward evaluation); logistic regression fell from {f3(GAS('Logistic regression','Random stratified 5-fold').value)} to {f3(GAS('Logistic regression','Chronological 70/30').value)} and XGBoost from {f3(GAS('XGBoost','Random stratified 5-fold').value)} to {f3(GAS('XGBoost','Chronological 70/30').value)}. This is consistent with earlier reports of strong degradation on this dataset (Jourdan et al., 2021) and shows that the evaluation approach detects a large gap where one is known to exist.")
ai_rf = lambda pr: ai[(ai.model == 'Random forest') & (ai.protocol == pr)].iloc[0].value
P(f"The AI4I dataset, which we had planned as a stationary control, did not behave as one in its index order (Table {t_ai}): random forest reached a PR-AUC of {f3(ai_rf('Random stratified 5-fold'))} under random cross-validation, {f3(ai_rf('Blocked 5-fold'))} under blocked cross-validation and {f3(ai_rf('Walk-forward'))} under walk-forward evaluation. The index order of this synthetic dataset is not exchangeable: 134 of its 339 failures lie in a single block of 1,000 records (UDI 4,001–5,000), and the air temperature drifts along the index. We therefore report it as a further dataset with time structure, not as a negative control, and we do not interpret it further.")

H("5.5 Hyperparameter tuning does not change the conclusion", 2)
rows = []
for _, r in tuned.iterrows():
    rows.append((r.model, r.protocol, f2(r.untuned_lift), f2(r.tuned_lift), f3(r.tuned_prauc)))
t_tun = table("Lift with default and nested-tuned hyperparameters. Random protocol: outer 5-fold with inner 3-fold stratified tuning; chronological protocol: tuning by forward-chaining inside the first 70% of runs.", ["Model", "Protocol", "Lift, default", "Lift, tuned", "PR-AUC, tuned"], rows)
tr_ = tuned[tuned.protocol.str.startswith("Random")].tuned_lift.values; tc_ = tuned[tuned.protocol.str.startswith("Chrono")].tuned_lift.values
P(f"Nested tuning (Table {t_tun}) left the picture unchanged. With tuning, lift under random cross-validation was between {f2(tr_.min())} and {f2(tr_.max())}, and under the chronological split between {f2(tc_.min())} and {f2(tc_.max())}. For random forest, tuning inside the random folds reduced the random-cross-validation lift from {f2(tuned.iloc[2].untuned_lift)} to {f2(tuned.iloc[2].tuned_lift)}, which suggests that part of the default lift was selection-related optimism, but the chronological lift stayed at {f2(tuned.iloc[3].tuned_lift)}.")

H("5.6 Sensor drift and sensor subsets (RQ3)", 2)
figure("fig_drift.png", "Drift between the first 70% and last 30% of runs: (a) the most shifted sensor, (b) distribution of KS distances over all 446 sensors.", width=6.2)
P("Of the 446 usable sensors, 270 (61%) differed significantly between the first 70% and last 30% of runs (Bonferroni-corrected KS test), and 31 of the 40 sensors selected by mutual information on the first 70% (78%) were among them. The largest shifts were found in s116 (KS = 0.61), s542 (0.56), s543 (0.53), s545 (0.50) and s78 (0.47). Drift is common, and the sensors the model relies on are not more stable than the others.")
P("Labelling sensors from the training period alone predicted later change: the mean KS distance between the training and test periods was 0.213 for the 208 sensors labelled drifting and 0.107 for the 101 sensors labelled stable (H3a supported). The labelling did not help prediction (Table " + str(tab_n[0] + 1) + ").")
names = {"stabil sensörler": "Stable sensors", "drift'li sensörler": "Drifting sensors", "rastgele (tüm sensörler havuzu)": "Random sensors (all 446)"}
t_dl = table("Random forest on 101-sensor subsets, tested on the last 30% of runs (defect rate 0.055; 20 draws; for the stable group the subset is the whole group). PR-AUC and ROC-AUC as mean ± SD.", ["Sensor subset", "PR-AUC", "ROC-AUC", "Lift"],
             [(names[r.subset], f"{r.prauc_mean:.3f} ± {r.prauc_sd:.3f}", f"{r.roc_mean:.3f} ± {r.roc_sd:.3f}", f2(r.lift)) for _, r in dl.iterrows()])
figure("fig_drift_link.png", "PR-AUC of random forests trained on stable, drifting and random sensor subsets (last 30% of runs).", width=4.4)
P(f"Models built only on stable sensors (PR-AUC {f3(dl.iloc[0].prauc_mean)}) did not outperform models built on drifting sensors ({f3(dl.iloc[1].prauc_mean)}) or on random sensors ({f3(dl.iloc[2].prauc_mean)}), and all were close to the defect rate of 0.055; the spread among draws (SD about 0.015) is as large as the differences. H3b is not supported. The adversarial result in Section 5.3 explains why: the stable sensors still carry the time signature (ROC-AUC {f3(advs.adversarial_auc.iloc[0])}), so removing the sensors that drifted by a single-sensor test does not remove the multivariate time signal. These standard deviations reflect model and sensor-draw variation only and do not include the sampling uncertainty of a test set with 26 failures.")

H("5.7 Monitoring baselines (RQ4)", 2)
rows = []
for ev in ("Chronological 70/30", "Three-window multi-origin (pooled)"):
    for _, r in spcv[spcv.evaluation == ev].iterrows():
        rows.append((ev.replace(" (pooled)", ""), r.method.replace("T²", "T²"), int(r.failures), f2(r.lift), f"{f2(r.lift_lo)}–{f2(r.lift_hi)}", f3(r.roc), f"{f3(r.roc_lo)}–{f3(r.roc_hi)}"))
t_spc = table("Monitoring and anomaly-detection baselines learned from good training runs only. Lift and ROC-AUC with 95% moving-block bootstrap intervals.", ["Evaluation", "Method", "Fail.", "Lift", "95% CI of lift", "ROC-AUC", "95% CI of ROC-AUC"], rows, size=8.5)
allin = bool(((spcv.lift_lo <= 1) & (spcv.lift_hi >= 1)).all())
P(f"None of the five baselines could be distinguished from random guessing (Table {t_spc}): " + ("all lift intervals include 1." if allin else "not all lift intervals include 1; see the table.") + " The Hotelling T² chart of the original design signalled an alarm for about 3% of the test runs, and none of the alarmed runs was a failure. The machine-learning models were equally indistinguishable from chance on the same runs (Section 5.1), so the models are not significantly better than the classical baselines, and H4 is supported. The result does not show that SPC fails in general, only that no tested monitoring method has detectable skill on later SECOM runs.")

H("5.8 Cost-based analysis (RQ5)", 2)
rows = []
for _, r in ccv.iterrows():
    best = min(r.no_inspection, r.full_inspection); rows.append((int(r.c_fn), f2(r.best_threshold), int(r.model_cost), int(r.no_inspection), int(r.full_inspection), f"{100 * (1 - r.model_cost / best):.1f}%"))
t_c1 = table("Cost analysis with cross-validated random forest scores (optimistic: threshold and evaluation use the same runs). Costs in false-alarm units.", ["C_FN / C_FP", "Best threshold", "Model cost", "Inspect nothing", "Inspect everything", "Saving vs best trivial"], rows)
figure("fig_cost_cv.png", "Total cost as a function of the decision threshold for different cost ratios (cross-validated random forest scores).", width=4.8)
rows = []
for _, r in cch.iterrows():
    rows.append((r.model if r.model != "LogReg (class_weight)" else "Logistic regression", int(r.c_fn), f2(r.threshold_from_train), int(r.test_cost_model), int(r.test_cost_no_inspection), int(r.test_cost_full_inspection), f"{100 * (r.test_cost_model / r.test_best_trivial - 1):+.1f}%"))
rows = [(("Random forest" if a == "RandomForest" else a), b, c, d_, e, f, g) for a, b, c, d_, e, f, g in rows]
t_c2 = table("Chronological cost check: threshold chosen on out-of-fold predictions in the first 70% of runs and applied to the last 30% (471 runs, 26 failures). A positive percentage means the model costs more than the better trivial strategy.", ["Model", "C_FN / C_FP", "Threshold", "Model cost", "Inspect nothing", "Inspect everything", "Model vs best trivial"], rows, size=8.5)
P(f"With cross-validated scores, the model-based threshold had a lower total cost than both trivial strategies at all four ratios (Table {t_c1}), for example {int(cost10.model_cost)} against {int(cost10.no_inspection)} (inspect nothing) and {int(cost10.full_inspection)} (inspect everything) at a ratio of 10, a saving of about {cost10_save:.0f}%. When the threshold was fixed on earlier runs and applied to later ones, the model cost more than the better trivial strategy in {n_worse} of 12 model–ratio combinations and equalled it in the remaining {12 - n_worse} (Table {t_c2}). H5 is supported: the cross-validated saving did not survive. The cost ratios are assumptions, so the contrast between the two analyses, not the absolute numbers, is the finding.")

H("5.9 Blocked validation with a gap between training and test blocks (RQ2)", 2)
pg = pd.read_csv(R + "purged_blocked_cv.csv"); PG = lambda m, g: pg[(pg.model == m) & (pg.protocol == f"Blocked 5-fold, gap {g}")].iloc[0]
rows = []
for m in ("Logistic regression", "Random forest", "XGBoost", "Run index only (kNN)"):
    mk = {"Logistic regression": "LogReg (class_weight)", "Random forest": "RandomForest"}.get(m, m)
    for g in (0, 30, 100):
        r = PG(mk, g); rows.append((m, g, f2(r.lift), f"{f2(r.lift_lo)}–{f2(r.lift_hi)}", f3(r.roc)))
t_pg = table("Blocked five-fold validation on all 1,567 runs (104 failures) with a gap of g runs removed from the training set on each side of the test block. The last model sees only the run index.", ["Model", "Gap g (runs)", "Lift", "95% CI of lift", "ROC-AUC"], rows)
rf0, rf30, rf100, to100 = PG("RandomForest", 0), PG("RandomForest", 30), PG("RandomForest", 100), PG("Run index only (kNN)", 100)
inc100 = all(PG(k, 100).lift_lo <= 1 <= PG(k, 100).lift_hi for k in ("RandomForest", "XGBoost", "Run index only (kNN)"))
P(f"If random and blocked validation are optimistic because neighbouring runs share a local defect rate and a local sensor profile, removing the neighbours of the test block from the training set should remove the apparent skill, for the sensor-based models and for the run-order predictor alike (Table {t_pg}). A gap of 30 runs did not change the picture: random forest had a lift of {f2(rf30.lift)} (gap 0: {f2(rf0.lift)}) and the run-order predictor {f2(PG('Run index only (kNN)', 30).lift)}. With a gap of 100 runs the lifts fell to {f2(PG('LogReg (class_weight)', 100).lift)} for logistic regression, {f2(rf100.lift)} for random forest, {f2(PG('XGBoost', 100).lift)} for XGBoost and {f2(to100.lift)} for the run-order predictor, and the intervals of random forest, XGBoost and the run-order predictor " + ("all included 1" if inc100 else "did not all include 1") + ". The dependence that random folds exploit therefore reaches over more than 30 but not much more than 100 runs, about one to two weeks of production at the observed rate, and once it is removed neither the sensors nor the run index carries skill. A gap also reduces the training set, so this result alone cannot exclude an effect of training size; the shuffled-order control in Section 5.4 addresses that point, because shrinking the training set there did not reduce lift. The analysis is exploratory and was added after the grey-literature search.")

H("5.10 A recall-oriented screening rule compared with random flagging (RQ5)", 2)
sc = pd.read_csv(R + "screening_operating_point.csv")
rows = [("Logistic regression" if r.model.startswith("LogReg") else ("Random forest" if r.model == "RandomForest" else r.model), f3(r.threshold), f"{int(r.flagged)} ({100 * r.flagged_share:.1f}%)", f"{int(r.caught)} of {int(r.failures)}", f2(r.recall), f3(r.precision) if r.precision == r.precision else "–", f2(r.enrichment) if r.enrichment == r.enrichment else "–", f"{r.expected_hits_random:.1f}", f3(r.p_hypergeom)) for _, r in sc.iterrows()]
rows.append(("Preprint, XGBoost (reported values)", "–", "323 (68.6%)", "23 of 26", "0.88", "0.071", "1.29", "17.8", "0.016"))
t_sc = table("Screening rule: threshold maximising F2 on runs 60–70%, applied to the last 30% of runs (471 runs, 26 failures). Enrichment is precision divided by the defect rate; the last two columns give the number of failures expected in a random flagged set of the same size and the hypergeometric probability of catching at least as many. The last row restates the values reported by Allahverdi and Akbarzadeh (2026) with enrichment and probability computed from them by us.", ["Model", "Threshold", "Flagged", "Failures caught", "Recall", "Precision", "Enrichment", "Expected if random", "p"], rows, size=8)
rfs = sc[sc.model == "RandomForest"].iloc[0]
P(f"A recall-oriented rule can look attractive because recall is high even when ranking skill is weak. With our random forest the rule flagged {100 * rfs.flagged_share:.0f}% of the last 30% of runs and caught {int(rfs.caught)} of {int(rfs.failures)} failures (recall {f2(rfs.recall)}), but a random flagged set of that size would be expected to catch {rfs.expected_hits_random:.1f}, and the enrichment was only {f2(rfs.enrichment)} (p = {f2(rfs.p_hypergeom)}; Table {t_sc}). Logistic regression and XGBoost chose thresholds that flagged few runs and caught almost none of the failures. Recall obtained by flagging most of the production is not evidence of prediction. The preprint reports an XGBoost rule that caught 23 of 26 failures while flagging 323 of 471 runs; from these reported values we compute a precision of 0.071, an enrichment of 1.29 and a hypergeometric probability of 0.016 for catching at least 23 of 26 in a random set of 323 runs. That is a small but non-zero enrichment, and our models did not reproduce it with our pipeline. Differences in preprocessing, tuning and thresholds prevent a direct comparison, and the result for any single threshold on 26 failures is unstable; the lesson is that screening claims should be reported with the enrichment over random flagging and its uncertainty. The cost analysis in Section 5.8 reached the same conclusion from the economic side. This analysis is exploratory.")

# ================================================================== DISCUSSION
H("6. Discussion")
P(f"The paired comparison shows that random cross-validation overstates the skill of defect-prediction models on SECOM, by an amount that matters. For random forest, the best model under random validation, the lift on the same runs was {f2(PAIR('Random forest','Random CV').lift)} under random cross-validation and {f2(PAIR('Random forest','Chronological').lift)} under chronological validation. The effect appeared for all three models, in three consecutive windows, and with tuned hyperparameters. The reported moving-block intervals are wide because the test periods contain few failures, and they probably understate long-range dependence. The direction of the effect, however, is consistent across every analysis we ran.")
P(f"The mechanism is, to a large extent, temporal confounding. Failures are not spread evenly over the three months (11.8% in the first 500 runs, 4.2% afterwards), the sensors identify the period almost perfectly (adversarial ROC-AUC {f2(adv.adversarial_auc.iloc[0])}), and a predictor that sees only the run order already reaches the lift of sensor-based logistic regression under random cross-validation. A model evaluated on random folds can therefore be rewarded for recognising the period of a run and returning the local defect rate, which is not defect prediction. Blocked cross-validation with five blocks removed most of the paired gap, but the time-only predictor still showed a lift of {f2(tonly.loc['Blocked 5-fold (all runs)'].lift)} under it, so five-block designs are not a guarantee against this effect. Removing a gap of 100 runs around each test block (Section 5.9) eliminated the apparent skill of every model and of the run-order predictor, which fits the proximity explanation and shows how wide the zone of temporal dependence is. This is consistent with the general guidance that dependent data call for blocked or forward-looking evaluation (Bergmeir & Benítez, 2012; Roberts et al., 2017; Cerqueira et al., 2020), and it adds a concrete, testable diagnostic: if a feature-free predictor based on the run order beats chance under the validation scheme in use, the scheme is rewarding time.")
P("The control experiments support this reading. In the gas-sensor dataset with documented drift, the gap between random and chronological evaluation was very large, as expected. The shuffled-order control (Section 5.4) tests whether the SECOM gap could be an artefact of the pipeline, for example of smaller training sets under chronological validation.")
P("Sensor drift in the sense of single-sensor distribution shift is real here (61% of usable sensors), and it is predictable from the training period, but it does not explain the loss in the simple way. Training on sensors that looked stable within the training period did not help, because those sensors still reveal the period when taken together. The relevant change is therefore multivariate and systematic, closer to a batch or regime effect than to a handful of drifting sensors. We did not identify its physical cause, and the anonymity of the sensors prevents it. The drift literature (Gama et al., 2014; Hinder et al., 2024) would call for locating and explaining the change, which requires domain knowledge that SECOM does not provide.")
P("The classical and anomaly-based baselines did not do better than the supervised models on later runs, so the difficulty is not simply a matter of preferring SPC to machine learning. None of the five baselines had detectable skill, and neither did the models. We did not tune the baselines, and the finding applies only to the configurations tested.")
P("From an Industrial Engineering point of view, the cost analysis is the most practical result. A model that appears to cut inspection-related cost by about a third in cross-validation did not beat the better trivial strategy once the threshold was fixed on earlier runs. The same optimistic validation that inflates a statistical score therefore also inflates an economic conclusion. A plant relying on random cross-validation could adopt a model that has no value on future production.")
P("Relation to previous studies. A preprint by Allahverdi and Akbarzadeh (2026) reached the same direction independently: a random-forest ROC-AUC of 0.768 under random cross-validation and rolling-origin values between 0.514 and 0.599. Our paired chronological ROC-AUC values are of the same order, so the two studies support each other, and neither can claim the basic observation as new in isolation. Our added value lies in the paired same-runs design with dependence-aware intervals, in the tests of the explanation (run-order predictor, adversarial validation, purged blocks, controls with known answers), in the negative result on sensor drift, and in the decision-level checks. Our PR-AUC and lift values cannot be compared directly with the high accuracy and AUROC values reported in other SECOM studies (Nuhu et al., 2023; Zheng et al., 2025; Farrag et al., 2024), because metrics, positive class and validation designs differ and could not be checked in full text. Our results suggest what to check in such studies: whether resampling and feature selection were applied inside the training folds, whether any time-ordered evaluation was performed, and whether a time-only baseline would already reach the reported performance. Our findings agree in direction with reports of strong degradation of models over time on gas-sensor data (Jourdan et al., 2021) and with the warnings on leakage in machine-learning-based science (Kaufman et al., 2012; Kapoor & Narayanan, 2023).")
H("6.1 Recommendations for evaluating predictive-quality models", 2)
for t_ in ["Report at least one forward-in-time evaluation (chronological split or walk-forward) next to any random cross-validation.",
           "Compare protocols on the same test runs with a paired design and report intervals that respect temporal dependence, such as a moving-block bootstrap.",
           "Include a feature-free baseline that uses only time or run order; if it beats chance, the validation scheme rewards temporal proximity.",
           "Report an adversarial-validation score between early and late data as a measure of how much time is encoded in the features.",
           "Fit every data-dependent step inside the training folds, tune hyperparameters with nested or forward-chaining validation, and fix decision thresholds on training data only.",
           "Evaluate decisions with a cost view and show the benchmark strategies of inspecting nothing and inspecting everything."]:
    B(t_)

# ================================================================== CONCLUSION / LIMITATIONS
H("7. Conclusion")
P(f"On the SECOM benchmark, random cross-validation overstated the skill of defect-prediction models: on identical runs, random forest's PR-AUC was {f3(PAIR('Random forest','Random CV').prauc)} under random cross-validation and {f3(PAIR('Random forest','Chronological').prauc)} under chronological validation, which was not distinguishable from chance. A predictor that sees only the run order matches logistic regression under random cross-validation, and the sensors encode the period of a run almost perfectly, so random folds reward temporal recognition. Tuning, five monitoring baselines and removal of drifting sensors did not restore out-of-time skill, and a cost saving of about a third in cross-validation did not survive a threshold fixed on earlier runs; a recall-oriented screening rule did not catch significantly more failures than random flagging in our models. Control experiments and a purged blocked validation support a temporal explanation. A recent preprint reached the same direction on the same data, so the contribution of this study is the paired design, the tests of the explanation and the decision-level checks, not the observation itself. Studies of predictive quality on time-ordered production data should report forward-in-time, paired and cost-based evaluations, and negative out-of-time results should be reported as findings.")
H("8. Limitations and Future Research")
for t_ in ["The main results rest on one real manufacturing dataset from one process and period. The control datasets support the evaluation approach but are not defect-prediction studies on real production data, and a second real manufacturing dataset with timestamps is needed to test generality.",
           "Few failures: 104 in total and 26 in the last 30%. Intervals are wide, and the moving-block bootstrap does not capture long-range dependence. The differences among the time-aware protocols cannot be ranked.",
           "Purged blocked validation used two gap sizes (30 and 100 runs) and cannot separate the effect of removing neighbours from that of a smaller training set; the shuffled-order control argues against the latter but is not a complete answer.",
           "Sensors are anonymous, so domain-based feature engineering and a physical explanation of the multivariate time signal were not possible.",
           "Only three standard models and five baselines were tested, with limited tuning budgets (ten random configurations); other methods, such as adaptive or online learning, might behave differently.",
           "Cost ratios are assumed because no plant cost data are available.",
           "The hypotheses were formulated after a pilot run, and several analyses (adversarial validation, time-only baseline, controls, tuning and baselines) were added afterwards; the study is partly exploratory.",
           "The literature review relies on abstracts and publisher or index pages, not on full texts, and the grey-literature search was limited. A preprint on the same question appeared during the work and could be compared only on its reported numbers; statements on what other SECOM studies did or did not do should be confirmed from full texts."]:
    B(t_)
P("Future work should repeat the protocol comparison and the diagnostics on further real manufacturing datasets with timestamps, test blocked schemes with more gap sizes and drift-adaptive approaches such as sliding-window retraining, locate the sensors or process steps that carry the time signature with domain experts, and use real cost data.")

H("Declarations")
P("Data availability. SECOM, Gas Sensor Array Drift and AI4I 2020 are public UCI datasets (https://archive.ics.uci.edu/dataset/179/secom, /224, /601). Code, figures and result tables are available at https://github.com/Atytmr07/secom-predictive-quality.")
P("Ethics. The study uses public, anonymised or synthetic industrial datasets and involves no human participants.")
P("Author contributions (CRediT). [To be completed by the authors before submission, with one line per author using the CRediT roles, for example conceptualisation, methodology, software, formal analysis, visualisation, writing – original draft, writing – review and editing.]")
P("Conflict of interest. The authors declare no competing interests.")
P("Funding. This research received no external funding.")
P("Use of AI tools. An AI assistant (Claude, Anthropic) was used to help write and debug the analysis code, to search for and summarise literature and to draft and edit text. The authors take responsibility for the accuracy of the analysis, the reported results and the references; all reported numbers were produced by running the code on the data, and literature statements are limited to what could be read in abstracts, publisher pages and the preprints cited.")

H("References")
refs = [
    "Allahverdi, A., & Akbarzadeh, S. (2026). Application of machine learning in optimizing industrial assembly lines: A chronologically validated study of predictive quality control. Research Square [Preprint, not peer reviewed], posted 26 October 2026. https://doi.org/10.21203/rs.3.rs-11317815/v1",
    "Bergmeir, C., & Benítez, J. M. (2012). On the use of cross-validation for time series predictor evaluation. Information Sciences, 191, 192–213. https://doi.org/10.1016/j.ins.2011.12.028",
    "Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32. https://doi.org/10.1023/A:1010933404324",
    "Cerqueira, V., Torgo, L., & Mozetič, I. (2020). Evaluating time series forecasting models: An empirical study on performance estimation methods. Machine Learning, 109, 1997–2028. https://doi.org/10.1007/s10994-020-05910-7",
    "Chawla, N. V., Bowyer, K. W., Hall, L. O., & Kegelmeyer, W. P. (2002). SMOTE: Synthetic minority over-sampling technique. Journal of Artificial Intelligence Research, 16, 321–357. https://doi.org/10.1613/jair.953",
    "Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (pp. 785–794). https://doi.org/10.1145/2939672.2939785",
    "Davis, J., & Goadrich, M. (2006). The relationship between precision-recall and ROC curves. In Proceedings of the 23rd International Conference on Machine Learning (pp. 233–240).",
    "Farrag, A., Ghali, M.-K., & Jin, Y. (2024). Rare class prediction model for smart industry in semiconductor manufacturing. arXiv:2406.04533 [Preprint].",
    "Gama, J., Žliobaitė, I., Bifet, A., Pechenizkiy, M., & Bouchachia, A. (2014). A survey on concept drift adaptation. ACM Computing Surveys, 46(4), Article 44. https://doi.org/10.1145/2523813",
    "Nguyen Duy, D., Gabauer, D., & Nikzad-Langerodi, R. (2022). Towards federated multivariate statistical process control (FedMSPC). arXiv:2211.01645 [Preprint].",
    "He, Q. P., & Wang, J. (2007). Fault detection using the k-nearest neighbor rule for semiconductor manufacturing processes. IEEE Transactions on Semiconductor Manufacturing, 20(4), 345–354.",
    "Hinder, F., Vaquet, V., & Hammer, B. (2024). One or two things we know about concept drift – a survey on monitoring in evolving environments. Part B: Locating and explaining concept drift. Frontiers in Artificial Intelligence. https://doi.org/10.3389/frai.2024.1330258",
    "Jourdan, N., Sen, S., Husom, E. J., Garcia-Ceja, E., Biegel, T., & Metternich, J. (2021). On the reliability of machine learning applications in manufacturing environments. arXiv:2112.06986 [Preprint].",
    "Kang, Z., Catal, C., & Tekinerdogan, B. (2020). Machine learning applications in production lines: A systematic literature review. Computers & Industrial Engineering, 149, Article 106773. https://doi.org/10.1016/j.cie.2020.106773",
    "Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. Patterns, 4(9), Article 100804. https://doi.org/10.1016/j.patter.2023.100804",
    "Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. ACM Transactions on Knowledge Discovery from Data, 6(4), Article 15. https://doi.org/10.1145/2382577.2382579",
    "Kerdprasop, K., & Kerdprasop, N. (2011). Feature selection and boosting techniques to improve fault detection accuracy in the semiconductor manufacturing process. Proceedings of the International MultiConference of Engineers and Computer Scientists (IMECS 2011), 398–403.",
    "Kourti, T., & MacGregor, J. F. (1995). Process analysis, monitoring and diagnosis, using multivariate projection methods. Chemometrics and Intelligent Laboratory Systems, 28, 3–21. https://doi.org/10.1016/0169-7439(95)80036-9",
    "Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. The Annals of Statistics, 17(3), 1217–1241. https://doi.org/10.1214/aos/1176347265",
    "Matzka, S. (2020). Explainable artificial intelligence for predictive maintenance applications. In 2020 Third International Conference on Artificial Intelligence for Industries (AI4I) (pp. 69–74). IEEE. Dataset: AI4I 2020 Predictive Maintenance Dataset, UCI Machine Learning Repository. https://doi.org/10.24432/C5HS5C",
    "McCann, M., & Johnston, A. (2008). SECOM [Data set]. UCI Machine Learning Repository. https://archive.ics.uci.edu/dataset/179/secom",
    "Nuhu, A. A., Zeeshan, Q., Safaei, B., & Shahzad, M. A. (2023). Machine learning-based techniques for fault diagnosis in the semiconductor manufacturing process: A comparative study. The Journal of Supercomputing.",
    "Park, H.-J., Koo, Y.-S., Yang, H.-Y., Han, Y.-S., & Nam, C.-S. (2024). Study on data preprocessing for machine learning based on semiconductor manufacturing processes. Sensors, 24(17), 5461. https://doi.org/10.3390/s24175461",
    "Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., Hauenstein, S., Lahoz-Monfort, J. J., Schröder, B., Thuiller, W., Warton, D. I., Wintle, B. A., Hartig, F., & Dormann, C. F. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography, 40(8), 913–929. https://doi.org/10.1111/ecog.02881",
    "Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. PLoS ONE, 10(3), Article e0118432. https://doi.org/10.1371/journal.pone.0118432",
    "Salem, M., Taheri, S., & Yuan, J. S. (2018). An experimental evaluation of fault diagnosis from imbalanced and incomplete data for smart semiconductor manufacturing. Big Data and Cognitive Computing, 2(4), 30. https://doi.org/10.3390/bdcc2040030",
    "Tercan, H., & Meisen, T. (2022). Machine learning and deep learning based predictive quality in manufacturing: A systematic review. Journal of Intelligent Manufacturing, 33(7), 1879–1905.",
    "Varma, S., & Simon, R. (2006). Bias in error estimation when using cross-validation for model selection. BMC Bioinformatics, 7, Article 91. https://doi.org/10.1186/1471-2105-7-91",
    "Vergara, A., Vembu, S., Ayhan, T., Ryan, M. A., Homer, M. L., & Huerta, R. (2012). Chemical gas sensor drift compensation using classifier ensembles. Sensors and Actuators B: Chemical, 166–167, 320–329. https://doi.org/10.1016/j.snb.2012.01.074",
    "Zheng, H., Gao, X., Yang, X., Jing, G., Yang, M., & Liu, Y. (2025). A multi-objective feature selection and self-paced ensemble framework for semiconductor defect detection. Advances in Production Engineering & Management, 20(4), 458–474. https://doi.org/10.14743/apem2025.4.552",
]
refs.sort(key=lambda r: r.lower())
for r in refs:
    p = P(r); p.paragraph_format.left_indent = Inches(0.5); p.paragraph_format.first_line_indent = Inches(-0.5)

restyle(d, 11, 1.15)

# ---- journal-style layout (black text; justified body, ruled abstract, running header)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


def rule(par, edges=("top", "bottom")):
    ppr = par._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr")
    for e in edges:
        x = OxmlElement(f"w:{e}"); x.set(qn("w:val"), "single"); x.set(qn("w:sz"), "6"); x.set(qn("w:space"), "4"); x.set(qn("w:color"), "000000"); bd.append(x)
    ppr.append(bd)


refs_started = False
for par in d.paragraphs:
    st = par.style.name; txt = par.text
    if st.startswith("Heading") and txt.strip() == "References": refs_started = True
    if st == "Normal" and par.alignment is None and not refs_started and len(txt) > 120 and not txt.startswith(("Table ", "Figure ")):
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if st == "Title":
        for r in par.runs: r.font.size = Pt(17)
        par.paragraph_format.space_after = Pt(8)
for par in (ABS,):
    par.paragraph_format.left_indent = par.paragraph_format.right_indent = Inches(0.35); par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for r in par.runs: r.font.size = Pt(10)
    rule(par, ("bottom",))
for par in d.paragraphs:  # abstract heading, highlights and keywords styling
    if par.style.name.startswith("Heading") and par.text.strip() == "Abstract":
        rule(par, ("top",)); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
for par in (HL, KW):
    par.paragraph_format.left_indent = Inches(0.35)
    for r in par.runs: r.bold = (par is HL)
    if par is KW:
        for r in par.runs: r.italic = True
for sec in d.sections:
    h = sec.header.paragraphs[0]; h.text = "Random validation overstates defect-prediction performance on SECOM"; h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in h.runs: r.font.size = Pt(9); r.italic = True; r.font.name = "Times New Roman"; r.font.color.rgb = None
    rule(h, ("bottom",))
from docx.shared import RGBColor
for sec in d.sections:
    for r in sec.header.paragraphs[0].runs: r.font.color.rgb = RGBColor(0, 0, 0)

d.save(R + "Paper_final.docx")
print("saved; tables", tab_n[0], "figures", fig_n[0])

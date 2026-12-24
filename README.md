# How Much Apparent Skill Survives Forward Validation? Defect Prediction on SECOM

Code, results and LaTeX source for a study of defect prediction on the public [UCI SECOM](https://archive.ics.uci.edu/dataset/179/secom) semiconductor dataset (1,567 production runs, 590 anonymised sensors, 104 failures).

**Authors:** Atay Tümer, Nurbanu Sarı, Sueda Yurdakonar
**Paper:** [paper_latex/main.pdf](paper_latex/main.pdf) (source: [paper_latex/main.tex](paper_latex/main.tex))

## Main results

ROC-AUC on the same last 30% of runs (471 runs, 26 failures); random validation is the mean over 20 partitions, brackets are 95% moving-block bootstrap intervals.

| Model | Random 5-fold | Chronological | Paired difference |
|---|---|---|---|
| Logistic regression | 0.68 | 0.58 | 0.10 [0.01, 0.19] |
| Random forest | 0.68 | 0.51 | 0.17 [0.04, 0.30] |
| XGBoost | 0.69 | 0.53 | 0.16 [0.07, 0.26] |

- **Random cross-validation overstates forward skill.** Three test windows and walk-forward evaluation show the same pattern.
- **Part of the apparent skill needs no sensor-failure relation.** With labels permuted within blocks of 50 runs, random validation still reproduces 36-52% of the ROC-AUC in excess of 0.5. A predictor that sees only the run index reaches 0.66.
- **The rest is local.** Within 50-run blocks the random forest still ranks failures above passes (ROC-AUC 0.62), but this does not carry over to later runs.
- **Common remedies help little.** Stable sensors and process-monitoring baselines do not restore skill; retraining every 10 runs gives weak evidence of skill for XGBoost only.
- **Cost savings estimated with random validation largely vanish** in forward use.

The forward test sets contain 26 to 45 failures, so weak forward skill (ROC-AUC around 0.6) cannot be excluded.

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# unzip https://archive.ics.uci.edu/static/public/179/secom.zip into data/raw/
cd src
for p in random forward sweep within shuffle tuned early subsets; do python exp.py $p; done   # scores -> results/*.npz (already included)
python analyse.py          # statistics -> results/stats.json (already included)
cd .. && bash build_paper.sh   # tables, figures, numbers and PDF (needs XeLaTeX and BibTeX)
```

| File | Purpose |
|---|---|
| `src/core.py` | Leakage-free pipeline, fold builders, metrics, bootstrap |
| `src/exp.py` | Prediction runs, one part per experiment |
| `src/analyse.py` | All statistics reported for SECOM |
| `src/build_paper.py` | LaTeX tables, figures and number macros |
| `src/control_datasets.py`, `src/robust_eval.py`, `src/adv_stable.py` | Control datasets and adversarial validation (`reports/*.csv`) |

The control datasets are UCI 224 (Gas Sensor Array Drift) and 601 (AI4I 2020), unzipped to `data/raw_extra/gas/` and `data/raw_extra/ai4i/`. For Overleaf, upload the contents of `paper_latex/` and select XeLaTeX.

## Earlier analyses

The other scripts in `src/` and the files in `reports/` belong to earlier stages of the project. They used a single random partition and fitted the missing-value filter and the XGBoost class weight on all runs, so their numbers differ from the paper. Where they differ, the paper is authoritative. `src/make_paper*.py` built a superseded Word version.

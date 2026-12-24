# Referee-style review of the manuscript and actions taken

Manuscript: `paper_latex/main.tex`. Reviewed as a critical referee would, on the previous version; December 2026.

## Major points

| # | Objection | Action |
|---|---|---|
| 1 | The headline rests on one random partition. Random-forest lift on the last 30% was 3.44 with seed 0, but 2.50 (SD 0.56) over 20 partitions. | All random-validation results averaged over 20 partitions; PR-AUC gap corrected from 0.137 to 0.082. |
| 2 | The claim that period recognition explains the skill was asserted, not measured. | Within-block label permutation, within-block ROC-AUC and block-length sweep. Result: 36-52% of excess ROC-AUC, not all of it. Claim weakened. |
| 3 | Small leaks: missing-value filter and XGBoost class weight used all runs. | Both fitted on training runs only (`src/core.py`); everything recomputed. |
| 4 | "100 runs are one to two weeks" is wrong. | Corrected: median 4.3 days. |
| 5 | Null results were presented as support for hypotheses. | Hypothesis formalism removed; minimum detectable ROC-AUC reported (0.66 and 0.62). |
| 6 | The closest preprint is now a journal article, and criticism of it (no random-flagging comparison) appears to be out of date. | Article cited, criticism removed, all comparisons labelled as referring to the preprint. |
| 7 | KS tests assume independent runs. | Null distribution from block assignment with FDR control: 225 instead of 270 of 446 sensors. |
| 8 | Skill in the shuffled data was read as genuine signal. | Corrected: shuffling leaves period information in the sensors. |
| 9 | "A gap of 100 runs removes all skill" is partly a pooling artefact. | Softened; within-fold ROC-AUC checked. |
| 10 | Would frequent retraining recover the skill? | Added retraining every 150, 50, 25 and 10 runs. Weak positive evidence for XGBoost, reported. |
| 11 | Statements about other SECOM studies relied on abstracts. | Four studies read in full; audit table added. |
| 12 | Different intervals for the same quantity in different tables. | One definition, one script, numbers inserted through macros. |

## Open points that more analysis of SECOM cannot solve
1. One production dataset with 26 to 45 failures in the forward test sets. A second time-stamped production dataset is the most valuable addition.
2. The published article by Allahverdi and Akbarzadeh (2026, doi 10.1186/s44147-026-01371-2) and Nuhu et al. (2023) must be read in full by the authors; adjust Sections 1 and 2.3 if the article already contains any of our analyses.
3. The analysis is exploratory; it was not preregistered.
4. The multiple comparisons are not formally corrected.
5. Affiliations, corresponding author, author contributions and the journal's own template are needed at submission. Authors must confirm the funding, competing-interest and AI-use statements.

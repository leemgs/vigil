# VIGIL 100-pair non-author annotation — score report

- Annotation file: `human_100_annotator_responses.csv` (scored as received; no edit, no imputation)
- Scored pairs: **100 / 100** (skipped blank/invalid label: 0; missing: 0; duplicate: 0)
- Gold distribution: {'NO': 70, 'YES': 30}; annotator distribution: {'NO': 71, 'YES': 29}; confidence distribution: {'High': 24, 'Medium': 76}
- Confusion (rows gold, cols annotator): TP=15, FP=14, FN=15, TN=56
- Accuracy: **0.710** (Wilson 95% CI [0.615, 0.790]; pair bootstrap 95% CI [0.620, 0.790]; dispute-cluster bootstrap 95% CI [0.598, 0.806])
- Cohen's kappa: **0.3029** (observed agreement 0.710, expected 0.584; pair bootstrap 95% CI [0.099, 0.497]; dispute-cluster bootstrap 95% CI [0.097, 0.495])
- YES-class P/R/F1: 0.517 / 0.500 / 0.508
- Rationale: filled 100/100; length min 37, median 79, max 255 characters; notes filled: 0/100; Medium rows with generic rule wording ('tends ...' / 'typically ...'): 57 of 76

## Confidence strata
| Confidence | n | Correct | Accuracy | Wilson 95% CI | Kappa | TP/FP/FN/TN |
|---|---:|---:|---:|---|---:|---|
| High | 24 | 23 | 0.958 | [0.798, 0.993] | 0.913 | 9/0/1/14 |
| Medium | 76 | 48 | 0.632 | [0.519, 0.731] | 0.050 | 6/14/14/42 |
| Low | 0 | - | - | - | - | - |

## Per archetype
| Archetype | n | Correct | Accuracy | Kappa | TP/FP/FN/TN |
|---|---:|---:|---:|---:|---|
| deployment / product liability | 20 | 16 | 0.800 | 0.524 | 4/2/2/12 |
| model-weight release | 20 | 14 | 0.700 | 0.348 | 4/4/2/10 |
| output reproduction | 20 | 13 | 0.650 | 0.125 | 2/3/4/11 |
| privacy / publicity | 20 | 15 | 0.750 | 0.432 | 4/3/2/11 |
| training-data ingestion | 20 | 13 | 0.650 | 0.028 | 1/2/5/12 |

## Stale-authority distractors
| Subset | n | Correct | Accuracy | Kappa | TP/FP/FN/TN |
|---|---:|---:|---:|---:|---|
| stale distractor | 20 | 13 | 0.650 | 0.205 | 3/4/3/10 |
| non-distractor | 80 | 58 | 0.725 | 0.329 | 12/10/12/46 |

## Dispute-level statistics
- Disputes represented: 27 (mean 3.70 pairs per dispute)
- Dispute accuracy mean +- sd: 0.677 +- 0.357
- Disputes with all pairs correct: 10 / 27; majority label matches gold: 18 / 27
- Dispute-level sign test (exact two-sided binomial): correct>wrong in 18, wrong>correct in 7, tied 2 (p = 0.04329)

## Model comparison on the same 100 pairs (GPT-4o)
| Condition | Seed | Acc vs gold | Kappa vs gold | Acc vs human | Kappa vs human | McNemar human-only / model-only correct (p) |
|---|---:|---:|---:|---:|---:|---|
| vigil_full | 0 | 0.860 (86/100) | 0.701 | 0.59 (59/100) | 0.121 | 13 / 28 (p = 0.02753) |
| gate_only | 0 | 0.930 (93/100) | 0.844 | 0.64 (64/100) | 0.192 | 7 / 29 (p = 0.0003126) |
| gate_only_matched | 0 | 0.900 (90/100) | 0.779 | 0.63 (63/100) | 0.177 | 9 / 28 (p = 0.002563) |
| no_gate | 0 | 0.900 (90/100) | 0.783 | 0.65 (65/100) | 0.236 | 8 / 27 (p = 0.001878) |
| vigil_full | 1 | 0.840 (84/100) | 0.664 | 0.57 (57/100) | 0.094 | 15 / 28 (p = 0.06599) |
| gate_only | 1 | 0.940 (94/100) | 0.865 | 0.65 (65/100) | 0.207 | 6 / 29 (p = 0.0001168) |
| no_gate | 1 | 0.890 (89/100) | 0.763 | 0.64 (64/100) | 0.221 | 9 / 27 (p = 0.003933) |

Headline check (71/100; TP15/FP14/FN15/TN56; kappa 0.3029; High 23/24; Medium 48/76; notes 0): **PASS**


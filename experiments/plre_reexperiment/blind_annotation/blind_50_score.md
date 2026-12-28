# VIGIL blind annotation score (50-pair kit)

- Scored pairs: **50 / 50** (skipped blank/invalid: 0; missing: 0)
- Confusion (rows gold, cols annotator): TP=15, FP=1, FN=0, TN=34
- Accuracy: **0.980** (pair bootstrap 95% CI [0.940, 1.000])
- Cohen's kappa: **0.953** (pair bootstrap 95% CI [0.841, 1.000]; dispute-cluster bootstrap 95% CI [0.840, 1.000])
- YES-class P/R/F1: 0.938 / 1.000 / 0.968
- Gold distribution: {'NO': 35, 'YES': 15}; annotator distribution: {'NO': 34, 'YES': 16}

## Dispute-level stats
- Disputes represented: 20 (mean 2.50 pairs per dispute)
- Dispute accuracy mean ± std: 0.990 ± 0.044
- Disputes with all pairs correct: 19 / 20
- Disputes whose majority label matches gold: 20 / 20
- Dispute-level sign test (more-correct-than-wrong vs. more-wrong-than-correct disputes; exact two-sided binomial p): correct>wrong in 20, wrong>correct in 0, tied 0 (p = 1.907e-06)

## Per archetype
| Archetype | n | Accuracy | Kappa | TP | FP | FN | TN |
|---|---:|---:|---:|---:|---:|---:|---:|
| deployment / product liability | 10 | 0.900 | 0.783 | 3 | 1 | 0 | 6 |
| model-weight release | 10 | 1.000 | 1.000 | 3 | 0 | 0 | 7 |
| output reproduction | 10 | 1.000 | 1.000 | 3 | 0 | 0 | 7 |
| privacy / publicity | 10 | 1.000 | 1.000 | 3 | 0 | 0 | 7 |
| training-data ingestion | 10 | 1.000 | 1.000 | 3 | 0 | 0 | 7 |


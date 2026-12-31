# VIGIL --- appendix_moved (appendices moved out of the main paper PDF)

R19 slim submission. The appendices below are stored verbatim, one file per appendix, and are
printed with the same appendix letters and table numbers as the full-length appendix (Tables 1--117).
The compiled file is `appendix_moved.pdf` (rebuilt 2026-12-30 in the IJCAI 2027 template, 36 pp.).

| App. | File | Contents | Tables |
|---|---|---|---|
| E | `S1_noisy_extraction_phase_boundary.tex` | Error-injected simulation with the measured Protocol P2 extraction-error rates (explicitly not an extracted-status LLM run): retrieval-stage Pareto phase boundary, error-injected degradation curve, noisy-status sensitivity sweep and P2-rate bins. | 14--18 |
| L | `S2_primary_100pair_full_results.tex` | Full results of the primary 100-pair prompt-matched benchmark (58 tables): both seeds, non-distractor subset, label-flip sensitivity, cross-model check, prompt-matched gate control, date reach and input matching, error anatomy, paired inference and per-archetype errors, leave-one-archetype-out, disputes and defendants, dispute-clustered inference, weighting paths, LOAO instability, defendant concentration, LLM (Claude) label-consistency check (not human annotation), open-weight five-seed checks (Qwen2.5-7B, Mistral-7B), extracted-status run, pre-registered W5 factorial and W2 extractor v2. | 26--83 |
| Q | `S3_channel_decomposition_support_gate.tex` | Exact channel identity (evidence, instruction, cue) across the full four-condition replications; support-gate tables, operating condition and out-of-sample verification. | 92--97 |
| U | `S4_retrieval_stage_comparator_audit.tex` | Offline retrieval-stage comparator audit on the 100-pair benchmark (exact-date filter, BM25 top-k, recency hybrids) with the comparator table. | 106--108 |
| V | `S5_external_baselines.tex` | External and standard baselines on the 100 pairs (lexical, BM25, temporal, NLI, LODO logistic stack with and without oracle validity features). | 109 |
| W | `S6_support_gate_sensitivity.tex` | Offline support-gate threshold/policy sweep, abstention-risk calibration curve, stability and subsampling checks (exploratory, in-sample). | 110--112 |
| - (unnumbered) | `ijcai_trimmed_from_main.tex` | Material moved out of the 9-page IJCAI 2027 main paper (`ijcai_main.tex`): the two-panel Figure 1, the units / treatment-layer / dataset / audit-matrix tables and the full rows/panels of the controlled-benchmark and end-to-end tables. Kept verbatim so no main-paper source is lost. | continuation |

## Files

- `S1_*.tex` ... `S6_*.tex` --- the moved appendix sections (verbatim; one file per appendix).
- `appendix_moved.tex` --- master file that inputs them with counters restored (same letters/numbers).
- `appendix_moved.pdf` --- compiled supplementary appendix.
- `guide.tex` --- the Appendix Guide printed in the main paper PDF (kept/moved map and label bridge).
- `manifest.json` --- moved titles and the counter resets read by `paper/make_slim_appendix.py`.
- `ijcai27.sty`, `references.bib` --- copies so this folder builds on its own (IJCAI 2027 template).

## Rebuild

```
cd paper/appendix_moved
pdflatex appendix_moved && bibtex appendix_moved && pdflatex appendix_moved && pdflatex appendix_moved
```

(or `tectonic -X compile appendix_moved.tex --outdir out`; under XeTeX the
preamble loads the metric-compatible Liberation Serif Times clone via fontspec).

Rebuilt 2026-12-31 in the IJCAI template: 36 pp., SHA-256
`853d2e7ccbe624cdcf3bc37f783e7eef0672d826f9e43f621b9a7b839d2639a0`; it includes
`ijcai_trimmed_from_main.tex` (material moved out of the 9-page main paper) and
the corrected main-paper label bridge (tab:audit=4, tab:controlled=5, tab:e2e=6,
sec:plre_recovery=4.2). The kept appendices (registry audit, human-evaluation
protocol, 32-scenario check, prospective evaluation) are compiled separately as
`../appendix_slim.pdf` (25 pp.) by `../build_appendix_slim.sh` and shipped in
the anonymous ZIP as `appendix_slim.pdf`.

# False-closure cross-validation (Appendix E <-> Appendix L.17)

Source: `scripts/analyze_false_closure_crossval.py` (offline, deterministic; no model call).

## 1. Instance layer (243 passage instances)

- TP 16 / FP 79 / FN 5 / TN 143; closed P 0.1684 [0.1064, 0.2562], R 0.7619 [0.5491, 0.8937], F1 0.2759
- 4-class exact accuracy 84/243 = 0.3457
- False closures 79/222 = 0.3559 of non-closed instances (52/179 = 0.2905 of oracle-open)
- Missed closures 5: {'closing_edge_read_as_narrowing': 4, 'premature_ex_post_closure_extracted_open_temporally_correct': 1}; dated-closure recall 0.8

## 2. False-closure taxonomy (released trigger edges only)

| type | name | instances | share | pairs | target authorities | relations |
|---|---|---:|---:|---:|---:|---|
| T1 | multi_target_blanket_vacatur | 74 | 0.9367 | 55 | 13 | {'vacates': 74} |
| T2 | hierarchy_inversion_vacatur | 3 | 0.038 | 3 | 1 | {'vacates': 3} |
| T3 | lateral_supersede_or_reverse | 2 | 0.0253 | 2 | 2 | {'supersedes': 1, 'reverses': 1} |

- By trigger relation: {'vacates': 77, 'supersedes': 1, 'reverses': 1}
- By source authority: {'d_gonzalez_2023': 74, 't_andersen_2023': 3, 't_dailynews_2025': 1, 'd_walters_2025': 1}
- By oracle status of target: {'cautionary': 3, 'narrowed': 24, 'open': 52}
- Quote content: {'declined_to_resolve_quote': 72, 'empty_quote': 6, 'other_quote': 1}

## 3. Status counterfactuals (remove one type's spurious closing edges)

| variant | TP | FP | FN | closed P | closed R | closed F1 | 4-class acc |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 16 | 79 | 5 | 0.1684 | 0.7619 | 0.2759 | 84/243 |
| minus_T1_edges | 16 | 12 | 5 | 0.5714 | 0.7619 | 0.6531 | 114/243 |
| minus_T2_edges | 16 | 76 | 5 | 0.1739 | 0.7619 | 0.2832 | 84/243 |
| minus_T3_edges | 16 | 77 | 5 | 0.172 | 0.7619 | 0.2807 | 85/243 |
| minus_all_false_closing_edges | 16 | 0 | 5 | 1.0 | 0.7619 | 0.8649 | 115/243 |

## 4. Stage B attribution (Qwen2.5-7B pooled seeds 0-1, n=200)

- no gate {'tp': 50, 'fp': 7, 'fn': 10, 'precision': 0.8772, 'recall': 0.8333, 'f1': 0.8547}
- extracted matched {'tp': 46, 'fp': 10, 'fn': 14, 'precision': 0.8214, 'recall': 0.7667, 'f1': 0.7931}
- oracle matched {'tp': 50, 'fp': 6, 'fn': 10, 'precision': 0.8929, 'recall': 0.8333, 'f1': 0.8621}
- flips vs no gate: {'n': 17, 'broken': 12, 'fixed': 5, 'by_type_affecting_observation': {'T1:broken': 10, 'T1:fixed': 1, 'T2:fixed': 2, 'no_added_fc:broken': 2, 'no_added_fc:fixed': 2}}
- decision differences vs oracle matched: {'n': 8, 'all_from': ['T1'], 'oracle_right_extracted_wrong': 8, 'oracle_wrong_extracted_right': 0, 'pair_ids': ['plre_00026', 'plre_00028', 'plre_00045', 'plre_00094']}
- measured false-drop damage: {'base_correct_observations_with_any_added_fc': 111, 'broken': 10, 'delta_hat': 0.0901, 'wilson95': [0.0497, 0.1579], 'clopper_pearson_upper95': 0.148, 'T1_only': {'base_correct_observations': 107, 'broken': 10, 'delta_hat': 0.0935, 'clopper_pearson_upper95': 0.1534}}
- stored-answer counterfactual, correct all false closures: F1 0.8621 (TP 50, FP 6, FN 10; reverted 120)
- correct T1 only: F1 0.8621; correct T2 only: F1 0.7931; correct T3 only: F1 0.7931

## 5. Appendix E <-> L.17 agreement

| quantity | Appendix E (injected) | L.17 (observed) | status |
|---|---|---|---|
| closing recall s (missed-closure channel) | 0.7963 | 0.7619 | matches within 0.034 (released) / 0.004 (dated closure, 16/20=0.800) |
| missed-closure rate 1-s | 0.2037 | 0.2381 | matches: 20.4% injected vs 23.8% released (20.0% under dated closure) |
| false-closure rate f (per predicted action vs per instance) | 0.0449 | 0.2905 | mismatch: the injected 4.5% action-changing false actions are 6.5x below the observed per-open-instance false-closure rate (52/179=29.1%; 79/222=35.6%), and 79% of the 34 predicted closing edges are spurious (27/34) |
| false-drop damage delta | 0.238 | 0.0901 | mismatch (conservative): the date-filter upper bound 0.238 over-predicts damage at the L.17 operating point; measured 10/111=0.090 (one-sided CP upper95 0.148) |
| oracle anchors (no gate / matched) | GPT-4o seed-0 stored runs: 0.8571 / 0.8529 (date filter 0.8696) | Qwen2.5-7B pooled: no gate 0.8547, oracle matched 0.8621 | different base model (the Appendix E evaluator is anchored on the GPT-4o seed-0 stored answers; L.17 uses Qwen2.5-7B); see evaluator.qwen_anchored_sensitivity |

- evaluator P2 point: {'delta_0': 0.8538, 'delta_0238': 0.8299, 'delta_05': 0.8038}
- evaluator at L.17 rates: {'f_open_s_dated_delta_0238': 0.7229, 'f_open_s_released_delta_0238': 0.7231, 'f_nonclosed_delta_0238': 0.7009, 'f_open_s_released_delta_measured': 0.8034, 'f_nonclosed_delta_measured': 0.7945, 'observed_extracted_matched_f1': 0.7931, 'implied_delta_open': 0.1087, 'implied_delta_nonclosed': 0.0923}
- ordered decomposition: {'start_p2_point_delta_0238': 0.8299, 'step_f_to_l17_open': 0.7229, 'step_delta_to_measured': 0.8032, 'step_s_to_l17_released': 0.8034, 'observed': 0.7931, 'residual_attributed_to_cross_model_anchor': -0.0103}
- Qwen-anchored sensitivity: {'p2_point_delta_0238': 0.8481, 'l17_f_open_delta_0238': 0.7211, 'l17_f_open_delta_measured': 0.8159, 'l17_f_nonclosed_delta_measured': 0.8052}

## 6. Verified scope vs unverified boundary

- Verified: 243 passage instances with oracle and extracted statuses (data/plre_test_100.extracted_status.jsonl; provenance SHA-256 in outputs/extracted_status/derive_meta.json and the lock files)
- Verified: 251 predicted negative edges with raw Stage A outputs, relations and quotes (outputs/extracted_status/edge_extractions.jsonl; 1,170 records, 0 paid calls)
- Verified: 12 released gold edges (9 closing, 3 weakening) and 49-authority metadata (data/authority_graph_edges.csv, data/authorities_2020_2025.csv)
- Verified: stored Stage B predictions for Qwen2.5-7B and Mistral-7B (outputs/...) and the GPT-4o seed-0 anchors
- Unverified: 600 gold spans and per-span labels/predictions: withheld (aggregate summary only in data/extractor_span_summary_stats.csv); annotator count/guideline/IAA not recorded -> the 0.80/0.81 extraction F1 cannot be independently recomputed
- Unverified: Protocol P2 citator reference content and per-edge agreement: withheld (aggregate counts only in data/p2_citator_summary_stats.csv) -> the injected P2 rates are conditional
- Unverified: original global-graph per-edge extractor outputs: withheld -> no oracle-extractor replay
- Unverified: root-cause adjudication beyond the released fields (e.g. why the 7B extractor chose 'vacates') cannot be verified; the taxonomy uses only the released relation, quote, court and gold fields

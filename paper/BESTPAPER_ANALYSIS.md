# Common Themes in the Last Three Years of ACL Best Papers and How the VIGIL Paper Responds

Date: 2026-12-18 · This document is not included in the paper build.

## 1. Award winners checked and level of verification

| Year | Paper | Level of verification |
|---|---|---|
| 2026 | The Imperfective Paradox in Large Language Models (Ma, Miyao) | Listed among the top three papers on the [ACL 2026 official page](https://2026.aclweb.org/program/best_papers/). The page has no category heading, so the "Best Paper" label relies on search summaries |
| 2026 | Memory Efficiency and Resource-Rational Encoding in Sentence Processing (Xu, Dillon, Futrell) | Same as above |
| 2026 | Characterizing the Expressivity of Local Attention in Transformers (Li, Cotterell) | Same as above |
| 2025 | Native Sparse Attention: Hardware-Aligned and Natively Trainable Sparse Attention | Confirmed via ACL Anthology 2025.acl-long.1126 and award announcements |
| 2025 | Language Models Resist Alignment: Evidence From Data Compression | ACL Anthology 2025.acl-long.1141, Award: Best Paper |
| 2025 | The other 2 papers | **Unverified** (the committee report only confirms that there were four best papers) |
| 2024 | Deciphering Oracle Bone Language with Diffusion Models; Causal Estimation of Memorisation Profiles; Natural Language Satisfiability; Mission: Impossible Language Models; Why are Sensitive Functions Hard for Transformers | Based on a secondary source (hyper.ai). Official list unverified; only 5 of 7 confirmed |

The sample is about 10 verified papers, and the commonalities below are my own interpretation of this sample. They are not a direct check of the committee's selection criteria. The 2026 page has no statement of review rationale.

## 2. Commonalities (based on the sample)

1. **One clear conceptual or theoretical claim.** Many have claims backed by formal grounding: expressivity theorems, the learnability difficulty of sensitive functions, alignment resistance viewed through data compression, and natural-language satisfiability.
2. **Fundamental questions about language models or language itself.** Rather than applied systems, they ask about a model's capabilities and limits and about the principles of language processing. Connections to linguistics and cognitive science recur (imperfective, memory efficiency in sentence processing, impossible languages via minimal pairs).
3. **Controlled experimental design.** Hypotheses are tested by isolating variables one at a time (impossible-language contrasts, causal estimation of memorisation profiles).
4. **A large effect or broad generality.** Efficiency of a new architecture, or a conclusion that applies across models.
5. **A short, conceptual title and a clear one-line message.**
6. **Scale and rigor.** Claims are made over reproducible materials and a sufficient sample.

## 3. Where the VIGIL paper stands now (an honest assessment)

- **What fits:** one clear conceptual claim ("supersession is not a date"), controlled contrasts (same passages, differing only in whether labels are shown), explicit limitations, and a short conceptual title.
- **What does not fit:**
  - It is an applied, domain paper, so it differs in kind from the fundamental-question winners. None of the verified sample is a legal RAG system that won Best Paper.
  - The core figures (372 pairs) were lost, the reproducible set is 100 pairs, and its labels were reviewed by the authors.
  - The statistical evidence for the effect is weak (McNemar p=0.38, 0.06).
  - One model, one prompt.
- **Realistic judgment:** in this state, Best Paper is a low-probability goal that no edit can guarantee. Raising the chances of acceptance is the realistic direction.

## 4. What was reflected directly this time

- **Stronger formal grounding:** in response to commonality 2, Proposition 1 was added (main text §2, proof in the appendix).
  - (i) A document-local filter cannot go below the Bayes error E[min(p, 1−p)], and a date filter lets every closed precedent through.
  - (ii) The gate's stale pass-through rate is at most the closed-edge miss rate.
  - The appendix states that this is an elementary result, not a learning-theoretic guarantee. It connects to the existing edge-masking experiment (Table 1, RQ2).
- Already reflected: toning down the claim (direction, not magnitude), narrowing the scope (agent loop moved to the appendix), and a table of artifact availability.

## 5. Improvements only the authors can make (priority order)

1. Recover the 372 pairs, or have at least one independent annotator re-review the 100 pairs. Without that, the evidence level does not go up.
2. Repeat the label-display vs. removal contrast on other models (including open-weight) and several prompts, and report confidence intervals.
3. Control for the model's prior knowledge of the 49 authorities (anonymized precedents, precedents after the cutoff).
4. Generality check extending this contrast to the temporal-evidence problem in general RAG (at least one non-legal domain). This is the biggest path toward a fundamental-question paper.

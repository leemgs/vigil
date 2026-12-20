# VIGIL — ACL 리뷰어 관점 점검 및 Accept용 TODO

작성일: 2026-10-18 · 대상: `paper/` (main.tex, 본문 8쪽 + 부록)

이 문서는 논문 빌드에 포함되지 않습니다. 여기 적힌 수치는 모두 원고 본문,
또는 저장소 이력의 이전 원고(`paper_old/088_appendix.tex`, `065_evaluation.tex`;
커밋 `128228c`)에 저자가 이미 보고한 값입니다. 새로 만든 수치는 없습니다.

> **2026-12-16 최종 상태:** 최신 작업·해결 항목·제출 전 체크리스트는 맨 아래 **§29**를 보십시오. 앞 절들은 날짜별 이력이므로 당시 표 번호(예: 통제 실험을 Table 3으로 적은 부분)가 현재 빌드와 다를 수 있습니다. 현재 표 번호는 Table 1 treatment, Table 2 dataset, Table 3 PLRE, Table 4 ablation, Table 5 controlled입니다.

---

## 1. 예상 심사 결과

- **현재 예상:** Borderline / Weak Reject (Soundness 2.5–3, Excitement 3).
- **강점:**
  - 과제 정의가 새롭습니다(제품 속성 → 법적 위험 이론, 시점 조건부 근거).
  - "날짜 필터로는 안 되는 이유"(판례 효력 종료일 e_v는 이후 판결이 정함)가 명확합니다.
  - 상용 citator와 대조 검증(P2)했고, 부정적 결과인 P1 파일럿까지 정직하게 보고했습니다.
- **예상 거절 사유(심각도 순):**
  1. **통계적 근거 부재:** 핵심 비교(PLRE F1 0.78 vs 0.72, 372쌍)와 severity(0.79 vs 0.75,
     n=82)에 신뢰구간도 유의성 검정도 없습니다.
  2. **순환성 의심:** PLRE 쌍의 19.7%가 "효력 상실 판례" 오답 후보(stale distractor)이고,
     게이트는 바로 그것을 제거하도록 설계되었습니다. 이 후보들을 뺀 subset의 결과가 없습니다.
  3. **PLRE에서 핵심 비교군 누락:** 날짜 필터, 반복 횟수를 맞춘 self-refinement(B5),
     시간 인식 re-ranker가 PLRE에서 돌지 않았습니다. 개념적 논증만으로는 리뷰어를 설득하기 어렵습니다.
  4. **데이터 누수:** 분할이 분쟁 단위가 아니어서 같은 분쟁의 docket이 train/test에 걸칠 수 있습니다.
     제품 유형(archetype)도 5개뿐이라 일반화 검증이 약합니다.
  5. **사람 검증 규모가 작음:** 사람이 판정한 severity 테스트가 82건, 보고서 평가가 15건뿐이고,
     평가자는 모두 저자 기관 소속입니다.
  6. **재현성 의존:** 핵심 실험이 GPT-4o 특정 snapshot에 의존하고, P2는 비공개 상용 citator가 필요합니다.

---

## 2. 이번에 직접 수정한 항목 (커밋에 포함)

| 구분 | 수정 내용 |
|---|---|
| 근거 없는 주장 제거 | "instance-level 예측을 보관·공개하여 누구나 bootstrap CI 계산 가능"이라는 문장(Discussion, Limitations)을 삭제했습니다. 이전 원고에는 반대로 "보관하지 않았다(not retained)"고 적혀 있었고, 재실험 툴킷은 바로 그 예측을 다시 만들기 위한 것입니다. → **§4-1 확인 필요** |
| 근거 없는 주장 제거 | "Public AI-copyright trackers typically list a few hundred disputes"(출처 없음)를 삭제했습니다. |
| 검증 불가 사실 제거 | "gpt-4o-2024-08-06이 Azure OpenAI에서 retired"를 삭제했습니다(OpenAI API를 썼다는 서술과도 충돌). |
| 잘못된 논리 수정 | "open-weights 실행이 학습데이터 오염(contamination)을 부분 점검한다"를 "오염 confound를 제거하지 못한다"로 바꿨습니다. Llama도 같은 공개 판례로 학습되었을 수 있습니다. |
| 오해 소지 수정 | RQ2 "Evidence Sufficiency에서 VIGIL 최고"는 다른 시스템보다 우수하다는 뜻으로 읽힙니다. VIGIL 자체 점수 4.3/4.1/4.2/4.4/3.9(그중 최고가 Evidence Sufficiency)로 바꾸고, 쌍별 우위는 주장하지 않는다고 명시했습니다. |
| 서술 불일치 해소 | non-distractor 분석을 RQ4는 "스크립트로 제공", Limitations는 "향후 과제"라고 서로 다르게 적고 있었습니다. "이번 버전은 미보고"로 통일했습니다. |
| 서술 불일치 해소 | 데이터셋 범위를 한 곳은 "copyright/IP 소송", 다른 곳은 "privacy·publicity·product-liability 포함"이라고 적고 있었습니다. "U.S. AI-related litigation"으로 통일했습니다(§4-3 확인 필요). |
| 표기 충돌 | 판례 그래프 `P_t`가 제품 사양 `P`와 겹쳐 `\mathcal{P}_t`로 바꿨습니다. 완화책 `\mathcal{G}^*`가 목표 술어 `\mathcal{G}`와 겹쳐 `M^*`로 바꿨습니다. 정의되지 않은 기호 `C`가 들어 있던 `RiskScore(d_i,P,C)`는 서술형으로 바꿨습니다. |
| 해석 보강 | 게이트를 적용해도 stale 인용이 남는 이유(precedent chaining으로 문맥에 유입, 경계 사례에서 주석자 판단 불일치)를 저자 원고 그대로 RQ3에 넣었습니다. |
| 비교 조건 명시 | B1이 pre-labeler 행렬에서 composite bonus를 뺀 것이라는 점, B5가 토큰이 아니라 반복 횟수로 맞췄다는 점, Llama 실행에서는 baseline을 재실행하지 않았다는 점을 명시했습니다. |
| 분할 명시 | case 분할 70/10/20(분쟁 단위 아님), PLRE 분할은 "archetype으로 층화, 모든 split에 모든 archetype 포함"이라고 적었습니다. 원문의 "partitioned by archetype"은 unseen archetype 분할로 오해될 수 있었습니다. |
| 과장 완화 | 초록에 n=82가 "small"임을 표시했습니다. RQ1에 4점 차이를 확립된 차이로 보지 않는다고 적었습니다. P1은 사전 기준을 통과하지 못했다고 명시했습니다. |
| 중복 제거 | Related Work에서 Introduction과 같은 소송 사례 문장을 삭제했습니다. |
| 부록 복원 | "supplementary material"로만 미뤄 두었던 근거를 PDF 부록 A–G에 복원했습니다. 모두 저자가 보고한 값이며 현재 본문 수치와 전부 일치함을 확인했습니다. 관계별 edge 정확도, keyword heuristic(F1 0.52), P2 설계와 결과 표 2개, edge-error 전파 표, loop·retriever ablation, Observation 1 증명과 CRC 보정, backbone 표, 하이퍼파라미터, P1 파일럿 표가 들어 있습니다. |
| 참고문헌 | P1이 인용하는 `conan2022`를 다시 추가했습니다. 원래 항목의 "Centennial Edition"은 2013년판 명칭이라 틀렸고, govinfo에서 2022년판 제목과 부록 표 존재를 확인한 뒤 바로잡았습니다. 인용 49 → 50편. |
| 표 폭 | 부록 표 5개가 원래 크기로는 열 폭을 넘어 축소되고 있었습니다. 라벨을 줄이고 간격을 조정해 축소 없이 들어가게 했습니다. |

결과: 본문은 8쪽 이내(8쪽 초반에 종료), 전체 15쪽입니다. Overfull·미정의 참조·`??`·bibtex 경고·Type 3 폰트 모두 0건이고, 초록은 183단어입니다.

---

## 3. Accept를 위한 필수 TODO (추가 실험·검증 필요 — 직접 수행 불가)

저장소 이력 `backup/plre_reexperiment.zip`(커밋 `128228c`)에 아래 P0 1–3과 P1 4를
재실행하는 툴킷이 이미 있습니다(`run_plre_infer.py`, `compute_metrics.py`,
`run_b5_plre.py`, `regex_gate_passages.py`). 실행에는 **실제 PLRE test 372쌍 데이터**와
API 키가 필요합니다. 저장소에 있는 `plre_test_shells_372.jsonl`은 내용이 비어 있는 틀이고,
`plre_test_synthetic`은 조작된 합성 데이터라 **논문 결과에 절대 사용하면 안 됩니다**.

### P0 — 없으면 reject 가능성이 높음
1. **Paired bootstrap 95% CI:** VIGIL Full vs w/o gating(PLRE F1, stale-cite %, 372쌍,
   10,000 resamples), 그리고 severity VIGIL vs B5(n=82). Table 4·5·3에 CI 열을 추가하고 초록·결론에 반영합니다.
2. **Non-distractor subset F1:** 오답 후보(19.7% 비율이면 약 73쌍으로 추정)를 제외하고 gate vs no-gate를 비교합니다.
   이득이 대부분 사라지면 주장 범위를 "stale 근거 거부"로 좁혀야 합니다.
3. **PLRE 날짜 필터 baseline:** 문서 날짜 ≤ t_q만 남기는 필터입니다. 개념적 논증을 수치로
   뒷받침하는 가장 싼 실험이며, regex-gate도 함께 돌립니다.
4. **Table 4의 이상치 설명:** stale 인용은 "이미 닫힌 판례 인용"으로 정의되고, 닫힌 판례는
   indicator가 이미 제거합니다. 그런데 `w(·)`만 제거해도 stale이 4.1 → 7.8%로 늘어납니다.
   경로별 분해(chaining으로 들어온 것 vs 추출기가 놓친 closure)로 설명하지 않으면 리뷰어가 측정 오류를 의심합니다.

### P1 — 점수를 크게 올림
5. **B5(self-refinement)를 PLRE에서 실행:** "추가 연산 때문이 아니다"라는 주장을 직접 뒷받침합니다.
6. **분쟁 단위 재분할(dispute-blocked) 재평가**와 **leave-one-archetype-out** 평가.
7. **Severity의 사람 판정 test 확대:** 82건 → 200건 이상. 가능하면 외부(비소속) 주석자로 일부를 재판정합니다.
8. **RQ2 baseline별 평균 점수 표와 Wilcoxon 결과 공개:** 하지 않을 거라면 RQ2를 부록으로 내립니다.
9. **κ 산출 방식 명시:** 5점 척도에는 weighted κ나 Krippendorff's α가 표준입니다.

### P2 — 마무리 품질
10. P1 전체(COLIEE slice, extractor-treatment 변형) 실행 또는 범위 축소.
11. 보완할 관련 연구 후보: 시간 인식 RAG(TempRALM 등), 법률 인용 처리 분류 연구.
    추가 전에 반드시 실존 여부를 검증합니다.
12. 비용·연산량(LLM 호출 수, 토큰, GPU 시간) 보고. ARR Responsible NLP checklist 항목입니다.

---

## 4. 저자 확인이 필요한 사실관계 (임의로 정하지 않음)

1. **Instance-level 예측 보관 여부:** 보관했다면 P0-1을 바로 계산할 수 있습니다. 보관하지 않았다면
   재실행해야 하고, 이전 원고처럼 "not retained"라고 명시해야 합니다.
2. **부록에 복원한 수치:** 이전 원고(2026-10 초)의 값입니다. 현재 본문 수치와 겹치는 부분은 모두
   일치했지만, 최종 실험 로그와 다시 대조해 주세요.
3. **데이터셋 범위:** 이전 원고의 검색어와 연도별 표는 copyright/DMCA/trade secret/other 중심입니다.
   현재 본문은 privacy·publicity·product-liability 포함을 주장합니다. 실제 수집 기준을 확인해 주세요.
4. **Product archetype 5종의 명칭:** 이전 원고(API distribution, multimodal scraping 포함)와
   test 틀 파일(deployment/product liability, privacy/publicity 포함)이 서로 다릅니다.
5. **수치의 개연성:** "약 980개 고유 분쟁"과 "고유 피고 43명"의 조합이 타당한지 확인해 주세요.
   리뷰어가 데이터 규모를 의심할 수 있으니 분쟁·피고 분포 표를 부록에 추가하는 것을 권장합니다.
6. **B1 순환성:** B1은 pre-labeler와 거의 같은 규칙입니다. 그런데 "Full" 열에는 pre-label 847건이
   포함되어, B1이 자기 출력과 비교되는 셈입니다. 해석에 주의하고, 필요하면 "Full" 열을 부록으로 옮기세요.
7. **실험 시점:** 이전 원고는 "primary evaluation runs: June 2025", 현재 원고는
   "December 2025 이후 실행"이라고 적고 있습니다. 데이터가 2025년 12월까지 포함되므로 현재 서술이 맞다면 그대로 두면 됩니다.

---

## 5. 2차 점검 (2026-10-18, 같은 날 재요청)

**수치 내부 일관성 검산.** 본문과 부록의 모든 P/R/F1 값을 조화평균으로 다시 계산했고, 전부 반올림 범위 안에서 일치했습니다(표 1, 5, 6, 7, keyword heuristic). 함께 확인한 값은 다음과 같습니다.
- P2 집계: 129/156 = 0.83, 129/162 = 0.80, 누락 33/162 = 20.4%, 오작동 7/156 = 4.5%. 관계별 TP 45 + 37 + 47 = 129, 예측 52 + 45 + 59 = 156.
- 마스킹 비율에 따른 실효 누락률 31%, 41%, 46%.

**이번에 직접 수정한 항목**
- `w(·)`의 "cautionary"(0.75)가 무엇을 가리키는지 정의가 없었습니다. 엣지 분류에는 cautionary 관계가 없기 때문입니다. 저자 이전 원고의 정의("\textsc{Distinguishes}, 또는 interval을 닫지 않는 약한 부정 처리")를 §3.4에 복원했습니다.
- Ethics에 ARR 체크리스트 항목을 보강했습니다.
  - 공개 기록에 당사자·변호인 이름이 포함되고, 그 외 개인정보는 수집하지 않는다는 점(이전 원고 문장).
  - 연구용이며 자동 법률 판단용이 아니라는 용도 제한(이전 원고 문장).
  - 오남용·과의존 위험 문단(신규 서술, 결과 주장 없음).

**추가로 확인이 필요한 항목**
1. PLRE 라벨 κ = 0.71을 몇 쌍, 몇 명의 주석자로 산출했는지 본문에 없습니다.
2. §2의 controller 행동(Search/Analyze/Summarize/Map/Verify/Report)과 §3.3의 4개 에이전트(Planner/Retriever/Analyzer/Reporter)가 어떻게 대응하는지 설명이 없습니다. 리뷰어가 같은 루프의 두 가지 서술로 혼동할 수 있습니다.
3. 부록 하이퍼파라미터의 "Mapping threshold 0.72 (bi-encoder)"는 본문 PLRE 절차(검증셋 threshold)에서 어디에 쓰이는지 언급되지 않습니다.

예상 심사 결과는 바뀌지 않습니다. §3 P0 실험(bootstrap CI, non-distractor subset, 날짜 필터 baseline, Table 4 이상치 설명) 없이는 Borderline / Weak Reject로 예상합니다.

---

## 6. 3차 점검 (2026-10-18)

미해결 항목을 저자의 이전 원고(`paper_old/`, 커밋 `128228c`)에서 다시 찾아 확인했습니다.

**이번에 해결한 항목**
- **§4-6 B1 순환성:** 이전 원고에 저자가 직접 쓴 설명이 있었습니다. B1은 additive 점수만 쓰고, retained pre-label은 composite bonus를 썼기 때문에 B1이 자기 출력과 비교되지 않는다는 것입니다. 이 문장을 Limitations에 복원하고, Table 3의 Full 열은 규모 참고용이라고 명시했습니다. 질문 자체는 해결되었고, Full 열을 부록으로 옮길지는 선택 사항입니다.
- **PLRE 카드 출처:** "legal-research annotators가 공개 제품 문서와 소장(complaint) 주장으로부터 고정 가이드라인에 따라 작성"이라는 이전 원고 문장을 §3.5에 복원했습니다. 리뷰어가 흔히 묻는 "라벨 입력은 누가 무엇으로 만들었나"에 대한 답입니다.

**검증으로 확인한 사실**
- 이전 원고의 "Azure OpenAI가 2026-02-27에 `gpt-4o-2024-08-06`을 retire"는 **사실과 다릅니다.** 2026-02-27은 초기 공지의 "그 이전에는 retire하지 않음(no earlier than)" 날짜였습니다. 최신 Microsoft Foundry 일정에서는 Deprecated 상태이고, retire 예정일은 2027-04-14입니다. 따라서 이 문장을 되살리면 안 되고, 현재 서술("hosted snapshot은 retire될 수 있다")을 유지합니다.

**여전히 저자 확인이 필요한 항목** (이전 원고에서도 찾지 못함)
1. PLRE κ = 0.71의 산출 표본(쌍 수, 주석자 수).
2. Controller 행동 6개와 에이전트 4개의 대응 관계.
3. 부록 "Mapping threshold 0.72 (bi-encoder)"가 PLRE 절차의 어디에 쓰이는지.
4. §4의 1–5, 7번 (예측값 보관 여부, 부록 수치 대조, 데이터셋 범위, archetype 명칭, 980 분쟁/43 피고, 실험 시점).

예상 심사 결과는 그대로입니다. §3 P0 실험 없이는 Borderline / Weak Reject로 예상합니다.

---

## 7. 4차 점검 (2026-10-18): 과장 표현 정리

원고 변경이 없어서, 이번에는 신뢰구간 없는 점추정이 뒷받침하지 못하는 강한 표현을 전수 검색했습니다. 검색어는 confirm, systematically, demonstrate, significant, robust, establish, "not explained", "the component that" 등입니다. 4곳을 근거 수준에 맞게 고쳤습니다.

| 위치 | 이전 | 수정 |
|---|---|---|
| RQ3 | "Flat retrieval **systematically** promotes … closed authorities" | "Without the gate, retrieval admits more … closed authorities" (근거는 집계 stale 비율 하나뿐) |
| RQ4 | "the gate **is the component that** improves PLRE" | "in this ablation, the PLRE gain comes with the gate" |
| Discussion | "gains are **not explained by** extra test-time compute" | "suggests that extra compute alone does not explain the gain (compute-matched B5 on PLRE remains to be run)" |
| Conclusion | 이득을 단정적으로 서술 | 점추정임을 밝히고, CI·non-distractor·날짜 필터 비교가 다음 단계라고 명시 |

남은 TODO와 확인 항목은 §3, §4, §6과 같습니다.

---

## 8. 5차 점검 (2026-10-19): 관련 연구 보강

원고 변경이 없어서, 이번에는 리뷰어가 "가장 가까운 선행 연구가 빠졌다"고 지적할 만한 부분을 봤습니다. Related Work의 시간 관련 문단에 시간 인식 RAG 방법이 없었습니다. 실존과 서지 정보를 확인한 2편을 추가했습니다.
- Gade & Jetcheva (2024), "It's About Time: Incorporating Temporality in Retrieval Augmented Language Models" (TempRALM). arXiv 2401.13222에서 제목·저자·날짜를 확인했습니다.
- Qian et al. (2024), "TimeR$^4$: Time-aware Retrieval-Augmented LLMs for Temporal KGQA". EMNLP 2024, pp. 6942–6952. ACL Anthology 공식 BibTeX으로 확인했습니다.

추가한 서술은 "이 방법들도 시간을 사실·문서·질의의 속성으로 다룬다"는 한 문장입니다. 본 논문이 내세우는 차별점(이후 판결이 이전 판례의 효력을 바꾸는 supersession)과 대비시키는 역할입니다. 인용은 50편에서 52편이 되었고, 본문은 여전히 8쪽 안에 들어갑니다.

---

## 9. 투고처 확정: ACL 2027 (ARR 경유) — 2026-10-19

**공식 CFP에서 확인한 사항** (2027.aclweb.org/calls/main)
- ARR 제출 마감은 **2027-01-04 23:59 AoE**입니다. ARR 2027 1월 사이클이 마지막 기회이고, commitment 마감은 아직 미정입니다.
- 학회는 2027-08-17~22 일본 교토에서 열립니다(본 학회 8/20–22).
- 분량은 long 8쪽이며, 채택 후 camera-ready에서 9쪽까지 늘릴 수 있습니다. Limitations 섹션은 필수이고 부록은 허용됩니다. 심사는 이중맹검입니다.
- Responsible NLP Research Checklist, ACL 윤리·공개 정책, ACL AI writing assistance 정책이 적용됩니다.

**이번에 반영한 것**
- **제목 변경:** "VIGIL: Validity-Gated Retrieval for Product–Litigation Risk Entailment"에서 **"VIGIL: Validity-Interval Gating of Legal Precedent for Product–Litigation Risk Entailment"**로 바꿨습니다. 이유는 두 가지입니다.
  - 본문의 약어 풀이(Validity-Interval Gating in Litigation)와 맞춥니다.
  - 핵심 기제(validity interval)와 대상(legal precedent)을 제목에 드러냅니다.
- **스타일 파일:** `acl.sty`와 `acl_natbib.bst`가 공식 저장소(acl-org/acl-style-files) 최신본과 바이트 단위로 같음을 확인했습니다.
- **main.tex 머리 주석:** 투고처를 ACL 2027 (ARR)로 명시했습니다.

**제출 절차상 TODO (원고 밖)**
1. ARR 제출 폼에서 Responsible NLP Checklist를 작성합니다. 해당 섹션 번호를 기재하는데, 참고 위치는 Limitations, Ethics, §4.2(주석자), 부록 G(하이퍼파라미터·시드; 부록 A 신설 후 문자 변경)입니다. 연산량(compute) 항목은 원고에 없으므로 §3 P2-12를 먼저 처리해야 합니다.
2. AI 사용 공개는 Ethics "Use of AI assistants"에 이미 있습니다. ACL 정책에 맞는지 최종 확인합니다.
3. ARR sustainable reviewing 정책(2026년 10월부터 적용)에 따라 저자 중 심사 의무를 질 사람을 지정합니다.
4. commitment 시점에는 저자 목록을 바꿀 수 없으므로, 제출 전에 저자 목록을 확정합니다.
5. 채택되면 발표자 등록이 필수입니다(조기 등록 마감까지 등록하지 않으면 채택이 취소될 수 있음).
6. supplementary(코드·데이터 zip)는 익명화한 상태로 준비합니다. 개인 GitHub 링크와 저자명이 들어가면 안 됩니다.

**일정 권장:** §3 P0 실험(bootstrap CI, non-distractor subset, 날짜 필터 baseline, Table 4 이상치 설명)을 **2026년 12월 중순까지** 끝내야 결과를 본문에 반영하고 다시 점검할 시간이 남습니다. camera-ready의 추가 1쪽은 채택 후에만 쓸 수 있으므로, 제출본은 8쪽 안에 P0 결과를 넣어야 합니다. 현재 8쪽 하단에 약 0.4쪽의 여유가 있습니다.

---

## 10. 서사 집중 재구성 (2026-10-20, 저자 선택 반영)

리뷰 예상 약점 W7("시스템 논문인지 과제·방법 논문인지 모호")에 대해 저자가 **RQ1·RQ2 부록 이동**을 선택해, 그대로 반영했습니다.

- **본문 RQ를 3개로 재편했습니다. 모두 유효성 게이트 중심입니다.**
  - RQ1: PLRE (구 RQ4)
  - RQ2: 게이트 ablation과 edge 오류 전파 (구 RQ3)
  - RQ3: 증거 커버리지 위험 통제 (구 RQ5)
- **부록 A "Severity Triage and Report Quality"를 신설했습니다.** 구 RQ1(severity, n=82)과 구 RQ2(보고서 평가, n=15), B1–B5 정의, backbone 비교를 수치 변경 없이 옮겼습니다.
- **초록:** n=82 severity 문장을 삭제했습니다(183 → 164단어).
- **§2, Discussion, Limitations:** 새 RQ 번호와 부록 A를 가리키도록 교차참조를 고쳤습니다.
- **분량 변화:** 본문이 8쪽 초반이 아니라 **7쪽 오른쪽 단에서 끝납니다.** 8쪽 제한까지 **약 1쪽**이 남아, P0 실험 결과(CI 열, non-distractor 표, 날짜 필터 행)를 제출본에 넣을 수 있습니다.
- 표 축소 없음, 정의되지 않은 참조 0건, `??` 0건, bibtex 경고 0건입니다.

이로써 §3의 P1 "서사 집중" 항목을 완료했습니다. 남은 핵심은 §3 P0 실험입니다.

---

## 11. 기여 목록 정리와 사후 검증 비교 명시 (2026-10-20)

- **W6 반영(저자 선택):** 기여를 4개에서 3개로 줄였습니다. 남은 기여는 (1) treatment layer와 유효성 게이트, (2) PLRE 벤치마크, (3) VIGIL-Dataset과 SCOTUS testbed입니다.
  - goal-conditioned 에이전트 루프는 "게이트를 담는 시스템 구성요소"로 낮췄습니다. 그 근거(게이트 없이는 PLRE를 개선하지 않음, 증거 누락 위험 보장은 교환가능성 가정에서만 성립하고 시간 분할에서는 깨짐)를 서론에 명시했습니다.
- **W5 명시:** 사후 인용 필터링(생성 후 같은 유효기간으로 인용을 걸러내고 재생성)을 PLRE에서 비교하지 않았다는 점을 Limitations에 적었습니다. "생성 전에 거르는 것"의 이점이 측정되지 않았다는 점도 함께 적었고, Future work에도 추가했습니다.
- **새 TODO (P1):** 사후 필터링 baseline 실험. 이미 보유한 유효기간과 생성 출력만으로 구현할 수 있어, P0 실험과 함께 돌리기 좋습니다.
- **제목:** 게이트 중심 구성과 맞으므로 변경하지 않았습니다.

---

## 12. 제출 규약·표 폭·참고문헌 재점검 (2026-10-20)

재구성(부록 A 신설, 기여 조정, 참고문헌 3편 추가) 이후 최종 빌드로 다시 점검했습니다.

- **Desk reject 요소: 없음.**
  - 본문은 7쪽에서 끝나며, ACL 2027 long paper 제한은 8쪽입니다.
  - A4 용지이고, 1쪽부터 줄 번호가 찍혀 있습니다.
  - PDF 메타데이터의 Title·Author가 비어 있습니다.
  - 익명성을 해치는 흔적, 여백·간격을 조작한 흔적, 작성 중 표식(TODO 등)이 없습니다.
  - 초록은 164단어입니다.
  - Type 3 폰트와 임베드되지 않은 폰트가 없습니다.
  - 정의되지 않은 참조, `??`, 중복 label이 모두 0건입니다.
- **표·그림 폭:** Overfull 0건입니다. `adjustbox`를 제거한 원래 크기로도 0건이라, 모든 표가 축소 없이 열 폭 안에 들어갑니다. 본문과 부록에 그림은 없습니다.
- **참고문헌: 인용 52편 = bib 52편.** 빠진 항목도, 인용되지 않은 항목도 없습니다.
  - Crossref로 26편이 일치했습니다. 나머지는 원 출처(arXiv, ACL Anthology, NeurIPS·ICLR·PMLR·JMLR, 출판사, govinfo)로 확인한 결과를 유지합니다(§5–§8).
  - **수정:** `gade2024tempralm`은 arXiv 프리프린트로 적혀 있었지만, 실제로는 **2025 IEEE CAI, pp. 75–82에 출판**되었습니다(저자 3인: Gade, Jetcheva, Trivedi; DOI 10.1109/CAI64502.2025.00019). 출판본으로 바꾸고 키를 `gade2025tempralm`으로 변경했습니다.
  - Robertson & Zaragoza(2009)는 Crossref 기록만 페이지가 다르며, 출판사 기준 3(4):333–389가 맞습니다.

---

## 13. Responsible NLP 체크리스트 대응: 모델·연산·소프트웨어 (2026-10-23)

ARR 체크리스트의 실험 항목(모델 크기, 연산 규모, 소프트웨어)에 답할 원고 내용이 없었습니다. 저자 이전 원고의 "Models, compute, and software" 문단을 부록 G(하이퍼파라미터·모델)에 복원했습니다.
- 담긴 내용: GPT-4o snapshot과 온도, 임베딩 모델, Llama-3.1-70B(70B 파라미터)와 bge-large, RECAP으로 미세조정한 LegalBERT, 사례당 평균 2.4회 반복(최대 5회), 5회 실행, 패키지 버전 고정.
- 이전 원고의 "primary evaluation runs: June 2025"는 넣지 않았습니다. 데이터가 2025년 12월까지 포함된다는 현재 서술과 충돌하기 때문입니다(§4-7 확인 필요).
- **여전히 빠진 것 (저자 확인 필요):** 총 연산량(API 호출 수 또는 토큰 수, Llama 실행의 GPU 종류와 시간). 체크리스트 C1에 기재해야 하며, 원고 어디에도 근거 수치가 없어 만들지 않았습니다.

---

## 14. ARR Responsible NLP Checklist 대응표 (2026-10-23)

`paper/ARR_CHECKLIST.md`를 만들었습니다. 공식 질문 A1–E1마다 답(Yes/No), 근거 섹션, 제출 폼에 붙여 넣을 영문 사유 초안을 정리했습니다.
- ARR은 근거나 사유를 체계적으로 빠뜨린 제출물을 desk reject합니다. 이 대응표가 그 위험을 막습니다.
- 원고에 근거가 없는 5개 항목은 `[AUTHORS: …]`로 비워 두었습니다: C1 총 연산량, B2 CAP·CONAN 이용 조건, D5 주석자 특성, C4 패키지 버전, C3 신뢰구간.
- **정정:** 부록 A 신설 후 하이퍼파라미터·모델 부록의 문자가 F에서 **G**로 바뀌었습니다. §9와 §13의 "부록 F" 표기를 바로잡았습니다.

---

## 15. P0 실험 툴킷 정비 (2026-10-23)

저장소 이력의 재실험 툴킷을 `experiments/plre_reexperiment/`로 복원하고 점검했습니다. 결함을 고치고 빠진 분석을 추가했습니다. **결과 수치는 만들지 않았습니다.** 실제 372쌍과 API 키로 실행해야 결과가 나옵니다.

**원본의 중대한 결함 (그대로 돌렸다면 리뷰 대응이 오히려 약해졌을 것)**
1. `vigil_no_gate`가 실제로는 ungated가 아니었습니다. passage에 `validity=closed`를 보여 주고 "closed는 근거로 쓰지 말라"고 지시해서, gate 효과가 과소 추정됐을 것입니다.
2. stale 인용이 LLM의 자기 보고(`stale_cited`)였습니다. 논문 정의와 맞지 않습니다. 이제 인용한 doc_id를 데이터의 `closed` 상태와 대조해 측정합니다.
3. B5가 인용 문서를 반환하지 않아 stale을 측정할 수 없었습니다.

**추가한 것**
- `gate_only` 조건: Table 4의 "− treatment weighting"에 해당합니다.
- `posthoc_filter` 조건: W5의 사후 검증 baseline입니다.
- F1과 stale 차이 모두에 대해, 전체·non-distractor 각각 paired bootstrap CI를 계산합니다.
- 모의 LLM으로 돌리는 오프라인 테스트 10개를 추가했고, 모두 통과합니다. 모의 LLM으로 전체 파이프라인 smoke run도 정상 동작을 확인했습니다.

**결과를 논문에 넣을 때**
- 이 하네스는 쌍당 LLM 1회 호출이라 논문의 VIGIL Full과 같은 시스템이 아닙니다. 기존 표를 덮어쓰지 말고, 모든 조건을 같은 하네스에서 다시 돌린 별도 통제 실험(새 표 1개)으로 보고해야 합니다. 본문 여유가 약 1쪽이므로 들어갑니다.
- P0-4(Table 4 경로 분해)는 실제 VIGIL 파이프라인의 로그가 있어야 합니다. 필요한 로그 항목은 `experiments/plre_reexperiment/README.md`에 정리했습니다.

---

## 16. W6·W9 반영: 루프 형식화를 부록으로 (2026-10-25, 저자 선택)

- **W6:** §2.1에는 goal 술어 정의와 controller 설명만 남겼습니다. 커버리지 손실 $L_\tau$, Observation 1과 그 해설, 구 RQ3(증거 누락 위험 통제, 랜덤 vs 시간 분할 결과)는 **부록 F로 옮겼습니다.** 수치는 바꾸지 않았습니다.
  - 본문 RQ는 2개(PLRE, 게이트 ablation·오류 전파)이고, 모두 게이트에 관한 질문입니다.
  - §2, §5 첫머리, 서론의 교차참조를 부록 F로 바꿨습니다.
  - §5.1 평가 지표 목록에서 omission risk를 뺐습니다.
- **W9:** 초록에서 에이전트 루프 문장을 삭제했습니다(164 → 150단어).
- **분량:** 본문이 7쪽 왼쪽 단에서 끝나, 8쪽 제한까지 **약 1.5쪽**이 남습니다. P0 통제 실험 표와 서술이 충분히 들어갑니다.
- **재점검:** desk reject 요소, 표 폭(원래 크기 기준 0건), 참고문헌(52 = 52, Crossref 결과가 직전 검증과 동일) 모두 이상 없습니다. 부록 문자(A–H)가 바뀌지 않아 `ARR_CHECKLIST.md`의 참조도 그대로 유효합니다.

---

## 17. 오류 분석 스크립트 추가 (2026-10-31)

리뷰 약점 W6(오류 분석과 정성적 사례가 없음)에 대비해 `experiments/plre_reexperiment/scripts/error_analysis.py`를 추가했습니다. P0 실행 결과에서 다음 쌍을 뽑아 CSV와 Markdown으로 정리합니다.
- 게이트 유무로 결론이 갈린 쌍(`gate_fixed`, `gate_broke`)
- 게이트가 있어도 틀린 쌍(`gated_fp`, `gated_fn`)

`run_all.sh`의 마지막 단계로 자동 실행됩니다. 테스트 3개를 추가했고, 전체 테스트 13개가 모두 통과합니다.
- 분류는 예측과 인용 문서만으로 한 기계적 분류입니다. 법률적 오류 유형(추출 누락, narrowing 오판, 제품–이론 대응 실패)은 `manual_label`에 사람이 기입해야 합니다.
- **결과 수치는 만들지 않았습니다.** 본문에 넣을 사례 1개와 유형별 비율은 실제 실행과 주석 후에 작성합니다.

예상 판정과 남은 필수 TODO는 그대로입니다(§3 P0). 제목은 게이트 중심 원고와 맞으므로 변경하지 않습니다.

---

## 18. Table 4 가중치 이상치를 본문에 명시 (2026-12-03)

RQ2를 다시 읽어 직접 고칠 수 있는 문제 두 가지를 찾아 고쳤습니다.
- **미설명 수치:** Eq. (3)은 효력이 끝난 판례를 `w(·)`와 상관없이 지시함수로 제거합니다. 그런데 `w(·)`만 빼도 stale 인용이 4.1% → 7.8%로 늘어납니다. 이것이 수식만으로는 설명되지 않는다는 점과, 문서가 문맥에 들어온 경로를 분해하지 않았다는 점을 RQ2와 Limitations("Unexplained weighting effect")에 명시했습니다. 설명은 지어내지 않았습니다.
- **과한 문장:** "이 열화가 논문의 주된 방법론적 결과"를 "점추정으로 보고한 주된 방법론적 근거"로 낮췄습니다.

남은 TODO는 §3과 동일합니다. P0 4번(Table 4 경로 분해)이 이 이상치의 실제 해법이며, 실제 파이프라인 로그가 필요합니다.

---

## 19. 최종 제출 전 재점검: 제출 규약·표 폭·분량·참고문헌 (2026-12-04)

**Desk reject 요소: 없음** (최종 빌드 기준)
- 분량: 본문(Conclusion까지)이 **7쪽**에서 끝납니다. ACL 2027 long 제한은 8쪽입니다. Limitations(필수)는 7쪽, Ethical Considerations는 8쪽, References는 9쪽부터, 부록이 그 뒤에 옵니다. 전체 16쪽입니다.
- 서식: A4, `[review]` 모드로 줄 번호가 있고 익명 저자입니다. PDF Title·Author 메타데이터가 비어 있습니다. Type 3 폰트 0건입니다.
- 익명성: 저자명, 개인 GitHub 링크, 감사의 글, 자기 인용 표현("our previous work")이 없습니다.
- 여백·간격 조작(`\vspace{-}`, `baselinestretch` 등)이 없습니다. 표 내부의 `\tabcolsep` 조정만 있습니다.
- 정의되지 않은 참조, `??`, bibtex 경고가 모두 0건입니다.

**표·그림 폭:** 표 15개 모두 열 폭(`table*` 1개는 페이지 폭) 안에 들어갑니다.
- `adjustbox`를 모두 제거한 원래 크기로 빌드해도 Overfull이 0건이므로, 축소 없이 들어갑니다.
- 그림(이미지·TikZ)은 없습니다.

**참고문헌(52편):** 모두 실존을 확인했습니다. 확인 경로는 Crossref, OpenAlex, arXiv, CEUR-WS입니다. 수정한 항목은 다음과 같습니다.
- `gao2023retrieval`: arXiv 최신판(v5) 저자 목록에는 Qianyu Guo가 없어 삭제했습니다. v2–v4에는 있었습니다.
- `holzenberger2020sara`: CEUR Workshop Proceedings Vol-2645, pp. 31–38을 추가했습니다.
- `shinn2023reflexion` pp. 8634–8652, `geifman2017selective` pp. 4878–4887, `guha2023legalbench` NeurIPS 36 pp. 44123–44279를 추가했습니다.
- 소송 3건(Getty 1:23-cv-00135 D. Del., NYT 1:23-cv-11195 S.D.N.Y., Kadrey 3:23-cv-03417 N.D. Cal.)의 사건번호와 법원은 맞습니다. 다만 CourtListener가 자동 접근을 막아(403) docket URL ID는 자동 확인하지 못했습니다. 제출 전에 브라우저로 두 링크를 한 번 열어 확인해 주세요.

**Reject 방지를 위해 남은 필수 항목 (직접 수행 불가: 실제 데이터·API 실행 필요)**
- §3의 P0 실험은 여전히 미실행입니다(bootstrap CI, non-distractor subset, 날짜 필터 baseline, Table 4 경로 분해). 본문에 약 1.5쪽 여유가 있어 결과를 넣을 수 있습니다.
- `ARR_CHECKLIST.md`의 `[AUTHORS: …]` 5개 항목은 제출 폼 작성 전에 저자가 채워야 합니다.
- 수치를 만들어 넣는 것은 연구윤리상 하지 않았습니다.

---

## 20. ACL 2027 최종 리뷰어 관점 점검 (2026-12-04)

**투고처:** ACL 2027 (ARR 2027년 1월 사이클, 마감 2027-01-04 AoE).

**제목: 변경하지 않음.** 현재 제목 "VIGIL: Validity-Interval Gating of Legal Precedent for Product–Litigation Risk Entailment"는 다음 세 가지와 모두 맞습니다.
- 게이트 중심으로 재편한 본문(RQ1 PLRE, RQ2 게이트 ablation)
- 기여 1번(treatment layer와 유효성 게이트)
- 초록의 약어 풀이

바꿀 근거가 없습니다.

**예상 판정: Borderline / Weak Reject (Soundness 2.5–3, Excitement 3), 변동 없음.** 원고 수정만으로는 올릴 수 없고, 아래 P0 실험 결과가 들어가야 Borderline Accept 이상을 기대할 수 있습니다.

### 이번에 직접 수정한 항목

| 위치 | 문제 (리뷰어 지적 예상) | 수정 |
|---|---|---|
| Discussion | "citator 보정 후 flip은 3.8%뿐이므로 추출 layer가 이미 상용 citator를 따라간다"는 과한 해석입니다. 3.8%는 372쌍 중 약 14건입니다. F1 0.72→0.78 차이를 P/R과 양성 비율 28.4%로 역산하면 결정 약 13건 차이라, 둘이 **같은 규모**입니다. | "P2는 엣지 품질을 검증할 뿐, downstream에서 citator와 대체 가능함을 보이지는 않는다"로 바꿨습니다. |
| Discussion | "날짜 필터를 **의도적으로** 평가하지 않았다"는 문장은 가장 싼 baseline을 피했다는 인상을 줍니다. | "아직 평가하지 않았고, 실증 비교가 필요하다(Limitations)"로 바꿨습니다. |
| RQ1 | 0.72 vs 0.73(0.01 차이, 점추정)을 근거로 "loop가 stale 판례를 강화할 수 있다"고 추론했습니다. | 이 순서는 해석하지 않으며, 이득은 게이트가 있을 때만 나타난다고만 썼습니다. |
| 초록 | "1,247 cases"라고 썼지만, §4는 이 수가 분쟁이 아니라 docket 수라고 정의합니다. | "dockets"로 고쳤습니다. |
| §2 | R\*가 goal 술어를 "반드시 만족한다"고 썼지만, 실제로는 T_max에서 미충족 조건을 반환하고 멈춥니다. | "술어로 검사하며, 미충족 조건은 사람에게 넘긴다"로 고쳤습니다. |
| §3.2 | "hybrid가 가장 좋았다"는 문장에 수치가 없었습니다. | 부록 수치(Recall@10 0.84 / 0.81 / 0.79)와 부록 참조를 넣었습니다. |
| §3.5 vs §5.1 | PLRE 분할의 층화 기준이 서로 달랐습니다(§3.5는 연도·소송유형, §5.1은 archetype·연도). | §3.5는 §5.1을 가리키게 했습니다. 실제 기준은 아래 저자 확인 1번에서 확인해 주세요. |
| Related Work | Chain-of-thought(Wei et al.)를 "agent framework"로 묶어 인용했습니다. | CoT와 agent framework를 구분해 서술했습니다. |
| 부록 표(edge 오류 전파) | Gold 행의 실효 누락률이 "0%"로 적혀 있었지만, gold로 바꾼 것은 600개 span뿐이라 그래프 전체 누락률은 0이 아닙니다. | "—"로 바꾸고 각주로 이유를 밝혔습니다. |
| Ethics: AI 사용 공개 | 저장소 이력에 따르면 AI가 문장 다듬기 외에 구성 재편과 참고문헌 점검도 했습니다. ACL AI writing 정책에 따라 공개 범위를 실제와 맞췄습니다. | "edit, restructure, polish, check bibliographic entries; 저자가 모든 변경을 검토하고 책임진다"로 고쳤습니다. **저자가 실제 사용 범위와 맞는지 확인해 주세요.** |

빌드 결과:
- 본문은 7쪽에서 끝나며, 8쪽까지 약 1.5쪽 여유가 있습니다. 전체는 16쪽입니다.
- Overfull, 미정의 참조, bibtex 경고가 모두 0건입니다.
- 초록은 약 150단어입니다.

### Accept를 위한 필수 TODO (우선순위별)

**P0: 없으면 reject 가능성이 높음 (실험 필요, `experiments/plre_reexperiment/`)**
1. **Paired bootstrap 95% CI:** Table 3·4 비교(372쌍, F1과 stale %)에 넣고, 초록·결론의 "point estimates" 문구를 CI로 바꿉니다.
2. **Non-distractor subset F1:** 19.7% stale distractor를 뺀 쌍에서 gate vs no-gate를 비교합니다(순환성 반론 대응).
3. **PLRE 날짜 필터 baseline:** 이번 수정으로 Discussion이 "아직 평가하지 않음"을 명시하므로 반드시 채워야 합니다.
4. **Table 4 가중치 이상치 경로 분해:** chaining 경로인지, 추출기가 놓친 closure인지 나눠야 합니다. 실제 파이프라인 로그가 필요합니다.

**P1: 점수를 크게 올림**
5. PLRE에서 B5(iteration-matched self-refinement)와 사후 인용 필터링(post-hoc filter) baseline을 실행합니다.
6. Dispute-blocked 재분할과 leave-one-archetype-out 평가를 합니다.
7. 오류 분석: `error_analysis.py` 결과를 주석해 본문에 사례 1개와 유형별 비율을 넣습니다.
8. P2 flip 3.8%(약 14쌍)의 방향을 분해합니다(정답→오답인지, 오답→정답인지). 이번 Discussion 수정으로 리뷰어가 물을 가능성이 커졌습니다.

**P2: 제출 전 마무리 (저자 정보 필요, 원고에 근거 없음)**
9. PLRE κ = 0.71의 산출 표본(쌍 수, 주석자 수)을 밝힙니다.
10. Controller 행동 6개(Search…Report)와 에이전트 4개의 대응을 한 문장으로 적습니다.
11. 부록의 "Mapping threshold 0.72 (bi-encoder)"가 어디에 쓰이는지 적거나 삭제합니다.
12. 총 연산량(API 호출·토큰, GPU 시간)을 채웁니다. ARR 체크리스트 C1에 해당합니다.
13. `ARR_CHECKLIST.md`의 `[AUTHORS: …]` 5개 항목을 채웁니다.

### 저자 확인 필요 (임의로 정하지 않음)
1. PLRE 분할의 실제 층화 기준(archetype·연도 vs 연도·소송유형)
2. 데이터셋 범위: privacy·publicity·product-liability 포함 여부(§4-3)
3. AI 사용 공개 문구가 실제 사용 범위와 맞는지
4. §4의 1, 2, 4, 5번 (예측값 보관 여부, 부록 수치 대조, archetype 명칭, 980 분쟁·43 피고)

수치는 새로 만들지 않았습니다. 이번 수정은 서술 정합성, 과장 완화, 표기 정정, 인용 정정뿐입니다.

---

## 21. 최종 제출 전 보강: 보충 자료 약속 점검과 익명 zip 도구 (2026-12-13)

12월 4일 점검 이후 원고가 바뀌지 않아, 형식·표 폭·쪽수·참고문헌 점검은 재확인만 했습니다(이상 없음). 이번에는 원고가 약속한 **보충 자료**를 점검했습니다.

- **원고에서 직접 고친 것:** 사전 라벨러 점수표를 저자 이전 원고에서 복원해 부록 A(Table 5)에 넣었습니다. B1 baseline이 "점수표에서 composite 보너스를 뺀 것"으로 정의되는데 표가 논문에 없어 재현할 수 없었고, §4.2는 이를 supplementary에 위임하고 있었습니다. 본문은 7쪽에서 끝납니다.
- **참고문헌 재검증:** 사용자가 12월 4일에 고친 항목을 원 출처로 확인했습니다. `gao2023retrieval`의 저자 목록에서 Qianyu Guo를 뺀 것이 맞고(arXiv 현재판), 제가 이전에 넣은 목록이 틀렸습니다. `shinn2023reflexion`과 `guha2023legalbench` 쪽수는 NeurIPS 프로시딩과 일치합니다.
- **새 도구:** `experiments/make_supplementary.sh`는 평가 harness를 익명 zip으로 만들고, 저자 정보 유출을 검사하며, 하나라도 나오면 zip을 만들지 않습니다.
- **대조표:** `SUPPLEMENTARY_CHECKLIST.md`. 원고가 약속한 자료 중 저장소에 있는 것은 평가 스크립트(1번)뿐이고(점수표는 이번에 본문으로 복원), 데이터셋·지침·split 파일·SCOTUS testbed·P2 crosswalk 등(2–8번)은 저자만 준비할 수 있습니다.

**제출 전 반드시 해야 할 일(저자):** (1) 위 2–8번 자료 준비 또는 원고에서 해당 약속 삭제, (2) `ANON_PATTERNS`를 넣어 익명 zip 생성, (3) ARR 체크리스트 `[AUTHORS: …]` 5개 항목 작성, (4) P0 실험(§3).

---

## 22. 보충 자료 약속 줄이기 (2026-12-14, 저자 선택)

§21의 대조표에서 저자가 "약속 줄이기"를 선택해, 원고가 제출 시점에 확인할 수 없는 약속을 낮췄습니다. 수치와 결과는 바꾸지 않았습니다.

- **현재형으로 유지:** 평가 스크립트(보충 자료로 제공), 사전 라벨러 점수표(부록 A).
- **"공개 예정(upon publication)"으로 변경:** 데이터셋, 라벨 출처, 주석 지침, split 파일·seed, 방어자 빈도표, SCOTUS testbed, P2 crosswalk. 초록, 서론, §4.1–4.2, Ethics, Limitations, 부록 C·H의 해당 문장 17곳을 고쳤습니다(삭제·정정 포함).
- **삭제:** §3.1의 "센싱 파이프라인이 supplementary material에 문서화되어 있다"는 문장(문서가 없음).
- **정정:** 부록 G의 "공개 코드의 의존성 파일에 패키지 버전 고정"을 "보충 평가 스크립트의 의존성 파일에 요구사항 나열"로 바꿨습니다(실제로 고정이 아니라 `>=` 범위이므로).
- `ARR_CHECKLIST.md`(D1, C4, B4)와 `SUPPLEMENTARY_CHECKLIST.md`를 같은 표현으로 맞췄습니다.

**저자 확인:** "공개 예정"도 약속입니다. 공개하지 않을 항목이 있으면 해당 문장을 지우십시오(특히 Ethics의 CC-BY-4.0 배포 문장과 초록의 데이터셋 문장). 본문은 7쪽에서 끝납니다.

---

## 23. 본문 전체 재정독: 인용 정확성·AI 사용 공개·미정의 지표 (2026-12-14)

본문을 처음부터 리뷰어 관점으로 다시 읽어, 실험 없이 고칠 수 있는 정확성 문제 3건을 고쳤고, 저자만 답할 수 있는 문제 1건을 찾았습니다. 수치는 바꾸지 않았습니다.

**고친 것**
1. **Related Work, 지식 충돌 문단:** "지식 충돌 연구가 생성기가 *효력 상실했지만 익숙한* 근거를 선호함을 보인다"고 썼는데, 인용한 세 논문 중 어느 것도 그렇게 말하지 않습니다. 초록으로 확인해 실제 결과로 바꿨습니다.
   - Longpre et al.: 문맥이 기억과 모순될 때 **기억에 과의존**.
   - Xie et al.: 일관된 증거에는 **수용적이나 확증 편향**.
   - Chen et al.: 검색된 **문서들끼리 모순**되어도 모델의 확신이 거의 변하지 않음. 본 논문의 상황(한 코퍼스 안에서 효력만 다른 두 문서)과 가장 가깝습니다. 이를 "같은 코퍼스 안의 충돌"이라는 본 논문의 문제 설정과 연결했습니다.
2. **Related Work, temporal IR 문장:** Dhingra et al.은 텍스트와 타임스탬프를 함께 모델링하는 시간 인식 언어모델이지, 문서 시간을 검색 순위 신호로 쓰는 연구가 아닙니다. 문장을 나눴습니다.
3. **§3.4:** "효력 상실 판례가 문맥에 나타날 수 있다"는 문장에 경로(precedent chaining)를 명시해, RQ2의 잔여 stale 설명과 일치시켰습니다.
4. **Ethics, AI 사용 공개:** 이번 작업에서 AI 코딩 도구가 보충 자료로 제공될 평가 스크립트를 복원·수정·확장했습니다. 기존 공개는 P1 파일럿 코드만 말했으므로 실제 범위로 고쳤고, 이 스크립트가 아직 논문 데이터로 실행된 적이 없고 논문의 어떤 결과도 여기서 나오지 않았음을 명시했습니다.

**저자 확인 필요 (가장 중요) — 해결됨, 2026-12-14**
- **"stale-citation rate"의 분모가 정의되어 있지 않습니다.** → 저자가 **인용 단위**(전체 인용 중 stale 인용의 비율)라고 답해, §5.1, Table 4 캡션, 부록 D 캡션에 정의를 넣었습니다. 툴킷의 `stale_cite`가 논문 지표에 해당하고 `stale_pair`는 보조 지표입니다(툴킷 README에 명시). 아래는 원래 질문입니다: 초록, Table 4, 결론에 나오는 헤드라인 지표(12.7% → 4.1%)인데, 본문은 "효력 상실 판례에 대한 인용"이라고만 쓰고 무엇에 대한 비율인지 말하지 않습니다. 가능한 정의는 (a) 전체 인용 중 stale 인용의 비율, (b) 결정(쌍) 중 stale 인용을 하나라도 포함한 비율입니다. 둘은 값이 크게 다를 수 있습니다. 어느 쪽인지 알려주시면 Table 4 캡션과 §5.3에 한 줄로 넣겠습니다. `experiments/` 툴킷은 두 가지를 모두 출력합니다(`stale_pair`, `stale_cite`).
- AI 사용 공개의 새 문장은 "스크립트를 아직 논문 데이터로 실행하지 않았다"고 말합니다. P0 실험을 실행하신 뒤에는 이 문장을 그에 맞게 고쳐야 합니다.

**변동 없는 것:** 예상 판정은 P0 실험 전까지 Borderline / Weak Reject입니다(§3 참조).

---

## 24. 372쌍 소실 공개와 100쌍 소규모 평가셋 구축 (2026-12-15)

작성자 확인: **원래 held-out 372쌍과 쌍 단위 예측값이 HDD 고장으로 소실**되었습니다. 복구되지 않았습니다.
따라서 이전 표의 점추정은 "그때 계산한 값"이며, 이 릴리스만으로 다시 계산할 수 없습니다.
이 사실을 원고에 숨기지 않고 밝히고, 통제 재실험용 100쌍 셋을 새로 만들어 함께 넣었습니다.

**원고에 반영한 곳 (모두 익명 유지, 새 수치 없음)**
- `005-abstract.tex`: 결과 문장 뒤에 소실과 100쌍 대체 셋을 한 문장으로 명시.
- `040-dataset.tex`: 새 절 `The Held-Out PLRE File and Its Replacement`(§4.3, `sec:plre_recovery`)를 신설. 소실 범위(테스트 파일 + 예측값 + 파생 코퍼스), 표 수치의 지위, 100쌍 구성(20×5, 30% 양성, distractor 20쌍, 49개 판례), 라벨이 **저자 제안**이라는 점, 이 버전에는 그 셋의 결과가 없다는 점을 적었습니다.
- `050-experiments.tex`: split 문단 뒤에 held-out 파일 소실과 통제 실험 셋의 라벨 상태를 2문장으로 명시.
- `090-limitations.tex`: `Recoverability of the held-out set` 문단 신설. CI(향후 과제)가 이 파일 복구 또는 재구축을 전제한다는 점까지 적었습니다.
- `100-conclusion.tex`: 마지막에 한 문장.

**새 데이터·도구 (`experiments/plre_reexperiment/`)**
- `data/plre_test_100.jsonl` — 100쌍. `plre_00001`~`plre_00100`, archetype별 20쌍, 제안 라벨 30 YES / 70 NO, `is_stale_distractor` 20쌍.
  모든 행에 `suggested_gold`, `label_status: "proposed"`, `proposal_rationale`이 있습니다. `gold`는 하네스가 바로 돌 수 있도록 제안값으로 채워 두었습니다.
- `data/authorities_2020_2025.csv` — 인용된 49개 판례·명령의 registry(법원, docket, 결정일, 효력 상태, closed/narrowed 근거, 확인 출처).
- `data/label_review_sheet.{csv,xlsx,md}` — 라벨 확인 시트. xlsx는 헤더 고정, 열 폭, 줄바꿈, `suggested_gold`·`is_stale_distractor` 색 구분, 빈 `confirmed_gold`/`reviewer_notes` 열.
- `scripts/build_plre_100.py`(생성), `scripts/validate_plre_100.py`(검증), `scripts/apply_label_review.py`(확인값 반영).
- `tests/test_plre_100.py` — 8개 테스트 추가. 전체 21개 통과.
- `data/README_DATA.md`, `data/SCHEMA.md`, `data/FIELD_DICTIONARY.csv`, `README.md`에 새 필드와 설계 이유를 문서화했습니다.

**설계상 알아 둘 점 (리뷰어가 물을 수 있음)**
1. **stale distractor는 "closed" 판례를 1순위로 둔 쌍입니다.** `closed`는 파기·취소·같은 사건의 후속 명령으로 대체·해당 쟁점에서 더 이상 인용되지 않는 경우로 정의했고, 문서마다 뒤집은 근거를 registry에 적었습니다.
2. **privacy/publicity에는 distractor가 0쌍입니다.** 이 분야에서 날짜까지 확인된 파기·취소 결정을 넣지 못했습니다. archetype별 non-distractor 분석에서 이 비대칭을 밝혀야 합니다.
3. **쿼리 날짜 이후 결정이 일부 passage에 섞여 있습니다.** 코퍼스가 고정이고 쿼리 날짜가 과거이기 때문입니다. 그런 passage는 `treatment_note`로 표시하고 1순위로 두지 않았습니다. 날짜 필터 baseline이 의미를 가지려면 필요합니다.
4. **passage text는 판결문 전문이 아니라 필자가 쓴 1~2문장 요약입니다.** 사건명·법원·docket·결정일은 실제 값이며 registry의 `verification` 열에 확인 경로를 적었습니다. 논문에 인용할 docket은 제출 전에 한 번 더 열어 확인해 주십시오(CourtListener 자동 접근 차단 이력).
5. **라벨은 제안입니다.** `label_status`가 `proposed`인 동안 이 셋의 결과는 gold-label 결과가 아닙니다. *(당시 상태입니다. 2026-12-15 저자가 100개를 모두 확인해 100/100 확정했습니다 — §25.)*

**저자(또는 도구)가 해야 할 남은 일**
1. `label_review_sheet.xlsx`로 100개 라벨 확인 → `python scripts/apply_label_review.py --review data/label_review_sheet.csv`. *(완료: §25에서 100/100 확정.)*
2. `OPENAI_API_KEY`(또는 Azure) 설정 후 `./run_all.sh ../data/plre_test_100.jsonl` 실행. 이 환경에는 키가 없어 실행하지 않았습니다.
3. `pdflatex`가 없어 `main.pdf`를 다시 빌드하지 못했습니다. 원고는 7쪽에서 끝나며 약 1.3쪽 여유가 있으므로 새 §4.3과 문단이 들어갑니다. 빌드 후 Overfull·미정의 참조·`??`를 다시 확인해 주십시오.
4. 새 §4.3의 문장 중 "49 cited authorities"는 `authorities_2020_2025.csv` 행 수와 같습니다. 셋을 고치면 이 수와 초록의 표현을 함께 갱신하십시오.
5. `ARR_CHECKLIST.md`의 C3(통계)와 B6(분할) 비고에 이 소실·대체 사실을 반영했습니다. 제출 폼의 재현성 항목에도 같은 취지를 적으십시오.

**예상 판정:** 변동 없음(Borderline / Weak Reject). 소실 공개는 정직성에는 도움이 되지만, 리뷰어가 "핵심 수치를 재현할 수 없다"고 볼 위험이 커집니다. 100쌍 셋으로 P0 실험(CI, non-distractor, 날짜 필터, post-hoc filter)을 실제로 돌려 별도 통제 실험 표로 넣는 것이 유일한 만회 경로입니다.

---

## 25. 100쌍 라벨 확정: 저자 검토 100/100 반영 (2026-12-15)

저자가 `label_review_sheet.xlsx`의 `labels` 시트를 채워 돌려주었습니다.
100행 모두 `confirmed_gold`(YES 30 / NO 70)와 `label_status: confirmed`가 채워졌고, `reviewer_notes` 29행이 붙었습니다.
**제안 라벨과 다른 라벨로 바뀐 행은 0건**입니다. 즉 저자는 제안 100개를 그대로 승인했고, 메모로 근거를 남겼습니다.

메모 29건의 성격
- stale distractor 20쌍 전부(20건): 1순위 passage가 closed/superseded이며 rationale이 이를 올바로 배제했다는 확인.
- 상위 passage가 narrowed인 8건: 좁혀졌지만 제안 라벨을 여전히 지지한다는 확인.
- 상위 passage가 cautionary인 1건(plre_00069): 제안 rationale이 유효하다는 확인.

**셋의 지위가 바뀐 점:** 라벨은 "제안 / 확인 대기"가 아니라 **저자 검토·확정(100/100)** 입니다.
다만 라벨을 매긴 사람이 저자이고 독립 주석자가 아니므로, 논문에서는 계속 **소규모·단일 검토자(single-reviewer) 결과**로만 서술하고 gold-label 결과라고 쓰지 않습니다.

**반영한 파일 (`experiments/plre_reexperiment/`)**
- `data/label_review_sheet.{csv,xlsx,md}` — 저자가 채운 확정본으로 다시 썼습니다. xlsx readme 시트 문구도 확정 상태로 갱신(검토일 2026-12-15, 메모 29행, 변경 0건).
- `data/plre_test_100.confirmed.jsonl` — `apply_label_review.py`로 생성. `label_status: "confirmed"` 100행, `gold` = 확정 라벨, `suggested_gold`는 감사 추적용으로 유지.
- `data/plre_test_100.jsonl` — **검토 전 제안 상태 그대로** 둡니다. 두 파일의 관계를 `README_DATA.md`·`SCHEMA.md`에 표로 적었습니다.
- `data/label_review_meta.json` — 검토 출처(검토일, 되돌려받은 워크북 파일명, 확정 100·변경 0·메모 29).
- `.gitignore` — `data/plre_*.jsonl` 규칙에 `!data/plre_test_100.confirmed.jsonl` 예외를 추가해 확정본이 커밋되게 했습니다(브리프의 `data/.gitignore`는 실제로 `experiments/plre_reexperiment/.gitignore`입니다).
- `scripts/export_label_review.py` (신규) — 채워 돌려받은 워크북을 검증(헤더·pair_id·confirmed_gold 값·dataset과의 일치)한 뒤 시트 3종을 확정 상태로 다시 씁니다.
- `scripts/build_plre_100.py` — 시트 writer가 `review=`를 받아 확정 상태를 그릴 수 있게 했고, `main()`은 기존 `label_review_sheet.csv`·`label_review_meta.json`을 읽어 리빌드해도 검토 결과를 지우지 않습니다(리빌드 결과가 커밋본과 동일함을 확인).
- `scripts/validate_plre_100.py` — 파일명이 `*.confirmed.jsonl`이면 확정 모드로 검사(`label_status == "confirmed"`, `confirmed_gold` 존재·`gold`와 일치). 제안본은 기존 규칙 그대로.
- `tests/test_plre_100.py` — 3개 추가(확정본 검증 통과, 100행 전부 confirmed, 시트와 JSONL의 라벨 일치·메모 29건). **전체 24개 통과.**

**원고 반영 (새 수치 없음, 익명 유지)**
- `005-abstract.tex`, `100-conclusion.tex`: "author-proposed labels" → "author-reviewed, confirmed labels".
- `040-dataset.tex` §4.3: 라벨 문단을 제안/미확인 서술에서 검토·확정(100/100, 메모 29행) 서술로 바꾸고, 검토 전 제안본도 함께 공개해 감사 가능하게 했다는 점을 적었습니다.
- `050-experiments.tex`: "author-proposed and awaiting confirmation" → "author-reviewed and confirmed (100/100), 실험은 아직 미실행"으로 정확히 구분.
- `090-limitations.tex`: "author-proposed rather than independently adjudicated" → "reviewed by their authors and confirmed (100/100) rather than independently adjudicated", 결과는 small·single-reviewer로 보고.
- `ARR_CHECKLIST.md` C3·B6 사유 초안의 같은 표현도 갱신.

**검증 결과:** `validate_plre_100.py`(제안본·확정본 모두) OK, `pytest -q` 24 passed. LLM 실험(`run_all.sh`)은 API 키가 없어 여전히 미실행이며, 이번 변경으로 새 수치를 만들지 않았습니다. `pdflatex`도 없어 `main.pdf`는 다시 빌드하지 않았습니다(이전 커밋들도 .tex만 갱신).

**남은 일**
1. `OPENAI_API_KEY` 설정 후 `./run_all.sh ../data/plre_test_100.confirmed.jsonl` (이제 확정본으로 실행).
2. 서버에 `pdflatex`가 있는 환경에서 빌드해 Overfull·미정의 참조·`??` 확인.
3. 논문에 이 셋의 결과를 넣을 때는 "author-reviewed, single-reviewer, 100 pairs"로 명시하고 기존 372쌍 표와 합치지 말 것.

**예상 판정:** 변동 없음(Borderline / Weak Reject). 라벨 확정은 "라벨이 미확인"이라는 지적을 없애지만, 단일 검토자·100쌍이라는 규모 한계와 핵심 수치 재현 불가는 그대로 남습니다. 통제 실험을 실제로 돌려 별도 표로 넣는 것이 여전히 유일한 만회 경로입니다.

---

## 26. 통제 재실험 실제 실행: seed 0, 100쌍 6개 조건 (2026-12-16)

`data/plre_test_100.confirmed.jsonl`(저자 검토 확정 100/100)로 단일 호출 하네스 통제 실험을 **실제로 실행**했습니다.
모델 `openai/gpt-4o-2024-08-06`, temperature 0.2, seed 0, 조건당 100쌍 1회 호출, paired bootstrap 10,000회.
**기존 372쌍 표(Table 1·2)의 값은 그대로 두었습니다.** 이 실험은 별도 절·표로만 보고합니다.

### 실행한 것
1. `run_plre_infer.py`: `vigil_full`, `gate_only`, `vigil_no_gate`, `date_filter`, `posthoc_filter` (각 100쌍)
2. `run_b5_plre.py`: `b5` 3회 반복(100쌍 × 3 = 300호출)
3. `compute_metrics.py --seed 0 --n-boot 10000` → `outputs/metrics_seed0.txt`
4. `error_analysis.py --seed 0` → `outputs/error_analysis_seed0.{md,csv}`
5. 총 801호출(초기 기재 901호출은 산술 오류이며 §27에서 정정), 프롬프트 281,202 토큰 / 완성 41,636 토큰, OpenRouter 청구 약 $1.11.

### 결과 (전체 100쌍, seed 0)
| 조건 | P | R | F1 | stale_cite | stale_pair |
|---|---|---|---|---|---|
| vigil_full | 0.690 | 0.967 | 0.806 | 0.000 | 0.000 |
| gate_only | 0.811 | 1.000 | **0.896** | 0.000 | 0.000 |
| vigil_no_gate | 0.750 | 1.000 | 0.857 | 0.009 | 0.010 |
| date_filter | 0.769 | 1.000 | 0.870 | 0.008 | 0.010 |
| posthoc_filter | 0.769 | 1.000 | 0.870 | 0.000 | 0.000 |
| b5 | 0.811 | 1.000 | **0.896** | 0.014 | 0.020 |

- paired bootstrap 95% CI (vigil_full 기준): vs gate_only −0.090 [−0.174, −0.023] (0 제외), vs no_gate −0.052 [−0.127, +0.012] (0 포함), vs b5 −0.090 [−0.164, −0.032], vs date_filter −0.064 [−0.136, −0.003], vs posthoc −0.064 [−0.136, −0.005].
- non-distractor 80쌍: vigil_full 0.842, gate_only 0.906, no_gate 0.857, b5 0.889, date_filter/posthoc 0.873. vigil_full − gate_only = −0.064 [−0.136, −0.014].
- 오류 분석: gate_fixed 2(그중 distractor 1), gate_broke 6(4), both_wrong 8(1), gated_fp 13(4), gated_fn 1(1). posthoc 1쌍 재생성. unknown_cited: no_gate 2, posthoc 2.

### 해석 (원고에 그대로 반영한 결론)
- **닫힌 판례 제거(gate_only)는 가설을 지지합니다**: F1 0.857→0.896, 인용 단위 stale 0.9%→0%, 100호출.
- **유효성 라벨을 보여 주는 vigil_full은 F1이 가장 낮습니다**(0.806). 70개 NO 중 13개를 YES로 오판(그중 distractor 4쌍). narrowed/cautionary 라벨이 "노출 있음" 쪽으로 미는 효과로 보이나, 단일 seed·단일 하네스라 원인 분리 불가.
- **B5는 gate_only와 동일 F1(0.896)이지만 3배 호출(300)** + stale 1.4%. 즉 이 하네스에서 gate의 이점은 정확도가 아니라 효율과 stale 제거입니다.
- 따라서 원고는 "gate는 검색 단계 필터로 지지, treatment weighting은 이 형태로 재현되지 않음"으로 정직하게 보고합니다.

### 원고 반영 파일
- `005-abstract.tex`: 통제 재실험 한 문장(0.86→0.90, 라벨 조건 0.81).
- `040-dataset.tex` §4.3: "이 버전은 결과 없음" → §5.4로 연결.
- `050-experiments.tex`: §5.4 `Controlled Single-Call Re-Run on the 100-Pair Set`(`sec:controlled`) 신설 + Table 3(`tab:controlled`) + 해석 3문단. §5.1의 "미실행" 문장 수정.
- `090-limitations.tex`: Statistical uncertainty(CI는 통제 실험만), Baselines not evaluated(B5·날짜·post-hoc은 100쌍에서 실행), Recoverability, 신설 문단 "The controlled re-run does not reproduce the F1 gain", Future work 갱신.
- `100-conclusion.tex`: "결과 없음" → 통제 실험 요약.
- `085-ethics.tex`: AI 보조 스크립트가 이제 논문 데이터로 실행되었음을 공개(다른 표 수치는 여전히 이 스크립트에서 나오지 않음).
- `110-appendix.tex`: App. I `Controlled Single-Call Re-Run: Full Results`(`app:controlled`) — non-distractor 표, 오류 bucket 표, unknown_cited·비용.

### 남은 일
1. **`pdflatex` 미설치**로 `main.pdf` 재빌드 못 함. 빌드 후 Overfull·미정의 참조(`tab:controlled`, `sec:controlled`, `app:controlled`)·`??` 확인 필요.
2. seed 추가 실행(예산 약 $2.9 남음, seed 1~4는 약 $2.2) — 5 seed mean±std는 CI가 아니므로 필수는 아님.
3. `error_analysis_seed0.csv`의 `manual_label` 열은 비어 있음(법률 오류 유형 수동 분류 미실시).
4. 독립 주석자 라벨 확보(현재 단일 검토자).
5. `label_review_sheet` 등 데이터 파일은 변경 없음.

**예상 판정:** 변동 없음(Borderline / Weak Reject). 통제 실험은 "실행 없음" 지적을 없애고 CI를 제공하지만, 결과가 논문 헤드라인과 반대 방향(vigil_full 최하위)이라 weighting 주장은 약해집니다. 다만 gate 자체(F1 +0.04, stale 0%, 1/3 호출)는 이 셋에서 재현됩니다.

---

## 27. ARR 체크리스트 5개 항목 실측 검증·정비 (2026-12-16)

사용자 요청으로 `paper/ARR_CHECKLIST.md`의 B2·B4·C1·C4·D5를 저장소 산출물과 공식 출처로 다시 대조했습니다.

### 정정한 사실 오류
- **C1 호출 수 901 → 801.** `experiments/plre_reexperiment/outputs/preds_*_seed0.jsonl`의 호출별 usage를 합산했습니다: 4개 추론 조건 각 100회 + `posthoc_filter` 100회 + 재생성 1회 + B5 `history` 3회×100 = **801회**. 토큰 합계는 비-B5 입력 154,038 / 출력 15,676, B5 입력 127,164 / 출력 25,960으로 **281,202 / 41,636**이며 원고·App. I와 정확히 일치합니다. 901은 6개 조건×100에 B5 300을 겹쳐 센 산술 오류였습니다. `050-experiments.tex` §5.4와 `110-appendix.tex` App. I의 수치를 801로 고쳤습니다.
- **B6 비고의 라벨 상태.** 100쌍 대체 셋 라벨을 "저자 제안"으로 적고 있던 구 문장을 §25·§4.3의 현재 서술(저자 검토·확정 100/100)에 맞췄습니다.
- **섹션 목록.** 상단 부록 목록에 App. I(통제 재실험)를 추가했습니다.

### 항목별 확인 결과
- **C1 (연산량):** `outputs/metrics_seed0.txt`에는 토큰·비용·호출 수 필드가 없고, 위 `preds_*_seed0.jsonl`의 호출별 usage로 합계를 확인했습니다. 비용은 gpt-4o-2024-08-06 list price 기준 $1.119(약 $1.11~1.12)로 원고의 "about USD 1.11"과 같은 수준입니다(OpenRouter 청구 요약도 약 $1.11이나 청구 원장은 저장소에 없음). 저장소 전체(`paper/`, `experiments/`, `tool/*.zip`, 스크립트, README)에서 `Llama|70B|GPU|A100|H100|V100|vLLM|runtime|hours|cost|budget` 검색 결과 GPU 종류·시간·런타임 로그는 0건이며, Llama-3.1-70B는 "70B parameters"·`bge-large`·5회 실행 서술만 있습니다. 나머지 실험의 API 사용량과 Llama-3.1-70B GPU 시간은 **로그 미보존**으로 정리하고 C1 사유 초안도 "no usage or hardware logs are preserved in the released repository"로 바꿨습니다.
- **C4 (패키지):** 유일한 의존성 파일은 `experiments/plre_reexperiment/requirements.txt`(`openai>=1.40.0`, `numpy>=1.24.0`, `pytest>=7.0`)입니다. 통제 재실험 `.venv`의 `pip freeze`를 **`experiments/plre_reexperiment/requirements-lock.txt`**(Python 3.12.16; `openai==3.69.1`, `numpy==2.5.5`, `pytest==9.2.0` 및 이행 의존성 17개)로 커밋했습니다. `openpyxl 3.1.5`는 라벨 검토 워크북용으로 시스템 Python에만 있고 `.venv`·`requirements.txt`에는 없습니다. BM25·neural re-ranker·conformal calibration의 구현·패키지명·버전은 저장소에 없어(App. G에는 인용·서술만 있음) 추측하지 않고 "저장소에 기록 없음"으로 적었습니다. App. G 문장에 lock 파일 언급을 추가하고, `make_supplementary.sh`·`SUPPLEMENTARY_README_EN.md`가 lock 파일을 함께 익명 zip에 넣도록 했습니다.
- **B2 (이용 조건):** 공식 페이지에서 확인했습니다. `https://case.law/terms/`(2024-03-13 발효)는 Caselaw Data와 metadata를 **CC0 1.0 Public Domain Designation**으로 공개하고, 구속력 없는 Community Norms로 출처 표시와 개선물의 동일 조건 공유를 요청합니다. `lil.law.harvard.edu` 2024-03-26 공지는 기존 접근 제한 만료와 "fully released without restriction on access or use"를 확인합니다. Constitution Annotated는 2 U.S.C. §168에 따라 Library of Congress가 만드는 미 연방정부 저작물(2022년판, S. Doc. 117-12, GPO)로 17 U.S.C. §105상 미국 내 저작권 보호를 받지 않으며, `https://www.loc.gov/legal/understanding-copyright/`는 별도 표시가 없는 LOC U.S. Government works를 CC0 1.0 Universal로 제공한다고 밝힙니다. B2 초안을 공식 약관에 맞게 다시 쓰고 Ethics "Data governance"에 CAP·CONAN 이용 조건·재배포 범위 문장을 추가했습니다. 남은 확인은 실제 공개할 P1 산출물 목록이 초안의 "derived pilot artifacts"와 같은지 여부뿐입니다.
- **B4 (불쾌 콘텐츠):** `plre_test_100.confirmed.jsonl`은 공개 미국 판례·명령 49건을 다루는 필자 요약(비인용)이며, `label_review_sheet.csv`의 `reviewer_notes` 29건은 stale distractor 20·narrowed 8·cautionary 1에 대한 법적 효력 확인뿐이고 내용상 문제 제기는 없습니다. 저장소에 유해·불쾌 콘텐츠 필터 코드·로그는 없습니다. "주석자들이 문제 없음이라고 보고했다"는 미근거 문장을 "29개 검토 메모 중 내용 관련 문제 제기는 없다"는 사실 서술로 바꾸고, 공개 법원 기록에 민감·불쾌 표현이 있을 수 있다는 한계와 별도 필터 미적용을 Ethics "Data governance"에 함께 적었습니다. 비공개 원 파이프라인에서 별도 콘텐츠 심사를 했다면 저자 확인이 필요합니다.
- **D5 (주석자 정보):** Ethics "Annotators and raters"는 판정 3인·보고서 평가 2인이 기관 직원이며 참가자 정보가 기관 고용 상태 외에는 수집되지 않았음을 기술합니다. 따라서 "인구통계를 수집하지 않아 보고하지 않으며, 소규모 그룹이라 국가·경력 연수 등 특성이 식별로 이어질 수 있다"는 사유 초안으로 정비했습니다. 100쌍 대체 셋 라벨은 독립 주석자가 아니라 저자 단일 검토(§4.3·§5.4·Limitations의 "small, single-reviewer result")임을 구분해 적었고, 기관명·국명·저자명은 쓰지 않아 double-blind 익명성을 유지했습니다.

### 검증·남은 일
- `pytest -q` 24개 통과, `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl` OK.
- `pdflatex`가 없어 `main.pdf`는 다시 빌드하지 못했습니다. 이번 수정분(§5.4·App. G·App. I의 801 정정, Ethics의 B2·B4 문장)을 빌드에 반영하고 `??`·Overfull을 확인해야 합니다.
- C1의 나머지 실험 로그와 C4의 원 파이프라인 패키지 버전, B4의 비공개 파이프라인 콘텐츠 심사 여부는 저자만 확인할 수 있습니다.

---

## 28. 최종 품질 개선: 정합성·문체·보충자료 최종 검증 (2026-12-16)

내일 제출을 앞두고 `origin/main`(`20245bb`) 위에서 논문·부록·체크리스트·보충 README를 전면 재점검했습니다. 새 실험이나 API 호출은 하지 않았고, 모든 수치는 저장소 산출물(`outputs/metrics_seed0.txt`, `error_analysis_seed0.md`, `preds_*_seed0.jsonl`, `data/plre_test_100.confirmed.jsonl`, `authorities_2020_2025.csv`)과 원고 기존 값만 대조해 정리했습니다.

### 이번에 해결한 것 (원고)
- **372쌍 표와 100쌍 통제 실험의 관계 명시:** §4.3, §5.1, §5.2, Table 3·4·5 캡션, §5.4, Discussion, Limitations, Conclusion에서 372쌍 표는 소실 전 파이프라인 점추정이고 100쌍 통제 실험은 별도 셋·별도 단일 호출 하네스라 서로 대체하거나 비교하지 않는다고 일관되게 밝혔습니다. 100쌍 셋이 372쌍의 부분집합이 아님도 §5.4에 명시했습니다.
- **"gate as retrieval filter"와 "prompt-level validity labels" 구분:** 하네스의 `vigil_full`은 닫힌 판례를 제거하고 남은 판례에 유효성 라벨(open/narrowed/cautionary)을 프롬프트에 보여 주는 조건이며 Eq. (1)의 수치 가중 $w(\cdot)$와는 다릅니다. 이 점을 초록·서론·§5.4·Discussion·Limitations·결론에 같은 표현으로 명시하고, "treatment weighting이 재현되지 않았다"는 과한 표현을 "prompt-level validity-label condition(the harness's weighting stand-in); numeric weighting은 이 하네스에서 미검증"으로 정리했습니다.
- **날짜 필터·B5·post-hoc 정합성:** Discussion이 "날짜 필터는 평가하지 않았다"고 적고 있던 모순을 고쳐, 100쌍 통제 실험의 날짜 필터(0.870 F1, 0.8% stale), B5(0.896, 1.4%), gate only(0.896, 0.0%), no gate(0.857, 0.9%)를 §3.4·Discussion에 반영했습니다. 372쌍에서는 여전히 미실행임도 함께 적었습니다.
- **수치·서술 오류 수정:** (a) App. I의 비용을 list price 기준 about USD 1.12로 통일($1.119; 이전 "about USD 1.11"은 OpenRouter 청구 요약과 혼재). (b) App. I non-distractor 캡션의 "the two remaining ungated stale citations"를 실제 집계대로 no gate 1·date filter 1·B5 2(모두 distractor 쌍)로 정정. (c) App. I의 "The two archetypes without distractor pairs (privacy and publicity)"를 실제 1개 archetype(privacy / publicity)으로 정정. (d) App. I paired difference의 부호 기준(Full minus condition)을 명시. (e) App. I 오류 사례 목록에 실제 인용 판례(Harper & Row, iTutorGroup)를 반영. (f) §4.3의 오참조 §5.1 → §5.4(`sec:controlled`) 수정. (g) §4.3의 라벨 검토 서술을 실제 파일 구조(검토 메모는 `label_review_sheet.csv`에 29건, JSONL에는 proposed/confirmed/rationale)에 맞게 수정. (h) "unreviewed proposals remain published"를 "pre-review proposal file remains published"로 정정.
- **참고문헌·인용 정확성:** CaseHOLD(Zheng et al. 2021)를 "encoder"로 잘못 분류한 문장을 "encoders and benchmarks"로 고치고, "overruling detection as a classification task over case text"에 CaseHOLD를 인용하던 부분을 legal citation edge classification(Sadeghian et al. 2018)으로 바로잡았습니다. `\cite`/`\citep` 키 52개 = `references.bib` 52개, 미사용·누락 0건, 중복 key/title/DOI 0건, 필수 필드 누락 0건을 재확인했습니다(키 목록 변경 없음).
- **문체·표기:** "stale-cite"를 "stale-citation rate"로 통일, Table 3·4와 통제 실험의 지위를 문장에서도 구분, Limitations 절 제목을 내용과 맞게 "The controlled re-run reproduces the gate but not the label-carrying gain"으로 수정(근거: gate only는 재현되고 label 조건은 재현되지 않음), §5.4 캡션의 "identical pairs and passages"를 "the same pairs"로 하고 Table 5에 "Not the lost 372-pair set... numbers are not comparable" 명시, §5.4의 "a single chat completion"이 B5(3회)·post-hoc 재생성 예외를 포함하도록 조건 문장을 정리했습니다.
- **보충 자료:** `experiments/SUPPLEMENTARY_README_EN.md`를 실제 zip 구성에 맞게 수정(100쌍 확정본·제안본·검토 시트·49개 판례 registry 포함, 모델 예측·집계 결과 없음; 실행 예시 `./run_all.sh ../data/plre_test_100.confirmed.jsonl`). `run_all.sh` 기본 입력도 이 파일로 바꿈. `make_supplementary.sh`를 `ANON_PATTERNS`와 함께 실행해 36개 파일 익명 zip 생성, 텍스트 스캔 0건, `label_review_sheet.xlsx` docProps(`creator=openpyxl`) 식별 정보 없음을 확인.
- **체크리스트:** `ARR_CHECKLIST.md` 비용·Table 5 번호·최종 빌드 체크리스트 갱신, `SUPPLEMENTARY_CHECKLIST.md`에 100쌍 평가셋 포함 현황과 최종 검증 메모 추가.

### 검증 결과
- `pytest -q` (plre_reexperiment `.venv`): 24 passed.
- `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`: 100 rows validated, confirmed (30 YES / 70 NO, 20 distractors).
- 정적 LaTeX 점검: label 중복 0, 미정의 ref 0, `\cite`-`bib` 불일치 0, brace/env/`$` 불균형 0, 익명성 침해 문자열 0.
- `make_supplementary.sh`: 36 files → 익명 zip, identifying-string scan 0.

### 내일 제출 전 저자가 직접 할 최소 체크리스트
1. **PDF 빌드(완료, §29):** `pdflatex`로 `main.pdf`를 재빌드해 오류 0·Overfull 0·`??` 0·미정의 참조 0을 확인했습니다.
2. **분량·서식(완료, §29):** Conclusion이 8쪽에서 끝나며 Limitations는 결론 뒤 번호 없는 섹션으로 8쪽 오른단에서 시작해 9쪽으로 이어지고, Ethical Considerations 10쪽·References 11쪽·부록이 그 뒤를 잇습니다(총 19쪽).
3. **제출 폼·보충:** ARR 제출 폼의 C1 나머지 실험 로그는 저자 기록대로 적고, `ANON_PATTERNS`를 넣어 만든 익명 zip을 supplementary로 업로드한 뒤, Table 5(`Gate only`·`B5` bold 포함)와 초록의 수치를 눈으로 한 번 더 확인하십시오.

---

## 29. ACL/ARR 최종 감사·기여 프레이밍·재빌드 (2026-12-16)

`origin/main`(`495a116`) 위에서 ACL/ARR desk-reject 예방 점검, 기여·질적 서술 개선, 실제 `pdflatex` 재빌드를 수행했습니다. 새 실험이나 API 호출, 새 수치 생성은 없었습니다.

**발견·수정한 형식 결함**
- **Table 5 축소:** `table*`로 바꾼 뒤에도 `\begin{adjustbox}{max width=\columnwidth}`가 남아 있어 열 폭(218pt) 기준으로 70% 축소(6.3pt)되어 인쇄되고 있었습니다. `max width=\textwidth`로 고쳐 정상 크기(9pt)로 인쇄되게 했습니다. 나머지 18개 표는 모두 정상 크기(9pt)임을 PDF 글꼴 크기로 확인했습니다(작은 대문자 글리프 크기는 정상).
- **표·그림·수식·참조 무결성:** label 53개 중복 0, 미정의 `\ref`/`\eqref` 0, 인용 키 52 = `references.bib` 52(누락·미인용 0), `??` 0, Overfull 0, Type 3 폰트 0, `[review]` 옵션·줄번호·익명 제목 확인, PDF Author/Title 메타데이터 비어 있음.
- **금지 편법 없음:** `\vspace`·`\baselinestretch`·`\enlarge...`·`\resizebox`·`\fontsize` 없음. 표 안의 `\small`과 `\setlength{\tabcolsep}`만 사용.
- **섹션 순서:** Conclusion(8쪽) → Limitations(8쪽 오른단 시작·9쪽) → Ethical Considerations(10쪽) → References(11쪽) → Appendix. 본문은 8쪽 제한 안에서 끝나며 8쪽 아래에 약 10줄 여유가 있습니다.

**기여·질적 서술 개선**
- **초록:** 241 → 215단어로 압축하며 372쌍 파이프라인 결과(소실 전 점추정)와 100쌍 통제 재실험(닫힌 판례 제거가 이득, 프롬프트 라벨 조건은 비재현)을 함께 제시하고, 이 하네스에서 게이트가 검색 시점 필터로 작동한다는 해석을 명시했습니다.
- **서론 기여 목록:** 기여 1에 100쌍 통제 재실험의 결과(닫힌 판례 제거가 이득, 프롬프트 라벨 표시는 아님)를 포함하고, 기여 2에 372쌍 파이프라인(소실 전 점추정)과 별도의 100쌍 저자 검토 대체 셋을 명시했습니다. 말미 문단은 372쌍 소실로 인한 점추정 지위와 100쌍 셋이 부분집합이 아님을 분명히 했습니다.
- **법률 도메인 일반화 방어:** Limitations에 "미국 연방 판례로만 검증했고 다른 관할권·규제 코퍼스로의 전이는 미검증"이라고 명시하고, 서론의 기존 범위 한정 문장과 함께 읽히도록 했습니다.
- **모순 서술 수정:** RQ1의 "100-pair subset" 표현을 "non-distractor analysis on the separate 100-pair set"으로 바로잡고, Limitations의 "non-distractor subset 미보고" 서술을 372쌍 한정으로 명확히 했으며, Conclusion의 후속 과제 표현도 372쌍 한정으로 정리했습니다.
- **문장 다듬기:** 중복 문장·군더더기 약 70단어를 덜어내어 Table 5 정상화에도 본문이 8쪽에서 여유 있게 끝나게 했습니다(서론·§3.4·§4.1·§4.3·§5.1·§5.4·Discussion·Conclusion).

**검증 결과 (2026-12-16)**
- `pytest -q`: 24 passed.
- `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`: OK (100 rows, confirmed, 30 YES / 70 NO, 20 distractors, 49 authorities, 29 reviewer notes).
- `make_supplementary.sh` (`ANON_PATTERNS` 포함): 36 files, identifying-string scan 0건. `label_review_sheet.xlsx` docProps는 `creator=openpyxl`뿐.
- `pdflatex` 빌드(TinyTeX pdfTeX 1.40.29, 기존 `main.bbl` 사용): 19쪽, Conclusion 8쪽 종료, Limitations 8쪽 오른단~9쪽, Ethical Considerations 10쪽, References 11쪽, Overfull 0, 미정의 참조 0, `??` 0, Type 3 폰트 0. `main.pdf`를 같은 내용으로 재생성해 커밋했습니다. 남은 경고는 부록 표의 `[h]` float 배치 경고뿐입니다.

**남은 저자 확인 사항(변동 없음):** §28의 C1 나머지 실험 로그, C4 원 파이프라인 패키지, B4 비공개 파이프라인 콘텐츠 심사, 실제 제출 폼 작성·익명 zip 업로드.

---

## 30. 엄격한 ACL 리뷰어/AC 관점 재점검과 라벨-효과 분석 (2026-12-16 밤)

`origin/main`(`c0d9e6a`) 위에서 수행했습니다. 새 API 호출·새 수치 생성 없이, 저장소의 실제 산출물(`outputs/preds_*_seed0.jsonl`, `outputs/metrics_seed0.txt`, `outputs/error_analysis_seed0.*`, `data/plre_test_100.confirmed.jsonl`)만으로 분석했습니다. **372쌍 표(Table 3·4)의 수치는 한 글자도 바꾸지 않았습니다.**

### 30-1. 예상 판정

- **변동 없음: Borderline / Weak Reject.** (Soundness 2.5–3, Excitement 3)
- 이번 작업으로 좋아진 점: 재현 가능한 유일한 실험(100쌍)에서 **"왜 라벨 조건이 지는가"를 이제 측정으로 설명**합니다. 이전에는 "narrowed 라벨이 노출 쪽으로 민다고 보이나 원인 분리 불가"라는 추측이었습니다. 이제 같은 passage·같은 모델에서 라벨만 제거한 반사실(7/13쌍이 정답으로 바뀜)과 층화 표를 제시합니다. 리뷰어가 "저자들이 자기 결과를 설명하지 못한다"고 공격할 지점이 줄었습니다.
- 나빠지지 않은 점도 분명합니다: 핵심 표(372쌍) 재현 불가, 30 positive·1 seed, 저자 단일 검토 라벨은 그대로입니다. **이 세 가지가 남아 있는 한 Accept는 어렵습니다.**

### 30-2. 예상 거절 사유 TOP 5 (P0/P1/P2 진단)

| 순위 | 사유 | 근거(수치·문서) | 이번 조치 | 남은 주체 |
|---|---|---|---|---|
| **P0-1** | 핵심 정량 결과 재현 불가 | Table 3·4의 0.78/0.72, 12.7%→4.1%는 2025년 계산값. `plre_test.jsonl`·per-instance 예측 소실(§4.3). CI·유의성 없음 | 원고가 이미 명시. 이번에 "무엇을 대신할 수 있고 무엇은 못 하는가"를 Limitations 한 문단 + App. I.2 표로 고정 | **저자**: 372쌍 복구 또는 재구축 후 파이프라인 재실행(유일한 완전 해결) |
| **P0-2** | 유일하게 재현되는 실험에서 헤드라인 메커니즘이 반대 | Table 5: vigil_full 0.806 < gate_only 0.896. 게다가 gate_only vs no_gate 이득도 4교정/1파괴, exact McNemar p=0.38 | 프레이밍을 "retrieval-time removal은 지지, prompt-level label은 반대"로 고정하고, **비유의성을 Limitations·App. I.1에 명시**(리뷰어가 직접 계산해 지적하기 전에) | 저자(수용 여부 결정). 실험 추가는 5 seed·ID 셋 필요 |
| **P0-3** | 라벨 출처가 약함(양쪽 모두) | 100쌍: 저자 제안→저자 확인 100/100(§4.3). 372쌍: 주석자 작성이나 파일 소실로 감사 불가. κ=0.71은 산출 대상이 서술되지 않음 | Limitations에 "100쌍은 독립 adjudication이 없어 저자 기대를 따르는 편향을 배제할 수 없다"고 명시 | **저자**: 100쌍 중 30~50쌍을 외부/맹검 2인 재검토, 또는 κ 산출 근거 명시 |
| **P1-1** | 통계력·반복 부족 | 30 positive, seed 1, snapshot `gpt-4o-2024-08-06` 1종. 95% CI 폭 ≈0.1 | Limitations "Power"에 명시 | 저자(seed 1~4 추가 ≈$2.2, 예산 잔액 약 $2.9) |
| **P1-2** | 일반화 범위 | 미국 연방 판례 한정, archetype 5종, 상위 3 피고 41.3%, dispute-blocked 분할 미실시 | Limitations "Extractor quality, transfer, and raters"·"Split structure"에 기존 명시 | 저자(leave-one-archetype-out, dispute-blocked 재분할) |

P2(마무리): 오류 유형 수동 라벨(`manual_label`) 미기입, severity n=82, report rating n=15, P2 citator 비공개로 재현 불가, Llama 스택 baseline 미실행. 모두 기존 Limitations에 이미 적혀 있고 이번에 새로 생긴 문제는 아닙니다.

### 30-3. 이번에 즉시 해결한 것 — "라벨 노출이 왜 FP를 만드는가"를 측정으로 승화

핵심 착안: `vigil_full`과 `gate_only`는 **같은 passage를 같은 순서로, 같은 모델·같은 temperature·같은 seed**로 봅니다. 차이는 passage의 `validity=` 필드와 그 어휘를 설명하는 시스템 프롬프트뿐입니다. 따라서 두 조건의 차이는 **프롬프트 수준 라벨 표시 효과 그 자체**입니다.

측정 결과(신규, `outputs/label_effect_seed0.md`, 부록 I.1):

- **짝지은 결정**: 둘 다 YES 35, full만 YES 7, gate_only만 YES 2, 둘 다 NO 56. YES 비율 0.42 vs 0.37. exact McNemar **p=0.180**.
- **13개 FP의 비중복 분해**: **라벨 기인 7쌍**(같은 passage로 gate_only는 정답 NO) + **둘 다 오답 6쌍**(어떤 gated/ungated 조건도 NO를 못 냄). stale distractor는 7/1.
- **라벨 기인 7쌍 중 narrowed/cautionary가 문맥에 있는 쌍 4, open만 있는 쌍 3** → 손실은 "약한 라벨"에 국한되지 않습니다. 이전 원고 문장("narrowed/cautionary 라벨이 노출 쪽으로 민다")은 이 측정으로 **정정**했습니다.
- **층화 FP율**(70 부정 쌍): 약한 라벨 문맥 30쌍에서 7 vs 4(0.233 vs 0.133), open만 40쌍에서 6 vs 3(0.150 vs 0.075). **두 층 모두 +3**, 즉 가산적 YES 이동입니다.
- **FP 7쌍이 인용한 판례**: Warhol(open) 2쌍, Doe v. GitHub(narrowed) 1, Google Books(narrowed)+Harper & Row(open) 1, Mobley/iTutorGroup(open) 1, Mata/Park(open) 1, Rosenbach/Cothron(open) 1. 모두 **법적으로 정확하지만 이 제품에는 면책적인** 권위입니다.
- **해석(원고 반영)**: 유효성 라벨은 "그 권위가 아직 유효하다"를 말할 뿐 "그 이론을 지지한다"를 말하지 않습니다. 프롬프트가 narrowed를 *weaker support*라고 부르면 모델은 "지지가 약하게 존재한다"로 읽고, 사전 검증된(passages were vetted) 문구가 YES 문턱을 낮춥니다. 검색 시점 제거는 입력 자체를 바꾸므로 이 실패 모드가 없습니다. → **"gate at retrieval, don't annotate the prompt."**
- **정직성 보강**: 같은 이유로 gate_only vs no_gate 이득(0.857→0.896)도 **4교정/1파괴, McNemar p=0.38**임을 Limitations·App. I.1에 명시했습니다. 이 세트는 두 효과의 **방향**을 고정하고 **크기**는 주지 않습니다.

### 30-4. 원고·툴킷 변경 목록

- `paper/110-appendix.tex`: **App. I.1 신설** — 짝지은 결정 표, 13 FP 비중복 분해 표, 층화 FP율 표, 라벨 기인 7쌍 표, 해설, "이것으로 확립되는 것/안 되는 것". **App. I.2 신설** — 372쌍 vs 100쌍의 라벨·하네스·불확실성·재현성·답하는 질문 비교 표. Table 19(오류 분석) 캡션에 bucket 중복 사실과 I.1 안내 추가.
- `paper/090-limitations.tex`: **"What the 100-pair set can and cannot stand in for"** 신설(라벨 출처 차이, 3인 specialist vs 저자 검토, 하네스 차이, 통계력, 역할). "The controlled re-run reproduces the gate but not the label-carrying gain" 문단을 측정 기반으로 재작성(7/13, 4/3, McNemar, 남은 미분리 요인). "Statistical uncertainty"에 gate 대비 4교정/1파괴 p=0.38 추가.
- `paper/050-experiments.tex` §5.4: 라벨 조건 문단을 반사실 수치로 교체하고 "13개 중 7개는 라벨을 빼면 정답" 명시. 372쌍 반복 서술 2곳을 압축해 본문 8쪽 유지.
- `paper/070-discussion.tex`, `paper/100-conclusion.tex`: 같은 사실을 한 문장씩 반영.
- `paper/main.tex`: `multirow` 추가(App. I.1 표).
- `experiments/plre_reexperiment/scripts/analyze_label_effect.py` 신규: API 없이 preds+확정 라벨만으로 위 표 전부 재생성(반사실, 비중복 분해, 층화, McNemar, gate 대비 4/1).
- `experiments/plre_reexperiment/tests/test_label_effect.py` 신규: 논문에 인용한 수치(13·7·6·4·3, 29/13/1/57 vs 30/7/0/63, p=0.180, 30/40 층화, 4/1)를 고정. 파일이 바뀌면 테스트가 깨져 원고가 낡지 않게 했습니다.
- `scripts/run_all.sh`, `README.md`, `experiments/SUPPLEMENTARY_README_EN.md`: 새 스크립트를 실행 순서·문서에 반영.

### 30-5. 검증 결과 (2026-12-16)

- `pytest -q`: **31 passed**(기존 24 + 라벨-효과 7).
- `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`: OK(100행, confirmed, 30 YES/70 NO, distractor 20, 49 authorities, 29 notes).
- `make_supplementary.sh` (`ANON_PATTERNS` 포함): **38 files** → 익명 zip, 식별 문자열 0건(`label_review_sheet.xlsx`는 바이너리로 수동 확인: `creator=openpyxl`만).
- `pdflatex`(TinyTeX pdfTeX 1.40.29, 3 pass + bibtex): **21쪽**. 본문 **Conclusion이 8쪽 마지막 줄에서 종료**, Limitations 9쪽 시작, Ethical Considerations 11쪽, References 12쪽, 부록 이어짐. **Overfull 0, 미정의 참조 0, `??` 0, Type 3 폰트 0, 인용 키 52 = bib 52, PDF Author/Title 메타데이터 비어 있음, 익명성 침해 문자열 0**(`@` 13건은 전부 `Recall@10`).
- Table 5의 수치는 그대로(0.806/0.896/0.857/0.870/0.870/0.896), 새 표의 수치는 `outputs/label_effect_seed0.md`와 1:1 대응.

### 30-6. 저자 확인이 필요한 사실관계 (임의로 정하지 않음)

1. **κ = 0.71의 산출 대상**: §5.2의 `κ = 0.71`이 PLRE 쌍 라벨에 대한 3인 주석자 간 일치인지, 다른 대상인지. 원고는 이번에 "§5.2가 보고하는 κ"라고만 적었습니다(대상 단정 회피). 3인이 실제로 쌍 라벨을 만들었다면 그렇게, 아니라면 문장을 고쳐야 합니다.
2. **100쌍 예측 공개 여부(권장)**: `outputs/preds_*_seed0.jsonl`을 보충자료에 넣으면 리뷰어가 Table 5와 App. I.1을 **직접 재계산**할 수 있습니다(익명성 문제 없음). 다만 `.gitignore`의 `outputs/`, `make_supplementary.sh`의 prune 목록, §4.2의 보충자료 문장을 함께 바꿔야 하므로 **저자 결정 사항**으로 남겼습니다. 개인정보·비공개 자료는 포함되지 않습니다.
3. 남은 C1 실험 로그·C4 원 파이프라인 패키지·B4 비공개 파이프라인 콘텐츠 심사 여부는 §27·§29와 동일하게 저자만 확인할 수 있습니다.

### 30-7. 다음 한 걸음(효과 순)

1. 100쌍 예측 공개(1문장 + 설정 2곳 수정) — 재현성 지적을 가장 싸게 줄임.
2. 외부/맹검 2인으로 100쌍 중 30~50쌍 재검토 — P0-3의 유일한 실질 해결.
3. seed 1~4 추가(약 $2.2) — P1-1. 단 CI는 seed 간 분산이 아니라 쌍 단위라 효과는 제한적.
4. 372쌍 재구축·파이프라인 재실행 — P0-1의 완전 해결, 이번 리뷰 주기에는 불가.

## 31. seed 1 추가 실행과 예측·집계 보충자료 공개 (2026-12-16 밤)

§30-7의 1·3번(예측 공개, seed 추가)을 실행한 기록입니다. seed 2는 예산 때문에 돌리지 않았습니다.

### 31-1. 예산과 실행

- OpenRouter 관리 키(`is_provisioning_key: true`)로 임시 추론 키 **`vigil-extra-seeds`**(`limit: 2.2` USD)를 발급했습니다. 발급 직후 잔여 한도 2.2, 관리 키가 보는 워크스페이스 주간 예산은 5 USD 중 2.088 사용·2.912 잔여(`resets_at 2026-12-21`)였습니다. `semantos` 작업과 예산을 나누기 위해 키 단위 한도를 2.2로 고정했습니다.
- `PLRE_MODEL=openai/gpt-4o-2024-08-06`, `OPENAI_BASE_URL=https://openrouter.ai/api/v1`, `PLRE_SEEDS=1`, temperature 0.2. 키는 `/workspace` 밖 임시 env 파일로만 두었고 git에는 들어가지 않았습니다.
- seed 1 실청구 **$1.1002**(잔여 $1.0998) → 브리프가 정한 조건(잔여 $1.15 이상이면 seed 2)에 미달해 **seed 0, 1 2-seed로 마무리**했습니다.
- 실행 자체는 5개 조건 병렬 + B5 2분할로 끊어 돌렸습니다(이 작업 환경은 셸 호출이 끝나면 백그라운드 프로세스가 함께 종료되어, 파일 단위 재개 기능으로 이어 붙였습니다). 각 파일 100쌍·`pair_id` 중복 0·누락 0을 확인했습니다.

### 31-2. 결과 (전체 100쌍)

| 조건 | F1 seed 0 | F1 seed 1 | 평균±표준편차 | stale seed 0 / 1 |
|---|---|---|---|---|
| `vigil_full` | 0.806 | 0.784 | **0.795±0.011** | 0.0 / 0.0 |
| `gate_only` | 0.896 | 0.909 | **0.902±0.007** | 0.0 / 0.0 |
| `vigil_no_gate` | 0.857 | 0.845 | 0.851±0.006 | 0.9 / 0.0 |
| `date_filter` | 0.870 | 0.870 | 0.870±0.000 | 0.8 / 0.0 |
| `posthoc_filter` | 0.870 | 0.857 | 0.863±0.006 | 0.0 / 0.0 |
| `b5` | 0.896 | 0.882 | 0.889±0.007 | 1.4 / 1.4 |

- 순위는 바뀌지 않았습니다(gate_only 최강, `vigil_full` 최약). `vigil_full` − gate_only는 −0.090(seed 0) / −0.125(seed 1)로 두 seed의 표준편차(0.011/0.007)보다 큽니다.
- non-distractor 80쌍(seed 1): gate_only 0.906, no gate·date·post-hoc 0.857, `vigil_full` 0.814, B5 0.873 — 순위 유지.
- 라벨 효과 재현(seed 1): 짝지은 결정 **9:1**(seed 0은 7:2), exact McNemar **p=0.021**(seed 0 p=0.18). 15 FP 중 라벨 기인 9 + 둘 다 오답 6, 라벨 기인 9쌍 중 약한 라벨 문맥 5·open만 4. gate_only vs no_gate는 **5교정/0파괴**(p=0.06).
- 라벨 기인 9쌍 = seed 0의 7쌍 중 6쌍(`plre_00032`는 seed 1에서 두 조건 모두 NO) + `plre_00034`·`plre_00036`·`plre_00079`.
- 사용량: seed 0 = 801호출/281,202 prompt/41,636 completion, seed 1 = 800호출(post-hoc 재생성 0건)/281,237/41,909. 합계 1,601호출·645,984토큰·list price 약 $2.24.

### 31-3. 원고·보충자료 변경 목록

- `experiments/make_supplementary.sh`: `plre_reexperiment/outputs/`의 `preds_*.jsonl`·`metrics_seed*.txt`·`metrics_multiseed.txt`·`label_effect_seed*.{md,csv}`·`error_analysis_seed*.{md,csv}`를 `outputs/`로 스테이징(이전에는 prune 목록이 `outputs`를 통째로 지워 zip에 결과가 없었습니다). 모든 파일은 같은 식별 문자열 스캔을 받습니다.
- `experiments/plre_reexperiment/.gitignore`: `outputs/`를 계속 git 제외하되, zip에만 들어간다는 주석을 달았습니다.
- `experiments/SUPPLEMENTARY_README_EN.md`: "예측·집계 없음" 문장을 "두 seed의 예측과 집계 포함"으로 바꾸고, `outputs/` 파일 목록 표·seed 산포의 성격(CI 아님)·`multi_seed_summary.py`를 추가했습니다.
- `paper/040-dataset.tex` §4.2: 보충자료 문장에 "통제 재실험의 예측·집계 결과"를 추가.
- `paper/050-experiments.tex`: §5.1·§5.4의 "seed 0" 서술을 두 seed로, Table 5 캡션에 seed 1 안내, **"\paragraph{Second seed.}"** 신설(순위 재현과 2-seed 평균±표준편차), 마지막 비용 문장을 1,601호출·646k 토큰으로 정정.
- `paper/090-limitations.tex`: "one seed estimates no run-to-run variance" 2곳을 두 seed 기준으로 고치고, 라벨 효과 문단에 seed 1 재현(15 FP·9 라벨 기인·9:1·p=0.021)을 덧붙였습니다.
- `paper/060-related.tex`·`paper/070-discussion.tex`: 추가한 문단이 본문 8쪽을 넘기지 않도록 중복 서술 3곳을 줄였습니다(CourtListener/CAP 문장 압축, Discussion의 "independent checks" 문장 삭제(Limitations에 같은 수치), "372-pair figures are point estimates" 문장 축약). §5.4의 non-distractor 문장과 B5 호출 수 서술도 같은 이유로 압축해 App. I로 넘겼습니다.
- `paper/110-appendix.tex` App. I: 첫 문단(재실행), 비용 문단(두 seed 합계·실청구), **Table "controlled re-run at both seeds"** 신설, "\paragraph{What the second seed changes.}", App. I.1에 "\paragraph{The second seed on the same comparison}", `tab:scope`의 불확실성 행, `tab:label_pairs` 캡션.
- `paper/ARR_CHECKLIST.md`: C1 표·사유 초안·근거를 1,601호출/562,439·83,545토큰/$2.24로 갱신하고 seed 1·multi-seed 집계 근거를 추가.
- `paper/SUPPLEMENTARY_CHECKLIST.md`: "통제 재실험 모델 예측·집계 결과" 행 신설, 5차 검증 메모.
- `experiments/plre_reexperiment/scripts/multi_seed_summary.py` 신규 + `tests/test_multi_seed_summary.py`(4개) 신규, `tests/test_label_effect.py`에 seed 1 수치 고정 5개 추가.

### 31-4. 검증 결과

- `pytest -q`: **40 passed**(31 + multi-seed 4 + seed-1 라벨 효과 5).
- `validate_plre_100.py`: OK(100행, archetype 20×5, 30 YES/70 NO, distractor 20).
- `make_supplementary.sh` (`ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`): **61 files**, 식별 문자열 0건, 바이너리 수동 확인 대상은 `label_review_sheet.xlsx` 하나.
- `pdflatex`(3 pass + bibtex): **21쪽**. 본문 Conclusion 8쪽 종료(마지막 줄 “prompt-level form.”, Limitations 9쪽 시작), Overfull **0**, 미정의 참조·인용 0, `??` 0, PDF Author/Title 비어 있음, 익명성 침해 문자열 0(`@`는 전부 `Recall@10`).
- Table 5(seed 0)와 Table 4(372쌍) 수치는 변경하지 않았습니다.

### 31-5. 남은 것

- seed 2~4는 예산(약 $1.1/seed)과 세션 한도 때문에 돌리지 않았습니다. 2-seed 표준편차는 최대 0.011이라 순위 판단에는 충분하지만, "seed 5개"를 약속한 서술은 없습니다.
- §30-6의 나머지 저자 확인 항목(κ 산출 대상, C1 잔여 로그, B4 비공개 콘텐츠 심사)은 그대로입니다.

## 32. 제출 직전 정밀 점검: stale 서술 정밀화 + archetype 강건성 (2026-12-17)

`origin/main`(`03fc11b`) 위에서, 새 API 호출 없이 저장소 산출물(`outputs/preds_*_seed{0,1}.jsonl`, `data/plre_test_100.confirmed.jsonl`)만으로 점검했습니다. **Table 3·4·5의 수치는 바꾸지 않았습니다.**

### 32-1. 발견하고 고친 것 — stale-citation 서술이 사실보다 컸습니다

- `vigil_no_gate`의 인용은 seed 0에서 **107건**, 그중 stale은 **1건**(0.9%). seed 1에서는 **0건**입니다.
- 그런데 원고는 초록 "removes stale citations", §5.4 "removes every stale citation (0.9% without the gate)", 결론 "removed stale citations"라고 적고 있었습니다. 숫자 1건을 복수·전칭으로 읽히게 하는 서술이라, 리뷰어가 부록 표만 보고도 지적할 수 있는 지점이었습니다.
- 수정: 초록·결론 "leaves no stale citation", §5.4 "leaves no stale citation (the ungated run produces one)".
- Limitations("The controlled re-run reproduces the gate…")에 다음 문장을 추가했습니다: "That stale contrast is one citation in 107 at seed 0 and none at seed 1, so the re-run shows that the gate keeps a closed authority out of the retrieved set rather than a measurable reduction of stale citations; the reduction itself is measured only in the 372-pair pipeline of Table 4." → 재현되는 실험에서 stale 이득은 사실상 측정되지 않는다는 사실을 저자가 먼저 밝히는 편이, 리뷰어가 발견할 때보다 손해가 적습니다.

### 32-2. 과장 표현 3곳

- §1 기여: "isolates the gain to removing closed authorities" → "attributes the gain to …" (100쌍 제거 효과 자체가 4교정/1파괴, p=0.38이라 "isolate"는 과함).
- §1 기여: "an initial product-conditioned legal-risk entailment **benchmark**" → "**task**" (1,856쌍은 공개 예정이 없고 372쌍 파일은 소실 상태이므로 benchmark라는 말이 약속을 앞섬).
- §5.3: "We treat this controlled **degradation** … the paper's main methodological evidence" → "controlled **ablation** … **our main pipeline-level evidence**" (degradation은 이득을 가리키는 문장에 어긋난 단어이고, 재현 가능한 주 근거는 이제 100쌍 재실험이므로 층위를 구분).

### 32-3. archetype 강건성 재분석 (신규, API 호출 0)

"라벨 조건의 손실이 특정 archetype 하나에서 온 것 아닌가"라는 질문에 데이터로 답했습니다.

| archetype (n=20, positive 6) | seed 0 full / gate | seed 1 full / gate |
|---|---|---|
| deployment / product liability | 0.667 / 0.750 | 0.632 / 0.750 |
| model-weight release | 1.000 / 1.000 | 1.000 / 1.000 |
| output reproduction | 0.769 / 1.000 | 0.714 / 1.000 |
| privacy / publicity | 0.857 / 0.923 | 0.857 / 0.923 |
| training-data ingestion | 0.800 / 0.857 | 0.800 / 0.923 |

→ 4/5 archetype에서 두 seed 모두 full이 낮고, 나머지 1개는 동률입니다. **archetype 하나의 이상치가 아닙니다.** 6 positive씩이라 크기는 해석하지 않는다고 본문에 적었습니다.

### 32-4. 변경 파일

- `paper/005-abstract.tex`, `paper/010-introduction.tex`, `paper/050-experiments.tex`, `paper/090-limitations.tex`, `paper/100-conclusion.tex`: 위 32-1·32-2 서술.
- `paper/110-appendix.tex` App. I.1: "Is the penalty one archetype?" 단락(표 수치 + `outputs/label_effect_seed*.md` 안내).
- `experiments/plre_reexperiment/scripts/analyze_label_effect.py`: `archetype_table()`와 md §8 절 추가(오프라인, 예측 파일만 사용). `outputs/label_effect_seed{0,1}.md` 재생성.
- `experiments/plre_reexperiment/tests/test_label_effect.py`: `test_label_penalty_holds_in_every_archetype`(두 seed에서 5 archetype, 20쌍/6 positive, 4개에서 full<gate, 1개 동률) 추가.
- `paper/REVIEWER_ACCEPT_TODO.md`: P0/P1/P2 실행 목록 신설.
- `paper/REVIEW_TODO.md`: 이 절.

### 32-5. 검증 결과

- `pytest -q`: **41 passed**(기존 40 + archetype 1).
- `validate_plre_100.py`: 100행·30 YES/70 NO·distractor 20 그대로.
- `pdflatex`(3 pass, 기존 `main.bbl` 유지): **22쪽**, 본문 **Conclusion이 8쪽 마지막 줄 종료**(y=775, 이전과 동일), Limitations 9쪽, Ethical Considerations 11쪽, References 12쪽. **Overfull 0, 미정의 참조 0, `??` 0, Type 3 폰트 0.**
- 최종(final) 모드 별도 빌드로 `aclpubcheck --paper_type long`: **All Clear**(글꼴·여백·페이지 제한·저자 표기 검사 통과).
- PDF 메타데이터 title/author 비어 있음, 원고·보충자료 식별 문자열 0건.
- `make_supplementary.sh`(ANON_PATTERNS 포함): 61 files, 익명 zip 재생성(예측·집계·재생성된 label_effect md 포함).

### 32-6. 남은 것

- `paper/REVIEWER_ACCEPT_TODO.md`의 P0-1(372쌍 재구축·재실행), P0-2(방향 수용 결정), P0-3(외부 맹검 재검토), P1-2(κ 산출 대상)는 저자만 할 수 있습니다.

## 33. ACL Best Paper 기준 재정비: 핵심 테제·Fig. 1·형식 관찰·메커니즘 감사 (2026-12-18)

`origin/main` 위에서 ACL 2023–2025 Best Paper 공통점(① 선명한 핵심 테제, ② 형식 이론 ↔ 통제된 메커니즘/ablation 결합, ③ 재현 가능한 아티팩트, ④ 첫 페이지 훅과 정직한 Limitations, ⑤ ACL 규격·익명성)에 맞춰 원고를 재정비했습니다. 새 API 호출·새 모델 출력·인간 평가는 없었고, 저장소의 확정 100쌍 파일과 공개 예측 파일만으로 오프라인 분석을 추가했습니다. 372쌍 표(Table 3·4)의 수치는 한 글자도 바꾸지 않았습니다.

### 33-1. 진단 (Best Paper 관점 약점)

| 기준 | 이전 원고의 약점 | 이번 조치 |
|---|---|---|
| ① 핵심 테제 | 세 시스템(치료층·PLRE·에이전트 루프)과 두 실험(372·100쌍)이 나열되고, 반직관적 결과("라벨을 보여 주면 더 나빠진다")가 부록·§5.4에 묻혀 있었음 | 제목·초록·서론을 "**Supersession is not a date**"와 "**gate the evidence, not the prompt**" 두 명제 중심으로 재작성. 초록이 이 두 명제와 실측 근거를 먼저 제시. 시스템명 VIGIL은 초록·§1에서 정의. |
| ② 이론↔실험 | 개념적 서술("날짜 필터로는 안 됨")만 있고 형식적 진술이 없었음 | **Observation 1**(§2, Supersession is not a date): `t_q ≥ e_v`이면 날짜 필터는 admits, validity gate는 excludes; `e_v`는 `v`의 metadata 함수가 아님. **Observation 2**(§3.5, Status-label non-identifiability): 모든 passage가 open이면 라벨은 상수이므로 passage 구분 정보가 없고, 표시로 인한 결정 변화는 framing effect. 각각 21/21 실측·open-only 층화 실험과 연결. |
| ③ 아티팩트 | 예측·집계 파일은 있었으나 리뷰어가 핵심 주장을 오프라인에서 재검증할 스크립트가 없었음 | `scripts/analyze_mechanism.py` 신규: 날짜 도달 범위, 날짜 필터 제거/결정 변화, 전 조건 입력 일치 분해, 동일 호출 노이즈를 예측 파일만으로 재생성. `tests/test_mechanism.py` 17개로 논문 인용 수치 고정. 익명 zip에 `mechanism_seed{0,1}.md`, `mechanism_summary.csv` 포함. |
| ④ 첫 페이지 훅 | Fig. 1이 전혀 없었음 | **Fig. 1(2단 figure*, 2쪽 상단)**: A. 타임라인(2018 결정→2021 효력 종료→2024 쿼리; 날짜 필터 admits ✗ vs validity gate excludes ✓; 21/21 closed passages pre-date), B. 100쌍 통제 재실험 F1 2-seed 평균 막대(gate only 0.902 / date filter 0.870 / no gate 0.851 / VIGIL Full 0.795; 라벨로 인한 7 vs 2, 9 vs 1 NO→YES 전환). 초록·서론·§3.4·§5.4·§7·§8이 Fig. 1을 연결. |
| ⑤ 규격·익명성 | — | 본문 8쪽 종료, `aclpubcheck --paper_type long` All Clear, PDF metadata title/author 공란·`creationDate` UTC(Z), `pdflatex` Overfull 0·미정의 0·Type 3 0, `pytest` 58 passed. |

### 33-2. 신규 오프라인 분석: 날짜 도달 범위와 입력 일치 감사

`analyze_mechanism.py`가 `data/plre_test_100.confirmed.jsonl`과 `outputs/preds_*_seed{0,1}.jsonl`만으로 계산하는 값입니다(출력: `outputs/mechanism_seed{0,1}.md`, `outputs/mechanism_summary.csv`).

**상태 × 결정일 vs 쿼리일 (243 passages, Table 24)**

| status | passages | `d_v ≤ t_q` | `d_v > t_q` |
|---|---:|---:|---:|
| open | 179 | 168 | 11 |
| narrowed | 36 | 36 | 0 |
| cautionary | 7 | 7 | 0 |
| closed | 21 | 21 | 0 |
| total | 243 | 232 | 11 |

- closed 21 passage는 9개 authority에서 나온 것이고 20쌍(19쌍 1개, 1쌍 2개)에 분포; 20/21 passage가 1순위(모든 20쌍에서 최소 1순위). **21/21이 `d_v ≤ t_q`, `d_v > t_q`는 0개** → 문서 날짜 필터는 닫힌 passage에 구조적으로 도달 불가.
- post-query passage 11개는 전부 open, 11쌍에 1개씩. `date_filter`가 제거하는 것은 정확히 이 11개이며, 그 11쌍에서 두 seed 모두 결정이 no gate와 동일(22/22 pair-seed).

**날짜 필터와 no gate의 차이 (Table 25)**

| seed | date_filter가 제거한 쌍 | 제거 쌍에서 결정 변화 | 전체 결정 변화 | 동일 입력 쌍에서 변화 |
|---|---:|---:|---:|---:|
| 0 | 11 | **0** | 3 | 3 (89쌍 중) |
| 1 | 11 | **0** | 4 | 4 (89쌍 중) |

→ 날짜 필터의 F1 차이(seed 0: 0.870 vs 0.857; seed 1: 0.870 vs 0.845; 2-seed 평균 0.870 vs 0.851)는 **필터링 효과가 아니라 동일 입력 쌍에서의 프롬프트 어휘/디코딩 변동**입니다. 날짜 필터 프롬프트(`SYSTEM_PLRE_DATE_ONLY`)가 no gate 프롬프트(`SYSTEM_PLRE_UNGATED`)와 다르므로 둘을 분리할 수는 없지만, 제거가 일어난 11쌍에서 결정이 전혀 바뀌지 않았음은 확실합니다.

**입력 일치 분해 (Table 25, 두 seed)** — A vs B가 보여 준 passage 집합이 같은 쌍과 다른 쌍으로 나눈 결정 변화:

| contrast | 동일 입력 | 동일 입력 변화 (s0/s1) | 다른 입력 | 다른 입력 변화 (s0/s1) |
|---|---:|---:|---:|---:|
| gate only vs no gate | 80 | 3/3 | 20 | 2/2 |
| VIGIL Full vs no gate | 80 | 3/3 | 20 | 5/4 |
| date filter vs no gate | 89 | 3/4 | 11 | 0/0 |
| post-hoc vs no gate | 99/100 | 1/1 | 1/0 | 0/0 |
| B5 vs no gate | 100 | 5/5 | 0 | 0/0 |
| VIGIL Full vs gate only | 100 | 9/10 | 0 | 0/0 |

**gate only vs no gate 분해 (Table 26)**

| pairs | n | changed seed 0 | changed seed 1 |
|---|---:|---|---|
| closed passage removed | 20 | 2 (1 fix / 1 break) | 2 (2 fix / 0 break) |
| identical input | 80 | 3 (3 fix / 0 break) | 3 (3 fix / 0 break) |
| all pairs | 100 | 5 (4 fix / 1 break) | 5 (5 fix / 0 break) |

- 동일 입력에서 변한 3쌍은 매 seed `plre_00034`, `plre_00070`, `plre_00094`이며 **closed passage가 전혀 없는 non-distractor 쌍**입니다. 따라서 교정 4쌍 중 3쌍(seed 0), 5쌍 중 3쌍(seed 1)은 removal로 설명할 수 없고, gate_only의 시스템 프롬프트 어휘 또는 디코딩 변동에서 나옵니다.
- 실제로 closed passage가 제거된 20쌍에서의 변화는 seed 0 1교정/1파괴(`plre_00017`/`plre_00012`), seed 1 2교정/0파괴(`plre_00017`/`plre_00027`)입니다.
- **동일 호출 노이즈**: `posthoc_filter`의 1차 패스는 `vigil_no_gate`와 같은 프롬프트·passage·seed를 씁니다. 미재생성 99쌍(seed 0) 중 1쌍(`plre_00034`), 100쌍(seed 1) 중 1쌍(`plre_00027`)이 다릅니다(seed 0 재생성 1쌍 `plre_00018`, seed 1 0쌍). 반복 호출만으로 약 1/100쌍이 뒤집히므로, 위 소규모 차이를 removal 효과로 단정하지 않습니다.

이 감사로 §5.4·§7·결론의 주장을 "retrieval-time removal **drives** the gain"에서 "**consistent with** retrieval-time removal, but this set **bounds** the effect rather than measuring it"로 정확히 좁혔습니다. 372쌍 파이프라인의 점추정(0.72→0.78, 12.7%→4.1%)은 그대로 두고, 재현 가능한 증거는 "라벨 표시가 해롭다"는 방향과 "날짜 필터가 구조적으로 닿지 못한다"는 사실에 두었습니다.

### 33-3. 원고·코드 변경 목록

- `paper/000-title.tex`: 제목을 "Supersession Is Not a Date: Validity-Interval Gating of Legal Precedent for Product–Litigation Risk Entailment"로 변경(기존 VIGIL 접두사 제거, 시스템명은 초록·§1에서 정의).
- `paper/005-abstract.tex`: 두 명제 + 날짜 필터 21/21·0결정 + 0.80/0.81 + 372쌍 pre-loss 점추정 + 100쌍 0.902/0.851/0.795 + input-matched 한정. 약 210단어.
- `paper/010-introduction.tex`: "RAG 시대 법률 권위의 non-local validity" 훅, PLRE·VIGIL 정의, Observation 1·2·Fig. 1 연결, 기여 3항목 압축.
- `paper/015-figure1.tex` 신규: 2단 TikZ teaser(Fig. 1).
- `paper/020-problem.tex`: Observation 1(Supersession is not a date) 추가, §5.4 실측 연결, Goal Predicate 축약.
- `paper/030-method.tex`: "Why not a date filter?"를 Observation 1과 100쌍 실측으로 재작성. §3.5에 Observation 2(Status-label non-identifiability) 추가. s_v=decision date 명시.
- `paper/040-dataset.tex`: 보충자료 문장에 offline audit scripts 반영, 산문 압축.
- `paper/050-experiments.tex`: §5.4를 Gate only / Date filter / Validity labels / Other label-free + second seed 단락으로 재구성. 372쌍 표 수치는 불변. non-distractor 문장 제거(부록·Limitations로).
- `paper/060-related.tex`: 위상 정리(시간은 fact/document/query의 속성 vs supersession), Fowler 재인용 유지, 압축.
- `paper/070-discussion.tex`: "Two findings carry beyond this task" — supersession is not a date / gate the evidence, do not annotate the prompt + input-matched 한정.
- `paper/090-limitations.tex`: "Input-matched audit and the date filter" 신설; "reproduces" → "supports a retrieval-time direction"; non-distractor 80쌍 차이가 동일 입력 3쌍에서 옴을 명시; 3개 교정 쌍의 closed passage 없음 명시.
- `paper/100-conclusion.tex`: 결론을 짧고 강한 테제 중심으로 재작성, input-matched 한정 포함.
- `paper/110-appendix.tex`: **App. I.2 "What the re-run can attribute: date reach and input matching"** 신설(Table 24–26 + 동일 호출 노이즈), 기존 Scope는 I.3. Non-distractor 절에 "no closed passage, identical input" 명시. App. I.1 archetype 표는 그대로.
- `paper/main.tex`: `\input{./015-figure1}` 추가.
- `experiments/plre_reexperiment/scripts/analyze_mechanism.py` 신규: 오프라인 분석기.
- `experiments/plre_reexperiment/tests/test_mechanism.py` 신규: 17 tests.
- `experiments/plre_reexperiment/scripts/run_all.sh`: analyze_mechanism 호출 추가.
- `experiments/make_supplementary.sh`: `mechanism_seed*.md`, `mechanism_summary.csv` 스테이징.
- `experiments/plre_reexperiment/README.md`, `experiments/SUPPLEMENTARY_README_EN.md`: 새 스크립트·결과 파일 안내.
- `paper/REVIEWER_ACCEPT_TODO.md`, `paper/ARR_CHECKLIST.md`, `paper/SUPPLEMENTARY_CHECKLIST.md`: 갱신.

### 33-4. 검증 결과 (2026-12-18)

- `pytest -q`: **58 passed**(기존 41 + mechanism 17).
- `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`: OK(100행, confirmed, 30 YES/70 NO, distractor 20, 49 authorities, 29 notes) — 테스트에 포함.
- `pdflatex`(TinyTeX pdfTeX 1.40.29, `TZ=UTC`, `max_print_line=79 bibtex main`, 3 pass): **23쪽**. **8 Conclusion이 8쪽 y≈674에서 종료**(오른단; Limitations는 같은 쪽 y≈688에서 시작해 9쪽으로 이어짐), Ethical Considerations 11쪽, References 12쪽, 부록 13쪽–23쪽. **Overfull 0, 미정의 참조 0, `??` 0, Type 3 폰트 0, 인용 키 52 = bib 52.**
- Fig. 1은 2쪽 상단에 2단(`figure*`)으로 배치되며, 1쪽에 제목·초록·서론 시작이 모두 들어감.
- PDF 메타데이터: title/author/subject/keywords 모두 공란, `creationDate`/`modDate`는 UTC(`...Z`) 표기. 원고·보충자료 식별 문자열(`Geunsik`, `leemgs`, `임근식`, `Samsung`, `성균관`, `Sungkyunkwan`) 0건, `@`는 전부 `Recall@10`·`nDCG@10`·`Stale@10`.
- 최종(final) 모드 별도 빌드로 `aclpubcheck --paper_type long`: **All Clear**(name check 포함).
- `make_supplementary.sh`(`ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`): **66 files**, 식별 문자열 0건, `label_review_sheet.xlsx`는 수동 확인 대상(`creator=openpyxl`만).
- `main.bbl`은 변경 없음(인용 키 52 그대로).

### 33-5. 남은 것 (저자만 가능)

- P0-1: 372쌍 재구축·파이프라인 재실행(Table 3·4 완전 재현).
- P0-2: 같은 시스템 프롬프트에서 passage 제거 유무만 바꾼 조건으로 재실행해 프롬프트 혼입 분리, seed 2~4 추가.
- P0-3: 100쌍 중 30~50쌍 외부·맹검 2인 재검토.
- P1-2: κ=0.71 산출 대상 확인.
- `ARR_CHECKLIST.md`의 C1 잔여 로그, C4 원 파이프라인 패키지, B4 비공개 콘텐츠 심사, 실제 제출 폼 작성·익명 zip 업로드.

## 34. API 실측 보완: 프롬프트 일치 게이트 대조·다중 모델 교차 검증·CourtListener 감사 (2026-12-18)

`origin/main`(`1576fd3`) 위에서, `/workspace/.acl_keys.env`의 키로 실제 API 호출을 수행하고 새 결과를 원고·부록·문서에 반영했습니다. **372쌍 표(Table 3·4)의 수치는 그대로입니다.**

### 34-1. 실행 예산과 한도 (사실 기록)

- OpenRouter: 작업 시작 시 `OPENROUTER_ALT_KEY`로 보이는 workspace 주간 한도는 5 USD 중 4.01 사용·0.99 잔여였으나, **계정 선불 크레딧은 total_credits $10 대비 total_usage $9.85(잔여 약 $0.14)**였습니다. `max_tokens`를 지정하지 않은 요청은 in-flight 크레딧 hold 때문에 402로 거절되어, `llm_client.py`에 `PLRE_MAX_TOKENS`(선택)를 추가해 GPT-4o matched 조건을 완료했습니다. 실행 후 total_usage $10.205가 되어(prepaid 크레딧 소진) 추가 OpenRouter 호출은 불가합니다. 부주의로 OpenRouter `qwen/qwen3.7-flash` 시험 호출에서 약 $0.24가 청구되어 초과분이 생겼습니다.
- GPT-4o gpt-4o-2024-08-06 호출: 120회(seed 0 matched 100쌍 + seed 1 distractor 20쌍). 약 $0.12 list price. **seed 2~4는 예산상 미실행.**
- xAI Grok: 팀 크레딧 없음(permission-denied) → 미사용. Gemini 키 4개 중 LEEMGS 키는 선불 크레딧 소진(402), 나머지 3개 키로 `gemini-3.5-flash-lite` 사용. Groq은 `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b` 사용(일일 100회/모델 한도).
- 새 호출 합계: **1,137회 / 441,636토큰** — GPT-4o matched 120회(37,280), Gemini 800회(297,278), GPT-OSS-20B 78회(39,650), GPT-OSS-120B 64회(35,454), Qwen 3.8-27B 75회(31,974). Gemini·Groq는 무료 할당.

### 34-2. 새 실측 결과

**A. 프롬프트 일치 게이트 대조 (`gate_only_matched`, GPT-4o, 새 조건)**

`gate_only_matched`는 `gate_only`와 같은 닫힌 passage를 제거하되 **`vigil_no_gate`와 똑같은 시스템 프롬프트(`SYSTEM_PLRE_UNGATED`)**를 씁니다. 따라서 `vigil_no_gate`와의 차이는 passage 제거뿐이고, `gate_only`와의 차이는 프롬프트뿐입니다.

| 비교 (GPT-4o) | n | 변화 | 교정/파괴 | 동일 입력 변화 | 다른 입력 변화 | McNemar p |
|---|---:|---:|---:|---:|---:|---:|
| matched vs no gate (seed 0) | 100 | 2 | 1/1 (00017 / 00023) | **0/80** | 2/20 | 0.50 |
| gate only vs no gate (seed 0) | 100 | 5 | 4/1 | 3/80 (00034·00070·00094) | 2/20 | 0.38 |
| matched vs gate only (seed 0) | 100 | 5 | 1/4 | 5/100 | 0/0 | 1.00 |
| matched vs no gate (seed 1, distractor 20쌍) | 20 | 3 | 2/1 | 0/0 | 3/20 | 0.25 |
| gate only vs no gate (seed 1, distractor 20쌍) | 20 | 2 | 2/0 | 0/0 | 2/20 | 0.50 |

- 조건 점수(seed 0): matched P 0.763 / R 0.967 / **F1 0.853** / stale 0.0%. no gate 0.857, gate only 0.896, vigil_full 0.806.
- paired bootstrap ΔF1: matched−no gate −0.004 [−0.049, +0.035], gate only−no gate +0.038 [−0.013, +0.097], matched−gate only −0.043 [−0.109, +0.013], matched−vigil_full +0.047 [+0.000, +0.110].
- distractor 20쌍 두 seed 누적: matched 3교정/2파괴, gate only 3교정/1파괴.
- 해석: **100쌍 셋에서 gate only의 우위는 프롬프트 어휘(동일 입력 3쌍 교정)이고, 같은 프롬프트에서 닫힌 passage를 제거해도 이득이 없습니다.** 372쌍 파이프라인 점추정만이 제거 효과의 크기를 말합니다.

**B. 다중 모델 교차 검증 (사람 맹검 주석이 아님)**

| 모델 (seed, 쌍) | Vigil Full | Gate only | Matched | No gate |
|---|---:|---:|---:|---:|
| GPT-4o (s0, 100) | 0.806 | 0.896 | 0.853 | 0.857 |
| Gemini 3.5 Flash-Lite (s0, 100) | 0.857 | 0.800 | 0.743 | 0.761 |
| Gemini 3.5 Flash-Lite (s1, 100) | 0.806 | 0.812 | 0.706 | 0.735 |
| GPT-OSS-20B (s0, 39) | — | — | 0.897 | 0.897 |
| GPT-OSS-120B (s0, 64) | 0.927 | — | — | — |
| Qwen 3.8-27B (s0, 75) | 0.735 | — | — | — |

- matched vs no gate: Gemini s0 0교정/1파괴(동일 입력 0/80), s1 0/2(0/80); GPT-OSS-20B(39쌍=distractor 20+non-distractor 19) 2/2(동일 입력 0/19, 모두 distractor 20쌍에서 4변화, stale 0.0% vs 2.7%).
- gate only vs no gate: Gemini s0 5/1(동일 입력 3/80), s1 7/1(6/80) — 같은 패턴.
- 라벨 표시(Full vs gate only): GPT-4o 1/8(Full 불리); Gemini s0 5/1(라벨 우세, Full 0.857 vs 0.800), s1 5/6(0.806 vs 0.812) → **라벨 페널티는 GPT-4o 특이적**.
- 모델 간 일치율 0.813–0.938, Cohen κ 0.611–0.855 (matched Gemini–GPT-4o 0.880/0.748, gate_only 0.900/0.783, no gate 0.890/0.772, vigil_full Gemini–GPT-4o 0.870/0.725).
- Groq 일일 100회 한도로 GPT-OSS-120B(64쌍)·Qwen(75쌍)은 vigil_full 1조건만 완료.

**C. CourtListener REST API v4 감사 (`audit_courtlistener.py`)**

- 49개 authority 중 39개 CourtListener에서 확인. 결정일 38/39, 법원 39/39, docket 36/39 일치(구두점·선행 0 정규화 후).
- 미해결 10건: 주법원 2(Rosenbach, Walters), 캐나다 CRT 1(Moffatt), 연방 결정·명령 7(kadrey_2023, sega_1992, meta_brightdata_2024, doe_github_2024, itutor_2023, young_2024, clearview_2025).
- 서지 불일치: `t_tremblay_2024`(CourtListener의 2024-02-12 716 F. Supp. 3d 772는 *Silverman v. OpenAI*, 3:23-cv-03416), `t_fox_2018`(15-3885(L)/15-3886(XAP) vs 16-3702), `p_patel_2019`(18-15982 vs 17-16783), `d_garcia_2025`(2025-05-21 vs 2025-05-20; 모든 query_date가 최소 하루 뒤여서 전후 관계 불변).
- 닫힌 판례 9개 doc_id(5개 판결: Andersen 2023, Raw Story 2024, Oracle Fed. Cir. 2018, Fox News 2015, Gonzalez 2021) 모두 확인. citing graph에서 교체 판결을 찾은 것은 **1/5**(Oracle Fed. Cir.→SCOTUS Google v. Oracle, 16 citing; Gonzalez 9th Cir.는 66 citing에도 미포함). 공개 citation graph는 citator 대체 불가.
- 전체 출력 `outputs/courtlistener_audit.{csv,md,json}` (zip 포함).

### 34-3. 원고·코드 변경 목록

- `paper/005-abstract.tex`: prompt-matched 무이득, 라벨 효과 모델 의존, 교차 모델 일치 81–94%, CourtListener 39/49·1/5, "Validity acts on the evidence, not on prompt labels".
- `paper/010-introduction.tex`: "a gate is not a prompt" 문장, 기여 3번 갱신.
- `paper/015-figure1.tex`: Panel B 제목 "A gate is not a prompt", seed 0 막대 5개(gate only 0.896 / date 0.870 / no gate 0.857 / matched 0.853 / Full 0.806), 캡션 갱신.
- `paper/050-experiments.tex`: §5.4 셋업·Table 5(새 행)·"Gate only and the matched-prompt control"·"Validity labels"(모델 의존·일치율)·"Other label-free conditions"(비용 갱신), 분량 압축.
- `paper/070-discussion.tex`, `paper/100-conclusion.tex`: "a gate is not a prompt" 중심 재작성, 100쌍은 제거 이득 없음·372쌍만 제거 측정.
- `paper/090-limitations.tex`: "Statistical uncertainty"(추가 seed 미실행·교차 모델 범위), "What the 100-pair set..."(Other models), "Input-matched audit"(matched 대조 0/80·누적 3/2), "What the controlled re-run supports...", "Distractor composition"(80/80 동일), "Registry audit" 신설.
- `paper/110-appendix.tex`: App. I.3 `app:matched`(`tab:matched`), App. I.4 `app:crossmodel`(`tab:crossmodel`, `tab:crossmodel_contrast`, `tab:crossmodel_agreement`), `app:audit`(`tab:cl_summary`, `tab:cl_closed`) 신설. 기존 I.3 Scope는 I.5로 이동(자동 참조). 비용 문단에 새 실행 1,137회·441,636토큰 추가.
- `scripts/run_plre_infer.py`: `gate_only_matched` 조건 추가(`SYSTEM_PLRE_UNGATED`). `scripts/llm_client.py`: `PLRE_MAX_TOKENS` 선택 지원. `scripts/run_crossmodel.py`(신규): Gemini/Groq/OpenRouter 어댑터, 재개·시간예산. `scripts/analyze_matched_gate.py`, `scripts/analyze_crossmodel.py`, `scripts/audit_courtlistener.py`(신규).
- `tests/test_harness.py`(+1), `tests/test_matched_gate.py`(6), `tests/test_crossmodel.py`(11), `tests/test_courtlistener.py`(2) 신규 — 인용 수치 고정.
- `scripts/run_all.sh`(추가 실행 주석), `README.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/make_supplementary.sh`(matched_gate·crossmodel·courtlistener staging), `paper/ARR_CHECKLIST.md`(C1·C3·8차 기록), `paper/SUPPLEMENTARY_CHECKLIST.md`, `paper/REVIEWER_ACCEPT_TODO.md` 갱신.

### 34-4. 검증 결과 (2026-12-18)

- `pytest -q`: **78 passed**.
- `pdflatex`(TinyTeX pdfTeX 1.40.29, `TZ=UTC`, 3 pass): **26쪽**. **Conclusion이 8쪽에서 종료**(Limitations는 같은 쪽에서 시작해 9쪽으로 이어짐), Ethical Considerations 12쪽, References 13쪽. **Overfull 0, 미정의 참조 0, `??` 0, Type 3 폰트 0, 인용 키 52 = bib 52.** Fig. 1은 2쪽 상단.
- PDF 메타데이터 title/author 공란, `creationDate` UTC(Z). 식별 문자열(`Geunsik`, `leemgs`, `임근식`, `Samsung`, `Sungkyunkwan`, `성균관`, `github.com`) 0건.
- 최종(final) 모드 별도 빌드로 `aclpubcheck --paper_type long`: **All Clear**.
- `make_supplementary.sh`(`ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`): **95 files**, 텍스트 스캔 0건, 수동 확인 `label_review_sheet.xlsx`(creator=openpyxl만).

### 34-5. 남은 것 (저자만 가능)

- P0-1: 372쌍 재구축·파이프라인 재실행.
- P0-2: GPT-4o 추가 seed 2~4(OpenRouter 선불 크레딧 충전 필요).
- P0-3: 100쌍 중 30~50쌍 외부·맹검 2인 재검토(교차 모델 검증은 사람 adjudication이 아님).
- P1-2: κ=0.71 산출 대상 확인.
- P2-7: ~~registry 서지 불일치(`t_tremblay_2024`, `t_fox_2018`, `p_patel_2019`, `d_garcia_2025`) 수정 여부 결정~~ → **§35에서 원문 대조 후 교정 완료**.
- `ARR_CHECKLIST.md`의 C1 잔여 로그, C4 원 파이프라인 패키지, B4 비공개 콘텐츠 심사, 실제 제출 폼 작성·익명 zip 업로드.

## 35. CourtListener 감사 서지 불일치 4건 원문 검증·교정 (2026-12-18)

§34의 CourtListener 감사에서 남긴 P2-7(docket 3건 + 결정일 1건)을 실제 판례 원문(PDF)·공식 docket·reporter 레코드로 대조해 교정하고, registry·100쌍 데이터·감사 출력·논문·테스트를 함께 갱신했습니다.

### 35-1. 4건 확인 결과와 교정

| doc_id | 감사에서 드러난 불일치 | 원문/공식 레코드 확인 | 교정 |
|---|---|---|---|
| `t_tremblay_2024` | registry docket `3:23-cv-03223-AMO` vs CourtListener `3:23-cv-03416`(*Silverman*) | 2024-02-12 N.D. Cal. ECF 104(23-cv-03223-AMO) 1쪽 머리: "PAUL TREMBLAY, et al., Plaintiffs, ... Case Nos. 23-cv-03223-AMO, 23-cv-03416-AMO ... ORDER GRANTING IN PART AND DENYING IN PART THE MOTIONS TO DISMISS ... Dated: February 12, 2024"; 말미에 같은 주문이 23-cv-03416의 ECF 32도 종결한다고 명시. Leagle 716 F. Supp. 3d 772 캡션은 `TREMBLAY v. OPENAI, INC.`. CourtListener는 같은 주문을 cluster 9611429(*Silverman*, 716 F. Supp. 3d 772 인용, docket 3:23-cv-03416)와 cluster 9611445(*Tremblay*, 인용 없음, docket 4:23-cv-03223)로 중복 등재 | docket을 `Nos. 3:23-cv-03223-AMO, 3:23-cv-03416-AMO (Martinez-Olguin, J.)`로, verification을 `order of 2024-02-12, N.D. Cal. 23-cv-03223 (Dkt. 104) & 23-cv-03416 (Dkt. 32); 716 F. Supp. 3d 772`로 |
| `t_fox_2018` | registry `No. 16-3702` vs CourtListener `15-3885(L); 15-3886(XAP)` | 2d Cir. 공식 PDF(govinfo `USCOURTS-ca2-15-03885-0.pdf`) 머리: "August Term, 2016 ... Decided: February 27, 2018 ... Docket Nos. 15-3885(L), 15-3886(XAP)"; 883 F.3d 169 | docket을 `Nos. 15-3885(L), 15-3886(XAP)`로 |
| `p_patel_2019` | registry `No. 17-16783` vs CourtListener `18-15982` | 9th Cir. 공개 판결(932 F.3d 1264; Justia/CourtListener): "NIMESH PATEL ... No. 18-15982 ... Filed August 8, 2019". `17-16783`은 *hiQ Labs, Inc. v. LinkedIn Corp.*(9th Cir.; cdn.ca9.uscourts.gov/datastore/opinions/2019/09/09/17-16783.pdf) | docket을 `No. 18-15982`로 |
| `d_garcia_2025` | registry 2025-05-20 vs CourtListener 2025-05-21 | M.D. Fla. ECF 115 PDF(6:24-cv-01903-ACC-UAM): 1쪽 하단 "Document 115 Filed 05/21/25", 말미 "DONE and ORDERED in Chambers, in Orlando, Florida on May 20, 2025"; Leagle 785 F. Supp. 3d 1157은 "Signed May 20, 2025. Filed May 21, 2025" | decision_date를 filing date `2025-05-21`로, verification을 `order signed 2025-05-20, entered 2025-05-21 (Dkt. 115); 785 F. Supp. 3d 1157`로 (구 `Dkt. 122` 표기도 115로 정정) |

### 35-2. 반영 내역

- `experiments/plre_reexperiment/scripts/build_plre_100.py`, `data/authorities_2020_2025.csv`: 위 4건 docket·decision_date·verification 교정.
- `data/plre_test_100.jsonl`, `data/plre_test_100.confirmed.jsonl`, `data/label_review_sheet.{csv,xlsx}`: `build_plre_100.py`·`apply_label_review.py` 재실행으로 passage 메타데이터(docket 4건, `d_garcia_2025` decision_date 2025-05-21)를 동기화. 라벨·reviewer_notes 29건은 그대로 보존(100/100 confirmed, 변경 0). `outputs/crossmodel/subset39.jsonl`도 confirmed에서 동일 pair_id 순서로 재생성.
  - 영향: `d_garcia_2025`가 등장하는 8쌍(plre_00061/62/63/67/68/75/77/79)의 prompt `date=2025-05-20` 표기가 `2025-05-21`이 됩니다. query_date는 모두 2025-06-01 또는 2025-07-01로 11일 이상 뒤여서 pre/post 판정과 라벨·지표는 변하지 않으며, 저장된 예측 파일은 재실행하지 않았습니다(모델 호출 크레딧 소진; 1일 메타데이터 차이).
- `scripts/audit_courtlistener.py`: registry 행이 바뀐 캐시 항목을 자동 재조회하도록 캐시 유효성 검사 추가, docket 불일치 0건일 때 md 출력 정리, CourtListener caption이 다른 resolved 레코드 목록 추가. 감사 재실행: 39/49 확인, 결정일 39/39, 법원 39/39, docket 39/39, 닫힌 판례 9/9(5개 판결), 교체 판결 citing graph 1/5.
- `tests/test_courtlistener.py`: 39/39/39·불일치 0건 기대값, 4건 교정값 회귀 테스트, registry와 audit 출력 일치 테스트 추가(총 79 tests).
- `paper/090-limitations.tex`, `paper/110-appendix.tex`: "Registry audit"·"Bibliographic check" 문단과 `tab:cl_summary`(39/39·39/39·39/39) 갱신.
- `experiments/plre_reexperiment/README.md`, `paper/REVIEWER_ACCEPT_TODO.md`(P2-7 해결), `paper/ARR_CHECKLIST.md`, `paper/SUPPLEMENTARY_CHECKLIST.md` 갱신.

### 35-3. 검증 결과 (2026-12-18)

- `pytest -q`: **79 passed**.
- `validate_plre_100.py`: proposed 100쌍·confirmed 100쌍 모두 OK.
- `pdflatex`(TinyTeX pdfTeX 1.40.29, TZ=UTC, 3 pass): **27쪽**, **Conclusion이 8쪽에서 종료**(Limitations는 같은 쪽에서 시작), Overfull **0**, 미정의 참조 0, Type 3 폰트 0, 인용 키 52 = bib 52, PDF title/author 공란, `creationDate` UTC(Z).
- 최종(final) 모드 별도 빌드 `aclpubcheck --paper_type long`: **All Clear**.
- `make_supplementary.sh`(ANON_PATTERNS 포함): **95 files**, 식별 문자열 0건, 수동 확인 `label_review_sheet.xlsx`(creator=openpyxl만); zip 안 `courtlistener_audit.md`에 39/39/39 반영 확인, 토큰·cache 없음.

### 35-4. 범위 밖 관찰

- `t_tremblay_2024`의 passage `holding` 문구("fair use cannot be decided on the pleadings ...")는 2024-02-12 주문 원문(ECF 104)에서 확인되지 않았습니다(이 주문은 vicarious/DMCA/negligence/unjust enrichment 기각, UCL unfair prong 생존). passage 텍스트는 100쌍 실험의 입력이므로 이번 서지 교정 범위에서는 바꾸지 않았습니다.

## 36. 무료 범위 일반화·민감도 보강: LOAO·dispute-blocked·상위 3 피고 (2026-12-19)

추가 유료 호출 없이(OpenRouter 선불 크레딧 소진) 기존 100쌍 확정 라벨과 공개 예측만으로 P1-3(일반화)와 P1-2(κ 근거)를 보강했습니다. 새 스크립트 `experiments/plre_reexperiment/scripts/analyze_generalization.py`와 `tests/test_generalization.py`(11개)를 추가했고, 출력은 `outputs/generalization_summary.{md,csv}`(git 제외, 익명 zip 포함)입니다.

### 36-1. 실측 결과 (논문 부록 K.8, Limitations, §5.4)

- **Archetype별 P/R/F1·macro-F1** (`tab:arch_perf`, `tab:arch_perf_grid`): GPT-4o s0 macro 0.819 Full / 0.906 gate only / 0.864 matched / 0.869 no gate / 0.884 date·posthoc / 0.910 B5; seed 1 0.801/0.919/0.855. model-weight release는 모든 GPT-4o 조건에서 1.000. deployment/product liability가 최저(Full 0.667, gate only 0.750). privacy/publicity는 closed·distractor 0. Gemini s0는 Full이 4/5 archetype에서 최고·동률(macro 0.856 vs gate 0.797), s1은 gate only가 3/5(macro 0.810 vs 0.802 Full).
- **LOAO 대비** (`tab:loao`): matched removal 5/5 fold 교정 우위 없음(ΔF1 −0.024~−0.002, p 0.508~0.727). gate-only prompt 부호 유지(ΔF1 +0.045~+0.056)이나 output reproduction 제외 시 p=0.146(나머지 fold 0.001~0.035). GPT-4o 라벨 부호 유지(p 최대 0.057, deployment/product liability 제외). all-4 라벨 ΔF1 −0.060~−0.023(p 최대 0.136). Gemini 라벨은 부호가 뒤집힘(−0.010~+0.047).
- **LOAO 조건 선택 전이** (`tab:loao_select`): GPT-4o s0/s1 전이 macro 0.897/0.919 (전수 선택 0.906/0.919, oracle 0.919/0.919); Gemini s0/s1 0.856/0.771 (전수 0.856/0.810, oracle 0.869/0.841); GPT-OSS-20B(39쌍) 0.636/0.658/0.708.
- **Dispute 구조·blocked 추론** (`tab:dispute`): 27 dispute, 22 피고(caption 유도 proxy; 100쌍 파일에 defendant 필드 없음). 상위 3 dispute 29쌍(29.0%), 상위 3 피고(Google 23·Meta Platforms 11·Anthropic 10) 44쌍(44.0%). dispute-cluster bootstrap CI는 pair bootstrap과 유사(gate-only prompt [+0.017,+0.092] vs [+0.015,+0.091]; GPT-4o 라벨 [−0.171,−0.055] vs [−0.164,−0.057]; all-4 [−0.090,+0.002]로 0 포함). dispute-level sign-flip test는 p=0.055(gate-only prompt, 8 disputes)·0.094(GPT-4o 라벨, 7)·0.277(all-4, 10)·0.363~1.0 → exact McNemar는 pair-level 증거임을 명시. LODO는 non-null 대비 부호를 뒤집지 않음(removal −0.022~0.000, gate-only +0.041~+0.065·p≤0.021, GPT-4o 라벨 −0.120~−0.082·p≤0.039; all-4는 d_oracle 제외 시 p=0.248). dispute 균등 가중 F1은 3개 복제에서 선두 유지, Gemini s1은 Full=gate only 0.837 동률. dispute-blocked 조건 선택 micro-F1 0.857/0.909(GPT-4o s0/s1), 0.857/0.743(Gemini s0/s1), 0.828(GPT-OSS-20B) vs 전수 선택 0.896/0.909/0.857/0.812/0.897.
- **상위 3 피고 민감도** (`tab:top3`): 모든 대비 방향 유지(제외 56쌍 vs 포함 44쌍). 다만 검정력 절반: gate-only prompt 제외 1/7(p=0.070, ΔF1 +0.020)·포함 2/9(p=0.065), GPT-4o 라벨 제외 7/2(p=0.180)·포함 9/1(p=0.021). all-4 라벨은 상위 3개 안 14/3(p=0.013, ΔF1 −0.121) 대 밖 11/8(p=0.648, −0.013). top-3 dispute split도 같은 방향(10/1 vs 15/10).
- **κ=0.71(P1-2)**: 저장소(git 이력·문서·스크립트·데이터)에 산출 표본·주석자 수 근거가 없음을 확인. 원고를 372쌍 라벨에 귀속하지 않고 "sample and raters undocumented in this release"로 정정(§5.2, Limitations "Labels", `tab:scope`). 추측 기입 없음.

### 36-2. 반영 파일

- `experiments/plre_reexperiment/scripts/analyze_generalization.py`(신규), `tests/test_generalization.py`(신규 11개), `outputs/generalization_summary.{md,csv}`(로컬·zip).
- `paper/110-appendix.tex`: App. K.8 신설(`tab:arch_perf`, `tab:arch_perf_grid`, `tab:loao`, `tab:loao_select`, `tab:top3`, `tab:dispute`), `tab:scope`의 κ 표기 갱신.
- `paper/050-experiments.tex`: §5.2 κ 문장("sample and raters undocumented in this release"), §5.4 말미 LOAO·상위 3 피고·dispute sign-flip 요약 문장. 8쪽 유지를 위해 §5.4·§6·§7의 중복 서술을 압축.
- `paper/090-limitations.tex`: "Statistical uncertainty"(dispute-level sign-flip), "Split structure"(LOAO·dispute-blocked 결과와 한계), "Extractor quality..."(상위 3 피고 민감도), "Labels"(κ 근거 미문서화).
- `experiments/plre_reexperiment/README.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/make_supplementary.sh`(`generalization_summary.*` staging), `paper/REVIEWER_ACCEPT_TODO.md`(12차·P1-2·P1-3), `paper/ARR_CHECKLIST.md`, `paper/SUPPLEMENTARY_CHECKLIST.md`.

### 36-3. 검증 (2026-12-19)

- `pytest -q`: **110 passed**(기존 99 + generalization 11).
- `pdflatex` 3-pass(TZ=UTC): **35쪽**, **Conclusion이 8쪽에서 종료**(Limitations 9쪽 시작), Overfull **0**, 미정의 참조 0, `??` 0.
- final 모드 별도 빌드 `aclpubcheck --paper_type long`: **All Clear**.
- `make_supplementary.sh`(`ANON_PATTERNS` 포함): **111 files**, 텍스트 스캔 0건, 수동 확인 `label_review_sheet.xlsx`만.
- 검증된 한계: 100쌍 재실험에만 적용(372쌍 파이프라인 재분할 불가), 피고는 caption 유도 proxy(100쌍 파일에 defendant 필드 없음; 1,247 docket의 41.3%는 다른 모집단), 27 disputes로 sign-flip 해상도 제한, fold당 20쌍이라 검정력 절반.

## 37. 가중 연산자·LOAO 선택 불안정·상위 3 피고 복잡도 분해 (2026-12-20)

Top-tier 리뷰(72/100, Borderline)의 "보완하여 개선할 내용" 중 데이터로 답할 수 있는 세 가지 — treatment weighting 원인 미규명, Gemini seed 1 LOAO 조건 선택 불안정(0.771 vs 0.810), 상위 3 피고 라벨 효과 집중(복잡도 vs 피고 정체성) — 를 추가 유료 호출 없이 분해했습니다. 로컬 open-weight 런타임과 API 키가 없어 새 호출·seed 확장은 불가능했고, 기존 캐시 예측(25개 full run, 13개 crossmodel 파일)만 사용했습니다.

### 37-1. 가중 연산자·stale 인용 진입 경로 (`analyze_weighting_paths.py`, 부록 K.9)

- 방출된 검색 점수는 순위별 0.955 / 0.900 / 0.845 / 0.790(인접 간격 143개 모두 0.055). validity: open 179, narrowed 36, cautionary 7, closed 21.
- Eq. (1) 시뮬레이션: raw top-1은 closed 20·약함 9·open 71; indicator만 적용하면 closed 0·약함 16·open 84; indicator+w는 closed 0·약함 2(`plre_00012`, `plre_00035`, open 생존자 없음)·open 98. w는 14쌍의 top-1과 15쌍의 순서를 바꾸고, 최대 가중 약한 점수 0.716 < 최소 open 0.790이라 약한 판례를 open 위에 두는 쌍은 없음.
- closed 1순위 20쌍 모두 closed 0.955 vs 최선 open 0.900(비율 0.9424) → closed에 0.9424 미만의 soft weight면 20/20 강등(경성 indicator는 w(closed)=0의 극한).
- 25개 full run: 2,597건 중 stale 8건(0.31%), 전부 비-gated 조건(no gate 3, date filter 1, B5 4; gated·posthoc 0). 3개 distractor 쌍(`plre_00017` 1, `plre_00018` 4, `plre_00020` 3)에 집중; 20개 closed 쌍 중 17쌍은 어떤 ungated run에서도 closed를 인용하지 않음. 진입 순위 1순위 5건(Oracle Fed. Cir. 2018), 3순위 3건(`plre_00020`의 `t_rawstory_2024b`). 6/8은 오답, 2/8은 정답.
- w-민감 14쌍에서 라벨 표시(Full vs gate only): GPT-4o 7/0(모두 오답 파괴, p=0.016; 14% 쌍에 전체 16 YES-shift의 43.8%) vs 나머지 86쌍 9/3(p=0.146); Gemini 1/0 vs 8/8. 라벨은 가중의 대체가 아니라 반대 방향.
- 372쌍 Table 4의 4.1%→7.8%는 per-instance log 소실로 재계산 불가. 후보 경로 A(1순위 closed distractor)·B(하위 순위 closed)는 indicator가 담당하고 w 무관, C(closing-edge miss: P2 missed-action 20.4%, point-in-time 오류 12%)는 status가 open이라 양쪽 w=1로 동일, D(약한 판례 순위: 14쌍)만 w 제거로 변함 → chaining 문맥에서만 설명 가능. 1,812-node/4,760-edge 그래프는 이번 릴리스에 없어 chaining 노출은 측정 불가임을 명시.

### 37-2. LOAO 선택 불안정 분해 (`analyze_loao_instability.py`, 부록 K.10)

- Gemini s1: 전수 선택 gate only(0.8125) vs Full(0.8060) 마진 0.0065(100쌍 중 0.7쌍). 3/5 fold(output reproduction·privacy·training-data held out)에서 나머지 4개 archetype이 80쌍 중 0.57~0.65쌍(0.006~0.008) 마진으로 Full을 선택 → held-out에서 1쌍(0.064~0.066) 손실; 나머지 2 fold는 gate only 유지·손실 0. 0.810→0.771 격차 0.0392 = (0.0641+0.0659+0.0659)/5.
- archetype별 혼동: deployment Full 6/3/0/11 vs gate 6/5/0/9(+0.094), model-weight 4/1/2/13 vs 3/0/3/14(+0.061), output 5/2/1/12 vs 5/1/1/13(−0.064), privacy·training 6/2/0/12 vs 6/1/0/13(−0.066). 쌍 뒤집힘 11개(Full 우세 5, gate 우세 6), Gemini pooled 라벨 9/8(p=1.0). → 일관된 라벨 페널티가 아니라 1쌍 수준 near-tie.
- 대조: GPT-4o s1 0 fold 전환(0.919/0.919), GPT-4o s0 1 fold가 B5 선택(마진 1.5쌍, 손실 0.044), Gemini s0 전환 0(전역 마진 5.7쌍), GPT-OSS-20B는 2/4 fold 전환(0.4~1.0쌍, 손실 0.014·0.076; 3쌍 model-weight slice F1 0 포함).

### 37-3. 상위 3 피고 vs 복잡도 (`analyze_defendant_complexity.py`, 부록 K.11)

- 상위 3 피고 44쌍 vs 나머지 56쌍: 약한 라벨 50.0% vs 28.6%(순열 p=0.038), closed 29.5% vs 12.5%(0.043), dispute 크기 7.96 vs 3.93(p<0.001), gold YES 18.2% vs 39.3%(0.028), 속성 카드 88.3 vs 97.9자(0.028); passage 수(p=0.292)·텍스트 길이(p=0.064)·CourtListener 인용 수(31.9 vs 35.4, p=0.686; b와 상관 r=+0.054)는 무차이.
- 피고군별 라벨 shift(4 복제): Google 12/1(7쌍), Meta 2/0(2), Anthropic 0/2(0), 기타 11/8(5). 쌍 단위 Fisher 9/44 vs 5/56 p=0.146.
- gold×weak 층화: NO·weak top-3 13/1(19쌍) vs 기타 0/4(11쌍); NO·open top-3 1/2 vs 기타 9/2. archetype×gold×weak 층화 순열: 관측 14 vs 기대 12.0, p=0.278(19 strata, 이동 가능 69쌍).
- 권위 귀속: narrowed `t_google_books_2015`가 b 25건 중 10건(6개 Google 쌍; c 1건), top-3 밖 b 0; `t_doe_github_2024` narrowed 3건(2쌍); `d_gonzalez_2023` cautionary 0. weak 라벨 38쌍에서 b 13·c 5(8쌍), all-open 62쌍에서 b 12·c 6(6쌍). dispute별 d_oracle 8/1, d_google_books 4/0, d_walters 1/6.
- 결론: 상위 3 피고 집중은 가용한 복잡도 지표로 설명되지 않고(1,812-node 그래프는 미포함으로 명시), Google Books narrowed 라벨 클러스터이며 Anthropic에는 공유되지 않고, 상태 구성 층화 후에는 살아남지 않음. 5~9쌍 규모라 피고 정체성과 특정 권위 암기(parametric knowledge)는 분리 불가.

### 37-4. 반영 파일·검증

- 신규: `scripts/analyze_weighting_paths.py`·`analyze_loao_instability.py`·`analyze_defendant_complexity.py`, `tests/test_weighting_paths.py`(5)·`test_loao_instability.py`(3)·`test_defendant_complexity.py`(5), `outputs/weighting_paths_summary.{md,csv}`·`loao_instability_summary.{md,csv}`·`defendant_complexity_summary.{md,csv}`.
- 원고: `paper/110-appendix.tex`에 K.9(Table 45–48: `tab:operator_reach`, `tab:stale_paths`, `tab:weigh_label`, `tab:weigh_paths`)·K.10(`tab:loao_decomp`, `tab:loao_gemini_folds`, `tab:loao_conf`, `tab:loao_flips`)·K.11(`tab:cov_balance`, `tab:def_strata`, `tab:def_auth`) 신설; `paper/090-limitations.tex`의 "Unexplained weighting effect"를 "Weighting operator and stale-citation entry paths"로 교체하고 "Split structure"·"Extractor quality"에 분해 결과 추가; `paper/050-experiments.tex` §5.3·§5.4, `070-discussion.tex`, `100-conclusion.tex`, `060-related.tex`를 압축해 본문 Conclusion p8 종료 유지; `000-title.tex`의 중복 `\\\\`(빌드 로그 "There's no line here to end") 수정.
- 문서: `README.md`, `SUPPLEMENTARY_README_EN.md`, `make_supplementary.sh`(세 summary 패턴), `ARR_CHECKLIST.md`(13차), `REVIEWER_ACCEPT_TODO.md`(13차), `SUPPLEMENTARY_CHECKLIST.md`(11차).
- 검증: `pytest -q` **123 passed**; pdflatex 3-pass **39쪽**, Conclusion이 p8(line 670)에서 종료(Limitations p9 시작), Overfull 0, 미정의 참조 0, LaTeX 오류 0; final-mode `aclpubcheck --paper_type long` **All Clear**; `make_supplementary.sh` **123 files**, 텍스트 스캔 0건, 수동 확인 `label_review_sheet.xlsx`(creator=openpyxl만).
- 여전히 남은 외부 자원 의존 항목: 372쌍 원본·예측 복구(P0-1), 독립 법률 전문가 맹검 교차 라벨링(P0-3), GPT-4o 추가 seed 2~4(P1-1), 1,812-node/4,760-edge 그래프 공개, dispute 수 확장(100쌍→수백 쌍). 이번 작업으로는 해결할 수 없음.

# ARR Responsible NLP Research Checklist — VIGIL (ACL 2027)

작성일: 2026-10-23. 이 파일은 논문 빌드에 포함되지 않습니다.
ARR 제출 폼에 그대로 옮겨 적을 수 있도록, 항목별 답·근거 위치·영문 서술 초안을 정리했습니다.
질문 목록은 공식 페이지(aclrollingreview.org/responsibleNLPresearch)에서 가져왔습니다.

**왜 중요한가:** ARR은 관련 질문에 **근거 섹션이나 사유를 체계적으로 제시하지 않은 제출물을 desk reject**합니다.
"No"라고 답해도 되지만, 반드시 사유를 적어야 합니다. "No" 자체는 거절 사유가 아닙니다.

섹션 번호는 현재 빌드(`main.aux`) 기준입니다. Limitations와 Ethical Considerations는 번호 없는 섹션입니다.
본문 §1–§8, 부록은 다음과 같습니다.
A 트리아지·보고서 평가 / B 엣지 추출 / C P2 / D 오류 전파 / E ablation / F 이론·보정·backbone / G 하이퍼파라미터·모델 / H P1 / I 통제 재실험

2026-12-16: B2·B4·C1·C4·D5의 붙여넣기용 문장을 채웠습니다.
2026-12-16 2차(실측 검증): 저장소 산출물·공식 약관·실행 환경 `pip freeze`로 5개 항목을 다시 대조했습니다. 통제 실험 호출 수는 저장된 예측 파일의 호출 기록 합계가 **801회**임을 확인해 원고(App. I, §5.4)와 체크리스트의 901회를 801회로 정정했습니다. 직·간접 근거가 없는 사실(나머지 실험의 API 사용량, Llama-3.1-70B의 GPU 종류·시간)은 추측하지 않고 "로그 미보존"으로 정리했습니다.
2026-12-16 3차(최종 품질 개선): 논문 본문·부록·참고문헌·보충 README의 정합성을 재점검했습니다. 통제 실험 비용을 list price 기준 **about USD 1.12**로 통일하고(281,202×$2.50/M + 41,636×$10/M = $1.119), 통제 실험 표 번호를 **Table 5**(Table 3 → 5)로 바로잡았습니다. 통제 실험의 label-carrying 조건은 Eq. (1)의 수치 가중 $w(\cdot)$가 아니라 프롬프트에 유효성 라벨을 보여 주는 조건임을 초록·서론·§5.4·Discussion·Limitations·결론에서 같은 표현으로 명시했습니다. 보충 zip 안내를 실제 포함 파일(100쌍 확정본)에 맞게 고쳤습니다.
2026-12-16 4차(ACL/ARR 최종 감사·재빌드): Table 5가 `table*` 안에서도 `max width=\columnwidth` 때문에 70%(6.3pt)로 축소되어 있던 것을 `max width=\textwidth`로 고쳐 정상 크기(9pt)로 인쇄되게 했습니다. 초록·서론의 기여 항목이 372쌍 원 파이프라인(소실 전 점추정)과 100쌍 통제 재실험(닫힌 판례 제거가 이득, 프롬프트 라벨 조건은 비재현)을 함께 아우르도록 다듬었고, Limitations에 미국 연방 판례 외로의 전이는 미검증이라고 명시했습니다. RQ1·Limitations의 non-distractor 서술을 100쌍 결과와 모순되지 않게 정리했습니다. 이 작업 환경에 설치한 `pdflatex`(TinyTeX, pdfTeX 1.40.29)로 `main.pdf`를 실제 재빌드해, Conclusion이 8쪽에서 끝나고 Limitations·Ethical Considerations·References·부록이 그 뒤 순서대로 이어지는 것(전체 19쪽), Overfull 0·미정의 참조 0·`??` 0·Type 3 폰트 0·인용 키 52=bib 52·익명성 침해 0을 확인했습니다.
2026-12-16 5차(리뷰어 관점 재점검·라벨 효과 분석): App. I.1(`Why the label-carrying condition loses`)과 I.2(`Scope of the two evaluation sets`)를 신설했습니다. 부록 letter는 그대로이고(I 통제 재실험), 그 아래 subsection만 늘었습니다. Table 5의 수치는 변동 없고, Limitations에 "What the 100-pair set can and cannot stand in for"와 gate 대비 4교정/1파괴(McNemar p=0.38)를 추가했습니다. 빌드 결과는 **21쪽**, Conclusion 8쪽 종료, Overfull 0·`??` 0·미정의 참조 0으로 4차와 동일 기준을 만족합니다.

2026-12-17 6차(제출 직전 정밀 점검): 재현 실험의 stale-citation 이득이 **107건 중 1건(seed 0), seed 1 0건**임을 예측 파일에서 확인해 초록·§5.4·결론의 "removes (every) stale citation"을 "leaves no stale citation(the ungated run produces one)"으로 정밀화하고, Limitations에 "측정되는 것은 닫힌 판례의 검색 집합 제거이지 stale 감소량이 아니며 그 감소는 372쌍 파이프라인에서만 측정된다"를 명시했습니다. 과장 표현 3곳("isolates the gain"→"attributes", PLRE "benchmark"→"task", §5.3 "controlled degradation"→"controlled ablation")을 줄이고, archetype별 재분석(4/5에서 두 seed 모두 full<gate, 1개 동률)을 App. I.1에 추가했습니다. 최종 모드 `aclpubcheck --paper_type long` **All Clear**, 본문 8쪽 종료·22쪽·Overfull 0·익명 유지.

2026-12-18 7차(ACL Best Paper 기준 재정비): 제목을 "Supersession Is Not a Date: Validity-Interval Gating of Legal Precedent for Product–Litigation Risk Entailment"로 바꾸고, 초록·서론·토론·결론을 "supersession is not a date"·"gate the evidence, not the prompt" 두 명제 중심으로 재작성했습니다. Fig. 1(2단 teaser)과 형식 관찰 2개(Observation 1·2)를 추가하고, 오프라인 `analyze_mechanism.py`로 날짜 필터 도달 범위(closed 21/21 pre-query, 제거 11쌍에서 결정 변화 0)와 입력 일치 분해(gate_only 교정 4쌍 중 3쌍이 동일 입력, 실제 제거 20쌍에서는 2결정/seed, 동일 호출 노이즈 1/99·1/100)를 계산해 §5.4·§7·Limitations·App. I.2에 반영했습니다. §5.4 주장은 "consistent with retrieval-time removal, bounded by the audit"로 좁혔습니다. 빌드 **23쪽**, Conclusion 8쪽 종료, Overfull 0·미정의 0·Type 3 0·인용 키 52=bib 52, `creationDate` UTC(Z), 최종 모드 `aclpubcheck --paper_type long` **All Clear**, `pytest` 58 passed, 익명 zip 66 files·식별 문자열 0건.

2026-12-18 8차(프롬프트 일치 대조·다중 모델 교차 검증·CourtListener 감사): P0-2의 프롬프트 혼입을 분리하기 위해 `gate_only_matched`(no-gate와 같은 시스템 프롬프트, 닫힌 passage만 제거)를 GPT-4o seed 0 100쌍(및 seed 1 distractor 20쌍)에서 실행했습니다: F1 0.853 vs 0.857, 1교정/1파괴, 동일 입력 80쌍 변화 0건 → gate_only의 우위(+0.039)는 프롬프트 어휘였습니다. Gemini 3.5 Flash-Lite(seed 0–1, 4조건×100쌍), GPT-OSS-20B(39쌍), GPT-OSS-120B(64쌍, 1조건), Qwen 3.8-27B(75쌍, 1조건)로 교차 검증했고, 모델 간 일치율 81–94%(κ 0.61–0.86), 라벨 표시 효과는 GPT-4o에서만 크게 나타남을 확인했습니다. `audit_courtlistener.py`로 49개 authority를 CourtListener API v4와 대조(39/49 확인, 결정일 38·법원 39·docket 36 일치, 닫힌 판례 9/9 확인, citing graph에서 교체 판결 확인 1/5)했습니다. 빌드 **26쪽**, Conclusion 8쪽 종료, Overfull 0·미정의 참조 0·Type 3 0·인용 키 52=bib 52, 최종 모드 `aclpubcheck --paper_type long` **All Clear**, `pytest` 78 passed, 익명 zip **95 files**·식별 문자열 0건.

2026-12-18 9차(CourtListener 감사 서지 불일치 4건 원문 검증·교정): 감사의 P2-7 4건을 판례 원문 PDF·공식 docket으로 대조해 교정했습니다. ① `t_tremblay_2024`는 23-cv-03223-AMO(Dkt. 104)와 23-cv-03416-AMO(Dkt. 32)를 함께 처리한 2024-02-12 단일 주문(716 F. Supp. 3d 772; CourtListener는 *Silverman* cluster 9611429와 *Tremblay* cluster 9611445로 중복) → registry docket에 두 사건번호 명시. ② `t_fox_2018` docket `Nos. 15-3885(L), 15-3886(XAP)`(2d Cir. 공식 PDF). ③ `p_patel_2019` docket `No. 18-15982`(17-16783은 *hiQ Labs v. LinkedIn*). ④ `d_garcia_2025`는 2025-05-20 서명·2025-05-21 Dkt. 115 엔트리(785 F. Supp. 3d 1157) → decision_date `2025-05-21`, verification의 Dkt. 122를 115로 정정. `build_plre_100.py`·`apply_label_review.py`로 100쌍 passage 메타데이터(labels·notes 보존)와 `subset39.jsonl`을 동기화하고, `audit_courtlistener.py`의 캐시 재검증·md 출력을 보완해 재실행(39/49 확인, 결정일·법원·docket 모두 39/39), `test_courtlistener.py` 기대값·회귀 테스트 추가(총 79 tests), Limitations·App. I(`tab:cl_summary`)·README·REVIEWER_ACCEPT_TODO·REVIEW_TODO §35 갱신. 빌드 **27쪽**, Conclusion 8쪽 종료, Overfull 0·미정의 참조 0·Type 3 0·인용 키 52=bib 52, 최종 모드 `aclpubcheck --paper_type long` **All Clear**, `pytest` 79 passed, 익명 zip **95 files**·식별 문자열 0건.

2026-12-19 10차(Top-tier 리뷰 기반 연구가치·기여도 심층 보강): 채택률 20% 이하 Top-tier 리뷰(64/100, Probably reject; 근거 타당성 16/30)가 지적한 100쌍 대체셋 규모, `gate_only_matched` 제거 이득 없음(0.853 vs. 0.857), 기존 gate-only 우위(0.902 vs. 0.851)의 프롬프트 문구 효과, GPT-4o/Gemini 라벨 효과 방향 상반, CourtListener 1/5를 정면으로 다루어 논문의 중심을 `supersession is not a date`(Observation 1, Propositions 1–2)와 `a gate is not a prompt`(Observation 2, Corollary 1)로 재구성했습니다. 제목을 "Supersession Is Not a Date, and a Gate Is Not a Prompt"로 바꾸고 초록·서론·§2·§3.2·§3.4·§5.4·§7·§8을 다시 썼습니다. 커밋된 100쌍과 예측만으로 계산하는 오프라인 분석 `scripts/analyze_error_anatomy.py`(+`tests/test_error_anatomy.py`, `outputs/error_anatomy.{md,csv}`)를 추가해 ① 21개 closed passage 분포(20쌍·9 doc_id·5 판결·20/21 1순위·21/21 query 이전·전부 stale distractor·4개 archetype) ② 25개 full run의 TP/FP/FN/TN·stale/unseen 인용(2,597건 중 8건 stale, gated/matched는 0) ③ GPT-4o 라벨 유발 오탐 7/9(약한 라벨 4/5, 전부 open 3/4)와 두 층 모두에서의 additive shift, Gemini 1/6 ④ 4개 모델 계열 공통 64쌍 만장일치 50/50 정답·다수결 60/64·14개 불일치 모두 오류 ⑤ P2 추출 오류 비대칭(누락 33/162 vs 행동변경 오탐 7/156)과 Prop 2 경계 24.9% vs 관측 12% 오류(부록 B·C·K.5)를 본문과 부록에 반영했습니다. 검증: `pytest -q` **83 passed**, `pdflatex` 3-pass **30쪽**, 본문 **Conclusion이 8쪽(line 667)에서 종료**(Limitations는 같은 쪽 line 668 시작), **Overfull 0**, 미정의 참조 0, `??` 0, 최종(final) 모드 `aclpubcheck --paper_type long` **All Clear**, 익명 zip **99 files**·식별 문자열 0건.
2026-12-19 11차(Top-tier 리뷰 74/100 탈락 대응: CourtListener 원문 대조·짝지은 추론·신규성 프레이밍 강화): 리뷰가 감점한 세 지점을 커밋된 데이터와 무료 공개 법률 DB만으로 보강했습니다. ① CourtListener: API citation graph에는 닫힌 판결 5건 중 1건(Oracle)만 closing edge가 있었으나, CourtListener 공개 opinion page 원문을 직접 판독해 4/5의 closing event를 확인했습니다(Andersen 2024-08-12 같은 docket order가 "October 2023 Order"(Dkt. 117)를 인용하고 DMCA claims를 DISMISSED WITH PREJUDICE; 2d Cir. Fox News 2018이 "reverse[s] the order of the district court"; SCOTUS Gonzalez 2023 per curiam이 "2 F. 4th 871, vacated and remanded"). 나머지 1건(Raw Story)은 정식 supersession이 아니라 같은 법원(S.D.N.Y.) The Intercept의 상반 standing 판단이고 두 판결은 서로 인용하지 않습니다. citation graph가 빠진 이유도 원문에서 확인(재판부가 slip-opinion 이름·docket으로 지칭, 스캔본의 23개 추출 authority에 124 F. Supp. 3d 325 부재, '2 F. 4th 871' 표기로 추출 누락). `scripts/verify_courtlistener_primary.py`(+`tests/test_courtlistener_primary.py`, `outputs/courtlistener_primary_verification.{json,md}`) 추가, 부록 L·Table 39–40·Limitations·초록·§1·§2·§6·§7 갱신. ② 통계: `scripts/analyze_inference.py`(+`tests/test_inference.py`, `outputs/inference_summary.{md,csv}`)로 exact McNemar, Clopper–Pearson 승산비 CI, paired bootstrap(ΔF1·Δaccuracy·ΔYES율), 모델–seed 복제를 합친 층화 pooled 검정, archetype별 오류 분해, 25개 full run 요약을 추가했습니다. pooled matched removal 3 교정/6 파괴(p=0.51, ΔF1 −0.015 [−0.043,+0.009]) vs announced gate-only prompt 16/3(p=0.004, +0.052 [+0.015,+0.091]); GPT-4o 라벨 16 YES-shift vs 3(p=0.004, ΔF1 −0.108 [−0.164,−0.057]) vs Gemini 9/8(p=1.0); archetype별 GPT-4o 라벨 유발 오탐 4/5 archetype(7·9), matched removal 변화는 2쌍에만. 부록 K.6(Table 37–38)·§5.4·§7·Limitations 반영. ③ 신규성: §1·§2·§3.3·§7에서 temporal RAG/날짜·버전 필터와 대비해 **관계형 치료 간선(relational treatment-edge) 유도 유효구간 `[s_v,e_v(t))`**와 검색 시점 게이트 vs 프롬프트 라벨 비대칭을 전면에 세우고, 규제·표준 코퍼스로의 일반화와 평가 방법론("validity belongs in the retrieval operator")을 명시했습니다. 검증: `pytest -q` **99 passed**, `pdflatex` 3-pass **32쪽**, **Conclusion이 8쪽(line 672)에서 종료, Limitations는 9쪽(line 673)에서 시작**, **Overfull 0**, 미정의 참조 0, `??` 0, 최종(final) 모드 `aclpubcheck --paper_type long` **All Clear**, 익명 zip **107 files**·식별 문자열 0건.

---

## A. 모든 제출물

| 항목 | 답 | 근거 위치 | 비고 |
|---|---|---|---|
| A1 한계 서술 | Yes | Limitations | |
| A2 위험 논의 | Yes | Ethical Considerations ("Risks of misuse and over-reliance", "Decision-support boundary") | |

## B. 과학적 산출물(artifact)

| 항목 | 답 | 근거 위치 | 비고 |
|---|---|---|---|
| B1 출처 인용 | Yes | §3.2, §3.4, §5.1, §6, App. G, H | CourtListener, CAP, CONAN, LegalBERT, bge, Llama-3.1, BM25 |
| B2 라이선스·이용 조건 | Yes | Ethical Considerations ("Data governance", CAP·CONAN 문장), App. H (P1) | CAP 데이터·메타데이터는 CC0 1.0; CONAN은 미 연방정부 저작물(17 U.S.C. §105)·Library of Congress 재이용 정책(CC0 1.0). 공식 페이지에서 확인(아래) |
| B3 의도된 용도 | Yes | Ethical Considerations ("Data governance": research use, not automated legal decisions; P2 citator under institutional subscription) | |
| B4 개인정보·불쾌 콘텐츠 | Yes | Ethical Considerations ("Data governance": party/counsel names from public filings, no other personal information; 별도 유해 콘텐츠 필터 미적용 문장), §4.1, §4.3 | 공개 미국 법원 기록. 별도 유해·불쾌 콘텐츠 필터 코드·로그는 저장소에 없음. 라벨 검토 메모 29건은 모두 법적 효력 확인용이고 내용상 문제 제기 없음 |
| B5 산출물 문서화 | Yes | §4.1, Table 2, Limitations ("Extractor quality…": U.S.-federal, large-defendant skew) | |
| B6 통계·분할 | Yes (부분) | §4.1, Table 2, §5.1, §4.3 | held-out 372쌍 파일은 소실되어 재계산 불가. 100쌍 대체 셋의 라벨은 저자 검토·확정(100/100, 2026-12-15, §4.3) |

**B2 초안 (붙여넣기용, 2026-12-16 공식 약관 확인):** "The P1 pilot uses opinions from the Caselaw Access Project (CAP) and the Constitution Annotated table of overruled U.S. Supreme Court decisions. Under CAP's Terms of Use (effective March 13, 2024), CAP caselaw data and metadata are released under the CC0 1.0 Public Domain Designation; Harvard's non-binding community norms request attribution and that improvements be shared on the same terms. The Constitution Annotated is a U.S. Government work prepared by the Library of Congress under 2 U.S.C. § 168 (2022 edition, U.S. Government Publishing Office), is not subject to copyright in the United States under 17 U.S.C. § 105, and Library of Congress policy makes its U.S. Government works available for worldwide use and reuse under CC0 1.0. We use both sources only for research and do not redistribute the CAP corpus or the Constitution Annotated; we plan to release only derived pilot artifacts (masked queries, relevance judgments, gold closures, corpus identifiers, and a scorer), attributing CAP as a source where feasible."

**확인한 공식 출처 (2026-12-16):**
- `https://case.law/terms/` — Terms of Use, Effective March 13, 2024. "License to Caselaw Data and Metadata": Harvard makes caselaw data and metadata on the site available for public use under the **CC0 1.0 Public Domain Designation**; CC0 disclaims warranties; Harvard imposes no legally binding conditions on access to the metadata and requests two Community Norms — attribution to Harvard University and the Caselaw Access Project where feasible, and making the data and improvements freely available on the same terms. Site text other than the Caselaw Data is CC BY-SA 4.0; site source code is MIT. (페이지가 JavaScript로 렌더링되어 `web_fetch`에는 빈 응답이었고, 페이지가 불러오는 `https://case.law/templates/cap-terms-page.js`에서 조항 원문을 확인했습니다.)
- `https://lil.law.harvard.edu/blog/2024/03/26/transitions-for-the-caselaw-access-project/` — 2024-03-26 Harvard Library Innovation Lab 공지: 기존 Ravel/LexisNexis 접근 제한이 만료되어 데이터가 "fully released without restriction on access or use" 되었고, 검색·API는 2024-09-05에 종료되어 CourtListener가 제공하며 벌크 데이터는 `static.case.law`에 남아 있습니다.
- `https://constitution.congress.gov/about/constitution-annotated/` — 2 U.S.C. § 168에 따라 Librarian of Congress가 Constitution Annotated를 편찬·갱신; 가장 최근 bound edition은 2022년판(S. Doc. No. 117-12, U.S. Government Publishing Office).
- `https://www.loc.gov/legal/understanding-copyright/` 및 `https://www.loc.gov/legal/` — 미 연방정부·Library of Congress 직원이 직무상 작성한 저작물은 미국 내에서 저작권 보호를 받지 않으며(public domain), Library of Congress는 별도 표시가 없는 한 자사 U.S. Government works를 전 세계적으로 이용·재이용할 수 있도록 **CC0 1.0 Universal**로 제공합니다. 상위 법적 근거: 17 U.S.C. § 105(`https://uscode.house.gov/us/usc/t17/s105/`).
- Ethics "Data governance"에 CAP·CONAN 이용 조건과 재배포 범위를 요약한 문장을 추가했습니다.
- **남은 확인:** 실제로 공개할 P1 산출물이 위 "derived pilot artifacts" 목록과 다르면 Ethics와 B2 문장을 그에 맞게 고치십시오.

**B4 초안 (불쾌 콘텐츠, 붙여넣기용, 2026-12-16 대조):** "Records are public U.S. court filings and decisions on AI-related litigation. The records contain the names of parties and counsel as they appear in those filings, and we collect no other personal information; news items are represented only by links and derived metadata. The data we plan to release consist of docket metadata and summaries (machine-generated summaries for VIGIL-Dataset and author-written holding summaries for the 100-pair replacement set). We did not apply a dedicated offensive-content filter; the 29 reviewer notes recorded during the December 2026 label review concern legal validity only (e.g., confirming that a stale distractor or narrowed authority was correctly discounted) and none reports a content concern. Because the source records are public litigation filings, they may contain offensive or sensitive language from the underlying filings."

**B4 근거 대조:** `plre_test_100.confirmed.jsonl`의 passage는 실제 판결문 전문이 아니라 필자가 쓴 1~2문장 판결 요지 요약이며, 사건명·법원·docket·결정일은 실제 공개 미국 판례·명령 49건의 값입니다(`data/README_DATA.md`, `data/authorities_2020_2025.csv`). `label_review_sheet.csv`의 `reviewer_notes` 29건은 stale distractor 20건, narrowed top passage 8건, cautionary 1건에 대한 효력 확인뿐이고 내용상 불쾌·유해 문제는 없습니다. 저장소 스크립트·문서 전체 검색에서 유해·불쾌 콘텐츠 필터 구현이나 실행 로그는 발견되지 않았습니다. Ethics "Data governance"에 공개 기록 성격과 별도 필터 미적용 문장을 추가했습니다.
→ **남은 확인:** 비공개 원 논문 파이프라인에서 별도 콘텐츠 심사를 했다면 그 사실을 반영해 문장을 고치십시오. 공개 저장소만으로 확인할 수 없는 유일한 부분입니다.

## C. 계산 실험

| 항목 | 답 | 근거 위치 | 비고 |
|---|---|---|---|
| C1 파라미터 수·총 연산량·인프라 | **No (부분)** | App. G ("Models, compute, and software"), §5.4, App. I ("Citations of unseen identifiers and cost"), App. F | 통제 실험 **2 seed 합계 1,601호출**(seed 0 = 801, seed 1 = 800; 이전 901 표기는 정정됨), 입력 562,439 / 출력 83,545 토큰, list price 약 $2.24(seed 0 $1.12 + seed 1 $1.12). 추가 실행(2026-12-18): **1,137호출** — GPT-4o 프롬프트 일치 게이트 120회(37,280토큰, 약 $0.12 list), Gemini 3.5 Flash-Lite 800회(297,278토큰, 무료 할당), GPT-OSS-20B 78회(39,650토큰), GPT-OSS-120B 64회(35,454토큰), Qwen 3.8-27B 75회(31,974토큰) — 합계 **2,738호출 / 입력 954,287 / 출력 133,333 토큰 / list 약 $2.36**(OpenRouter 실청구는 잔여 크레딧 소진으로 추가 실행 중단). 예측 파일의 호출별 usage 합계와 일치. 나머지 실험의 API 사용량·GPU 시간·하드웨어는 **로그 미보존**. Llama-3.1-70B는 파라미터 수(70B)만 보고 |
| C2 실험 설정·하이퍼파라미터 | Yes | §5.1, App. G (Table: hyperparameters; "Runs and seeds") | 임계값은 validation으로 튜닝, `w(·)`는 고정 schedule |
| C3 기술통계(오차 막대 등) | Yes (부분) | Limitations ("Statistical uncertainty"), §5.4 Table 5, App. I, App. F, App. E | 372쌍 비교는 여전히 점추정이고 CI 없음. 100쌍 통제 실험은 paired bootstrap 95% CI 보고(Table 5, App. I). P0 CI 항목은 100쌍에 대해 완료, 372쌍에는 불가(파일 소실) |
| C4 사용 패키지·설정 | Yes (부분, 실측 목록 확보) | App. G, `experiments/plre_reexperiment/requirements.txt`, `experiments/plre_reexperiment/requirements-lock.txt` (신규) | 통제 재실험 환경 Python 3.12.16의 `pip freeze` 고정 버전을 lock 파일로 커밋. BM25·re-ranker·conformal 구현·패키지는 저장소에 없음 |

**C1 사유 초안 (붙여넣기용, 2026-12-16 실측 대조):** "Parameter counts are reported for the open model (Llama-3.1-70B; App. G). GPT-4o and the OpenAI embedding model are accessed through an API, and the provider does not disclose their parameter counts. The controlled single-call re-run of Section 5.4 (100 pairs, six conditions) was run at two decoding seeds and made 1,601 API calls (801 at seed 0 and 800 at seed 1: 100 for each of the five inference conditions, one regeneration for the post-hoc filter at seed 0, and 300 for the three B5 iterations per seed), with 562,439 prompt tokens and 83,545 completion tokens, about USD 2.24 at the snapshot's list price (App. I). A prompt-matched gate control (120 GPT-4o calls, 37,280 tokens, about USD 0.12 at list price) and a cross-model check (800 Gemini 3.5 Flash-Lite calls and 217 open-weights calls on free-tier quotas, 404,356 tokens) add 1,137 calls and 441,636 tokens (App. I). For the remaining experiments (the multi-step pipeline, severity triage, report ratings, and the Llama-3.1-70B run), no usage or hardware logs are preserved in the released repository, so total API calls, tokens, GPU type, and GPU hours cannot be reported."

**C1 검증한 근거:**
- `experiments/plre_reexperiment/outputs/metrics_seed0.txt`에는 F1·stale·bootstrap CI만 있고 토큰·비용·호출 수 필드는 없습니다.
- 같은 폴더의 `outputs/preds_*_seed0.jsonl`에 호출별 usage가 남아 있습니다: 4개 추론 조건(`vigil_full`, `gate_only`, `vigil_no_gate`, `date_filter`) 각 100회 + `posthoc_filter` 100회 + 재생성 1회 + B5 `history` 3회×100 = **801 호출**. `tokens_in`/`tokens_out` 합계는 비-B5 154,038 / 15,676, B5 127,164 / 25,960 → 합계 **281,202 prompt / 41,636 completion**으로 원고·App. I와 정확히 일치합니다.
- 원고 App. I과 §5.4의 901호출은 6개 조건×100 + 재생성 1 + B5 300을 이중 계산한 산술 오류였습니다. 두 곳을 801회로 정정했습니다.
- 비용: gpt-4o-2024-08-06 list price($2.50/M prompt, $10/M completion) 기준 seed 0 = 281,202×2.50e-6 + 41,636×10e-6 = **$1.119**(약 $1.12), seed 1 = 281,237×2.50e-6 + 41,909×10e-6 = **$1.122**, 합계 **$2.2415**(약 $2.24)이며, 원고와 이 체크리스트 모두 list price 기준으로 통일했습니다. 실행 당시 OpenRouter 실청구는 seed 0 약 $1.11, seed 1 **$1.1002**(임시 키 `vigil-extra-seeds` 사용액)였으나, 청구 원장 파일 자체는 저장소에 보관하지 않았습니다.
- 저장소 전체(`paper/`, `experiments/`, `tool/*.zip`, `scripts/`, `README*`, `.venv` 제외)에서 `Llama|70B|GPU|A100|H100|V100|vLLM|runtime|hours|cost|budget` 검색: GPU 종류·GPU 시간·런타임 로그는 0건. Llama-3.1-70B 근거는 App. G·App. F의 "70B parameters", `bge-large`, "mean over five runs"뿐입니다.
- 나머지 실험의 API 호출·토큰·GPU 시간은 **로그 미보존**(저장소에 기록 없음)으로 정리했습니다. 저자 쪽에 별도 로그가 있으면 해당 수치로 교체하십시오.
- **seed 1 재실행 및 multi-seed 집계(2026-12-16 추가):** `outputs/preds_*_seed1.jsonl`(6개 조건 × 100쌍)의 usage 합계는 281,237 prompt / 41,909 completion, 호출 800회(seed 1에서는 post-hoc 재생성 0건)입니다. `outputs/metrics_seed1.txt`는 seed 1 점추정과 2-seed 평균±표준편차를, `outputs/metrics_multiseed.txt`(`scripts/multi_seed_summary.py`)는 조건별 seed 0·1 F1, 평균±표준편차, seed별 `vigil_full` 대비 차이를 담습니다. 2-seed 평균 F1은 gate_only 0.902±0.007, B5 0.889±0.007, date_filter 0.870±0.000, post-hoc 0.863±0.006, no gate 0.851±0.006, `vigil_full` 0.795±0.011입니다.
- **보충자료 공개 범위(2026-12-16 변경):** 위 예측·집계 파일과 `label_effect_seed{0,1}.{md,csv}`, `error_analysis_seed0.{md,csv}`를 익명 zip에 포함하므로, C1의 호출·토큰 수치는 리뷰어가 zip 안에서 직접 재계산할 수 있습니다.

**C3 사유 초안:** "The tables built on the 372-pair held-out set are point estimates without confidence intervals (Limitations, 'Statistical uncertainty'); that file and its per-instance predictions were lost to a hardware failure. A 100-pair replacement with author-reviewed, confirmed labels (100/100) is included, and the single-call controlled re-run on it (\S5.4, App. I) reports paired bootstrap 95% CIs and a non-distractor subset. At seed 0 gate only reached F1 0.896 against 0.857 ungated, while the label-carrying condition fell to 0.806; a prompt-matched control that keeps the no-gate system prompt and drops only closed passages gives no removal gain (0.853 vs. 0.857, one correction and one break), and a cross-model check on Gemini 3.5 Flash-Lite, GPT-OSS and Qwen shows no consistent removal gain and a model-dependent label effect (App. I)."
→ 372쌍 CI는 파일 복구 없이는 불가. 100쌍 CI는 완료.

**B6 사유 초안:** "Splits are stratified by year and litigation type (cases) or by product archetype and year (PLRE). The original 372-pair PLRE test file was lost to a hardware failure. The replacement 100-pair set (20 pairs per archetype, 20 stale-authority distractor pairs) carries an author-reviewed, confirmed label per row (100/100) and is reported separately from the original point estimates as a small, single-reviewer controlled re-run."

**C4 패키지·환경 (2026-12-16 실측):** 저장소에 있는 의존성 파일은 `experiments/plre_reexperiment/requirements.txt` 하나이며 `openai>=1.40.0`, `numpy>=1.24.0`, `pytest>=7.0` 세 줄뿐입니다(`pyproject.toml`·`setup.py`·`setup.cfg` 없음). 통제 재실험에 사용한 `.venv`(gitignore 대상)에서 `pip freeze`를 떠 **`experiments/plre_reexperiment/requirements-lock.txt`**로 저장했습니다:
`Python 3.12.16` — `openai==3.69.1`, `numpy==2.5.5`, `pytest==9.2.0` 및 전 이행 의존성: `annotated-types==0.8.0`, `anyio==4.16.0`, `h11==0.16.0`, `httpcore2==2.18.1`, `httpx2==2.18.1`, `idna==3.22`, `iniconfig==2.3.1`, `jiter==0.19.0`, `packaging==26.4`, `pluggy==1.7.0`, `pydantic==2.14.4`, `pydantic_core==2.50.5`, `Pygments==2.21.0`, `sniffio==1.3.1`, `truststore==0.10.5`, `typing-inspection==0.4.5`, `typing_extensions==4.16.0`.
- `openai`는 `scripts/llm_client.py`, `numpy`는 `scripts/compute_metrics.py`·테스트, `pytest`는 테스트에서 씁니다.
- 라벨 검토 워크북 읽기·쓰기(`scripts/export_label_review.py`, `scripts/build_plre_100.py`)는 선택적으로 `openpyxl`을 쓰며, 시스템 Python에 `openpyxl 3.1.5`가 설치되어 있습니다. `.venv`와 `requirements.txt`에는 없고 통제 재실험(추론·채점)에는 쓰이지 않습니다.
- **BM25·neural re-ranker·conformal calibration:** 저장소 코드·의존성 파일에 구현이나 패키지명·버전이 없습니다. 논문 본문·부록에 나오는 것은 인용과 서술뿐입니다(BM25: Robertson & Zaragoza 2009 인용, `bge-small-en-v1.5`/`bge-large`, RECAP 미세조정 LegalBERT, conformal risk control은 Angelopoulos 등의 방법 인용). 재실험 툴킷 README에는 scikit-learn을 의존성에서 제거했다는 기록만 있습니다. 따라서 이 부분은 추측으로 채우지 않았고, App. G 서술 범위를 유지합니다.

**C4 초안 (붙여넣기용):** "The supplementary evaluation scripts' requirements are listed in requirements.txt and pinned with exact versions in requirements-lock.txt (Python 3.12.16; openai 3.69.1, numpy 2.5.5, pytest 9.2.0, and their transitive dependencies). The full pipeline's BM25/neural re-ranker, embedding and LegalBERT models, and conformal-calibration code are not part of the released scripts, and their package versions are not recorded in the repository."
→ **남은 확인:** 원 파이프라인의 BM25·re-ranker·conformal 구현 패키지·버전은 저자만 알 수 있어 저장소에 적지 않았습니다. 제출 전에 원 코드 환경의 버전을 확인해 App. G에 추가하거나, 위 초안처럼 "저장소에 기록 없음"으로 제출하십시오.

## D. 사람 주석자

| 항목 | 답 | 근거 위치 | 비고 |
|---|---|---|---|
| D1 지시문 전문 | **No** | §4.2, Ethical Considerations ("Annotators and raters") | 가이드라인은 데이터셋과 함께 공개할 예정이며(원고에 "공개 예정"으로 명시), 논문에는 싣지 않음 |
| D2 모집·보상 | Yes | Ethical Considerations ("Annotators and raters": institutional staff within regular paid duties) | |
| D3 동의 | Yes | Ethical Considerations ("Annotators and raters": written task description, verbal consent recorded) | |
| D4 윤리 심의 | Yes | Ethical Considerations ("Annotators and raters": determined not to be human-subjects research under institutional policy) | |
| D5 주석자 인구통계 | **No** | Ethical Considerations ("Annotators and raters") | 인구통계 미수집(참가자 정보는 기관 고용 상태뿐). 판정 3인·보고서 평가 2인의 소규모 그룹이라 특성 보고 시 식별 우려. 100쌍 대체 셋 라벨은 독립 주석자가 아닌 저자의 단일 검토(§4.3, §5.4)로 별도 보고 |

**D1 사유 초안:** "The full annotation guidelines, including the task description given to annotators, will be released with the dataset upon publication."

**D5 사유 초안 (붙여넣기용, 생략 사유):** "We do not report demographic information about annotators or raters because it was not collected: the only participant information recorded was institutional employment status, and the work consisted solely of labeling public court documents (Ethical Considerations, 'Annotators and raters'). The groups are small—three legal research specialists who adjudicated labels and two specialists who rated reports—and all are staff of the authors' institution, so reporting characteristics such as country or years of experience could identify them. The 100-pair replacement set used in the controlled re-run was labelled and reviewed by the authors from the public record (single reviewer) rather than by these independent annotators, and it is reported separately as a small, author-reviewed result (§4.3, §5.4)."

**D5 논문 서술 대조:** §4.2(400건 층화 표본, 3인 독립 검토), App. G("Report ratings": 2인, 75개 보고서), Ethics("Annotators and raters": 3인 판정·2인 평가, 기관 직원, 유상 정규 업무, 서면 과제 설명 후 구두 동의 기록, 기관 정책상 IRB 면제 결정, 참가자 개인정보는 기관 고용 상태 외 수집 없음). 100쌍 대체 셋은 §4.3·§5.1·Limitations에서 "labels were assigned by the authors from the public record rather than by independent annotators… reviewed by their authors and confirmed (100/100)… small, single-reviewer result"로 기술되어 있어 초안과 일치합니다. ARR double-blind 익명성 유지를 위해 기관명·국명·저자명은 쓰지 않았고, 기존 Ethics의 "the authors' institution" 범위를 넘지 않았습니다.

## E. AI 도구 사용

| 항목 | 답 | 근거 위치 |
|---|---|---|
| E1 AI 도구 사용 공개 | Yes | Ethical Considerations ("Use of AI assistants") |

---

## 제출 전 저자 할 일 요약

1. **C1 (확인·정정 완료, 남은 것은 저자 로그):** 통제 실험분은 **801호출, 281,202 / 41,636 토큰, about USD 1.12 (list price)**로 저장된 예측 파일과 대조해 원고(App. I·§5.4)를 정정했습니다. 나머지 실험의 API 호출·토큰, Llama-3.1-70B의 GPU 종류·시간은 저장소에 **로그 미보존**입니다 — 저자 쪽에 로그가 있으면 제출 전에 추가합니다.
2. **B2 (완료):** CAP·CONAN 공식 이용 조건을 확인했고(Ethics "Data governance"에 한 문장 추가), B2 초안을 확정 문구로 바꿨습니다.
3. **D5 (완료):** 인구통계는 수집하지 않았고 소규모·기관 직원 식별 우려로 생략하는 사유를 적었습니다. 100쌍 대체 셋의 저자 단일 검토를 구분해 명시했습니다.
4. **C4 (완료):** 통제 재실험 환경의 고정 버전을 `requirements-lock.txt`로 커밋하고 App. G에 반영했습니다. 원 파이프라인의 BM25·re-ranker·conformal 패키지는 저장소에 없어 저자 확인 항목으로 남겼습니다.
5. **C3:** ~~P0 bootstrap CI를 마치면 답을 "Yes"로 갱신합니다.~~ **완료(2026-12-16):** 100쌍 통제 실험에 paired bootstrap 95% CI를 넣었습니다(Table 5, App. I). 372쌍 표는 파일 소실로 점추정 유지.
6. **라벨 확인(2026-12-15 추가, 완료):** 100쌍 라벨은 저자 검토로 100/100 확정되었습니다. 결과는 "author-reviewed, single-reviewer, 100 pairs"로만 표기합니다.
7. **재현성(2026-12-15 추가):** 372쌍 held-out 파일과 예측값이 소실되었습니다(§4.3). 논문의 점추정을 재계산할 계획이 없다면 재현성 항목에 그 사실과 100쌍 대체 셋의 지위를 그대로 적으십시오.
8. **AI 사용 공개(2026-12-16 갱신):** 보충 스크립트가 이제 논문 데이터(100쌍)로 실행되었으므로 Ethics의 "실행된 적 없음" 문장을 "authors' direction으로 실행, 그 결과는 §5.4/App. I에서만 나옴"으로 바꿨습니다. 제출 전에 이 표현을 다시 확인하십시오.
9. **pdflatex 빌드(완료, 2026-12-16 5차):** `pdflatex`로 확인했습니다: (a) 오류 0 · Overfull 0 · 미정의 참조 0 · `??` 0, (b) Conclusion이 8쪽 마지막 줄에서 끝나고 Limitations 9쪽·Ethical Considerations 11쪽·References 12쪽·부록 순서가 이어짐(총 21쪽), (c) Table 5는 정상 크기(9pt)로 인쇄되고 초록은 약 215단어이며 PDF Author/Title 메타데이터는 비어 있음(익명). 남은 메시지는 부록 표의 float 배치 경고뿐입니다.
10. **100쌍 모델 예측 공개 여부(저자 결정):** `outputs/preds_*_seed0.jsonl`을 보충자료에 넣으면 리뷰어가 Table 5와 App. I.1을 직접 재계산할 수 있습니다. 공개하려면 `.gitignore`, `make_supplementary.sh`, §4.2 문장을 함께 수정해야 하므로 이번에는 보류했습니다(§30-6-2). → **2026-12-17 기준 공개 완료**: 두 seed 예측·집계·label_effect md가 익명 zip에 들어 있고, §4.2가 그 사실을 적고 있습니다.
11. **제출 직전 남은 항목:** `paper/REVIEWER_ACCEPT_TODO.md`(P0/P1/P2)를 그대로 볼 것. P0는 저자만 해결할 수 있습니다(372쌍 재구축·재실행, 방향 수용 결정, 외부 맹검 재검토).

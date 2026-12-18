# VIGIL — ACL/ARR 리뷰어 관점 남은 항목 (P0/P1/P2)

작업 기준: `origin/main` (2026-12-18, ACL Best Paper 기준 재정비 후).
이 파일은 **저자 결정·추가 실험·외부 검토가 필요한 항목만** 모은 실행 목록입니다.
이번 점검에서 직접 고친 내용과 근거는 `REVIEW_TODO.md` §33에, 제출 폼용 문구는 `ARR_CHECKLIST.md`에 있습니다.

판정 요약: **Borderline / Weak Reject.** 이번 작업으로 핵심 테제("Supersession Is Not a Date", "gate the evidence, not the prompt")·형식 관찰 2개·Fig. 1·입력 일치(input-matched) 메커니즘 감사를 넣어 논문의 서사와 방법론적 정직성은 Best Paper 후보 수준으로 끌어올렸습니다. 다만 P0-1(372쌍 재현 불가), P0-3(독립 라벨 adjudication 없음), 그리고 이번 감사에서 더 선명해진 P0-2(재현 실험의 gate_only 이득 상당 부분이 프롬프트/디코딩 변동)가 남아 있는 한 Accept 확률은 여전히 낮습니다.

## P0 — 없으면 reject 위험

| # | 사유 | 현재 원고 상태 | 남은 주체·해결책 |
|---|---|---|---|
| P0-1 | 핵심 정량 결과(Table 3·4: 0.72→0.78, 12.7%→4.1%)가 2025년 계산값이고 held-out 372쌍 파일·예측이 소실 | 초록·§4.3·Limitations("Recoverability of the held-out set")·App. I.3에 명시 | **저자**: 372쌍 재구축 후 파이프라인 재실행(완전 해결). 이번 리뷰 주기 내 불가 |
| P0-2 | 재현되는 100쌍 실험의 해석 한계가 더 커짐: (a) gate_only vs no gate의 교정 4쌍 중 3쌍(seed 0), 5쌍 중 3쌍(seed 1)이 **보여 준 passage가 동일한 80쌍**에서 나왔고, (b) 실제로 닫힌 passage가 제거된 20쌍에서는 seed 0 1교정/1파괴, seed 1 2교정/0파괴, (c) 동일 호출 반복의 디코딩 변동이 seed별 99/100쌍 중 1쌍, (d) 날짜 필터는 닫힌 passage 21개(9개 authority, 20쌍) 중 0개에 도달(모두 쿼리 이전 결정)하고 제거한 11쌍에서 결정 변화 0건 | §5.4 "Gate only"/"Date filter" 단락, §7 Discussion, Limitations("Input-matched audit and the date filter"), App. I.2 Table 24–26에 모두 수치와 함께 명시. 주장을 "consistent with, not a clean measurement of, retrieval-time removal"로 축소 | **저자**: (1) gate_only와 **같은 시스템 프롬프트**를 쓰되 passage만 닫힌 것 제외 여부를 바꾼 조건으로 재실행(프롬프트 혼입 분리), (2) seed 2~4 추가(약 $1.1/seed). 372쌍 파이프라인의 방향 자체는 Table 4 점추정으로만 남음 |
| P0-3 | 100쌍 라벨이 저자 제안→저자 확정(100/100)으로 독립 adjudication 없음 | §4.3, Limitations("What the 100-pair set can and cannot stand in for") | **저자**: 100쌍 중 30~50쌍을 외부·맹검 2인 재검토(가장 효과 큰 한 걸음) |
| P0-4 | 재현 실험의 stale-citation 이득이 seed 0에서 107건 중 1건, seed 1 0건 | 초록·§5.4·Limitations·결론에 "leaves no stale citation(the ungated run makes one)"로 고정 | 해결(서술). 실측 강화는 P0-1과 동일 |

## P1 — 점수를 크게 올림

| # | 사유 | 현재 원고 상태 | 남은 주체·해결책 |
|---|---|---|---|
| P1-1 | 통계력: 30 positive, seed 2개, 스냅샷 1종, 동일 호출 변동 1/99~1/100 | Limitations("Statistical uncertainty", "Input-matched audit") | **저자**: seed 2~4 추가. 단 CI는 쌍 단위라 효과 제한적 |
| P1-2 | κ = 0.71(§5.2)의 산출 대상이 원고에 서술되지 않음 | Limitations에서 "§5.2가 보고하는 κ"로만 표기 | **저자 확인**: 실제 산출 대상(쌍 라벨 3인 일치인지 여부) |
| P1-3 | 일반화: 미국 연방 판례·archetype 5종·상위 3 피고 41.3%, dispute-blocked split·leave-one-archetype-out 미실시 | Limitations("Split structure", "Extractor quality...") | **저자**: dispute-blocked 재분할, leave-one-archetype-out |
| P1-4 | 372쌍에서 date filter·non-distractor subset 미실시(100쌍에서만 수행) | Limitations("Baselines not evaluated on PLRE", "Distractor composition")·App. I.2 | **저자**: P0-1 재구축 후 동시 수행. 100쌍에서는 날짜 필터의 구조적 무력함(닫힌 passage 0개 제거)과 non-distractor 80쌍의 차이가 동일 입력 3쌍에서 옴을 정량화 |
| P1-5 | 100쌍의 gate_only vs no gate는 시스템 프롬프트도 다름(프롬프트 혼입) | App. I.2가 "prompt wording or decoding"으로 명시 | **저자**: 동일 프롬프트 조건 추가 실행 |

## P2 — 마무리 품질

| # | 사유 | 현재 원고 상태 |
|---|---|---|
| P2-1 | 오류 유형 수동 라벨(`manual_label`) 미기입 → 법률적 오류 분포 없음 | App. I "buckets are mechanical … no error-type distribution is reported" |
| P2-2 | severity triage n=82, report rating n=15(75 reports) | App. A에서 "secondary", 상호 우위 주장 없음 |
| P2-3 | P2 citator의 제품명 비공개(라이선스) → 수치 완전 재현 불가 | App. C·Ethics("Data governance")에 명시 |
| P2-4 | Llama-3.1-70B 스택에서 baseline 미재실행 | App. F에서 한계 명시 |
| P2-5 | C1: 나머지 실험 API 호출·토큰·GPU 시간 로그 미보존, C4: 원 파이프라인 BM25·re-ranker·conformal 패키지 버전 미기록 | `ARR_CHECKLIST.md` C1·C4 초안 문구로 제출 |
| P2-6 | B4: 비공개 원 파이프라인의 별도 콘텐츠 심사 여부는 저장소로 확인 불가 | `ARR_CHECKLIST.md` B4 "남은 확인" |

## 이번 점검(2026-12-18)에서 즉시 반영한 개선

1. **제목·초록·서론 재정비(핵심 테제 선명화)**: 제목을 "Supersession Is Not a Date: Validity-Interval Gating of Legal Precedent for Product–Litigation Risk Entailment"로 바꾸고, 초록·서론이 "validity는 문서 자체의 날짜가 아니라 이후 판결이 정한다 → retrieval에서 제거하라, prompt에 라벨을 붙이지 말라"는 두 명제를 먼저 제시하도록 재작성. 시스템 이름 VIGIL은 초록·§1에서 정의.
2. **Fig. 1 신설(2단 teaser, 2쪽 상단)**: 왼쪽 "Supersession is not a date" 타임라인(2018 결정 → 2021 효력 종료 → 2024 쿼리; 날짜 필터 admits ✗ vs validity gate excludes ✓, 21/21 실측), 오른쪽 "Gate the evidence, not the prompt" 막대 그래프(100쌍 통제 재실험 F1 2-seed 평균: gate only 0.902 / date filter 0.870 / no gate 0.851 / VIGIL Full 0.795; 라벨로 인한 7 vs 2, 9 vs 1 NO→YES 전환). figure* 배치로 본문 8쪽 안에 들어가도록 전체 산문을 압축.
3. **형식 관찰 2개 추가**: Observation 1(Supersession is not a date; §2) — `t_q ≥ e_v`면 날짜 필터는 admits, validity gate는 excludes; meta-only 함수로는 e_v를 결정할 수 없음. Observation 2(Status-label non-identifiability; §3.5) — 모든 passage가 open이면 라벨은 상수라 passage를 구분하는 정보가 없고, 표시로 인한 결정 변화는 framing effect.
4. **메커니즘 감사(신규, API 호출 0)**: `scripts/analyze_mechanism.py` + `tests/test_mechanism.py`(17개) 추가.
   - 100쌍 243 passage의 상태×날짜: open 179(168 pre/11 post), narrowed 36(pre only), cautionary 7, closed 21(21 pre/0 post). closed 21개는 9개 authority, 20쌍(19쌍 1개, 1쌍 2개); 20/20쌍에서 closed가 1순위.
   - 날짜 필터: 11개 post-query passage(전부 open, 11쌍)만 제거; 그 11쌍에서 두 seed 모두 결정 변화 0건(22/22). no gate와 달라지는 3쌍(seed 0)/4쌍(seed 1)은 모두 **보여 준 passage가 동일한 쌍** → 프롬프트 어휘/디코딩 변동이지 날짜 필터 효과 아님.
   - 입력 일치 분해: gate_only vs no gate는 80쌍 동일 입력 중 3쌍(매 seed, 모두 교정: plre_00034/00070/00094, closed passage 없음), 20쌍 다른 입력 중 2쌍(seed 0: 1교정/1파괴, seed 1: 2교정). 날짜 필터 89쌍 동일 입력 중 3/4쌍 변동, 11쌍 다른 입력 중 0쌍. VIGIL Full vs gate_only는 100쌍 전부 동일 입력에서 9/10쌍 변동(라벨 효과).
   - 동일 호출 노이즈: posthoc_filter 1차 패스=no gate(동일 프롬프트·passage·seed). 미재생성 99쌍(seed 0)/100쌍(seed 1) 중 1쌍씩 불일치(plre_00034, plre_00027).
5. **과장·부정확 서술 수정**: "removing closed authorities at retrieval drives the gain" → "consistent with retrieval-time removal, bounded by the input-matched audit". "closed authorities 21개" → "closed passages 21개(9 authorities)". 날짜 필터 0.870 vs no gate 0.857(seed 0)·0.851(2-seed 평균)을 혼용하지 않도록 seed 명시. non-distractor 80쌍의 gate_only–no gate 차이(0.906 vs 0.857)도 동일 입력 3쌍 때문임을 Limitations·App. I에 명시.
6. **부록 I.2 신설**: 위 감사 수치와 Table 24(상태×날짜), Table 25(입력 일치 분해), Table 26(gate_only 분할) 수록. 기존 App. I.2(Scope)는 I.3으로 이동(자동 참조).
7. **보충자료 갱신**: `make_supplementary.sh`가 `mechanism_seed{0,1}.md`, `mechanism_summary.csv`를 zip에 포함. 익명 스캔 0건, 총 66개 파일.
8. **빌드·규격 재검증**: 본문 Conclusion이 8쪽에서 종료(8쪽 y≈674), Limitations는 8쪽 끝에서 시작, 전체 23쪽. Overfull 0, 미정의 참조 0, `??` 0, Type 3 폰트 0, 인용 키 52 = bib 52. PDF title/author 비어 있음, `creationDate`는 UTC(Z) 표기. 최종(final) 모드 `aclpubcheck --paper_type long` **All Clear**. `pytest -q`: **58 passed**.

# VIGIL — ACL/ARR 리뷰어 관점 남은 항목 (P0/P1/P2)

작업 기준: `origin/main` (2026-12-18, 프롬프트 일치 대조·다중 모델 교차 검증·CourtListener 감사 반영 후).
이 파일은 **저자 결정·추가 실험·외부 검토가 필요한 항목만** 모은 실행 목록입니다.
이번 점검에서 직접 고친 내용과 근거는 `REVIEW_TODO.md` §34에, 제출 폼용 문구는 `ARR_CHECKLIST.md`에 있습니다.

> **2026-12-20 13차 갱신:** Top-tier 리뷰(72/100, Borderline)가 지적한 세 미규명 지점을 추가 유료 호출 없이(로컬 open-weight 런타임·API 키 없음, 기존 캐시 예측만 사용) 분해했습니다. ① 가중 연산자·stale 진입 경로(`analyze_weighting_paths.py`, 부록 K.9): indicator는 closed 21개(20쌍)를 제거하고 w(·)는 14쌍의 top-1을 바꾸며 약한 판례를 open 위에 두지 않음(최대 0.716 < 최소 open 0.790); 25개 full run의 stale 인용 8/2,597건은 전부 비-gated 조건의 제시된 closed passage(1순위 5·3순위 3)에서 진입; w-민감 14쌍에서 GPT-4o 라벨은 16개 YES-shift 중 7개를 유발(전부 오답 파괴, p=0.016). 372쌍 4.1→7.8% 변화는 log 소실로 재계산 불가하지만 w 제거로 움직일 수 있는 유일한 경로는 D(약한 판례 순위→chaining)임을 명시. ② LOAO 불안정(`analyze_loao_instability.py`, 부록 K.10): Gemini s1 0.810→0.771은 3/5 fold의 1쌍 마진 조건 전환(80쌍 중 0.6~0.7쌍)이 held-out 1쌍(0.064~0.066) 손실을 낳은 것; 라벨 효과는 archetype별로 부호가 갈림(+0.094·+0.061 vs −0.064~−0.066; pooled 9/8 p=1.0). ③ 상위 3 피고 복잡도(`analyze_defendant_complexity.py`, 부록 K.11): 공변량 차이는 약한 라벨·closed·dispute 크기·gold YES이고 passage 수·CourtListener 인용 수는 무차이; 피고별 Google 12/1·Meta 2/0·Anthropic 0/2; 쌍 단위 Fisher p=0.146, gold×weak 층화 순열 p=0.278; narrowed Google Books가 b 25건 중 10건(6개 Google 쌍). 1,812-node 그래프는 이번 릴리스에 없어 그래프 수준 밀도는 미계산. 아래 P0-1·P0-3·P1-1은 저자 몫으로 그대로 남아 있습니다.

> **2026-12-19 12차 갱신:** 추가 유료 호출 없이 `analyze_generalization.py`(오프라인, `tests/test_generalization.py` 11개 회귀 테스트 포함)로 P1-3 일반화·민감도 축을 실측 보강하고, P1-2의 κ 근거를 저장소에서 확인했습니다. ① archetype별 P/R/F1·macro-F1(모든 조건·복제; GPT-4o s0 macro 0.819 Full / 0.906 gate only, model-weight release는 모든 GPT-4o 조건 1.000, Gemini s0는 Full이 4/5 archetype에서 최고·동률)을 부록 K.8 `tab:arch_perf`·`tab:arch_perf_grid`에 수록. ② leave-one-archetype-out(LOAO): pooled 대비 8종을 archetype 하나씩 빼고 재계산 — matched removal은 5/5 fold에서 교정 우위 없음(ΔF1 −0.024~−0.002, p 0.508~0.727), gate-only prompt는 부호 유지하되 output reproduction 제외 시 p=0.146, GPT-4o 라벨은 부호 유지·p 최대 0.057(deployment/product liability 제외), Gemini 라벨은 부호가 뒤집힘. 조건 선택 LOAO 전이는 GPT-4o s0/s1 macro 0.897/0.919(전수 선택 0.906/0.919, oracle 0.919/0.919), Gemini s0/s1 0.856/0.771(전수 0.856/0.810, oracle 0.869/0.841). ③ dispute-blocked: 27개 dispute·22개 피고(caption 유도 proxy). dispute-cluster bootstrap CI는 pair bootstrap과 비슷하지만(gate-only prompt [+0.017,+0.092] vs [+0.015,+0.091]), dispute-level sign-flip test는 p=0.055(gate-only prompt, 8 disputes)·0.094(GPT-4o 라벨, 7)·0.277(all4, 10)·0.363~1.0 — exact McNemar는 pair-level 증거임을 Limitations·K.8에 명시. LODO는 non-null 대비의 부호를 하나도 뒤집지 않음. ④ 상위 3개 피고(Google 23, Meta Platforms 11, Anthropic 10 = 44쌍) 제외/포함 민감도: 모든 대비 부호 유지, 다만 표본이 절반이 되어 gate-only prompt p=0.070(1/7)·GPT-4o 라벨 p=0.180(7/2), 네 복제 합산 라벨 효과는 상위 3개 안 14/3(p=0.013) 대 밖 11/8(p=0.648)로 편중. ⑤ P1-2: 저장소에 κ=0.71의 산출 표본·주석자 근거가 없음을 확인해, §5.2·Limitations·`tab:scope`에서 "sample and raters undocumented in this release"로 명시(372쌍 라벨에 귀속하지 않음; 저자 확인은 유지). 검증: `pytest -q` **110 passed**; `pdflatex` 3-pass **35쪽**, Conclusion 8쪽 종료(Limitations 9쪽 시작), Overfull 0, 미정의 0, `??` 0; `aclpubcheck --paper_type long`(final 모드) All Clear.

> **2026-12-19 11차 갱신:** Top-tier 리뷰(74/100, 탈락)의 감점 요인에 대응해 ① CourtListener 공개 opinion page 원문으로 닫힌 판결 5건 중 4건의 closing event를 확인(API citation graph는 1/5; 나머지 1건 Raw Story는 같은 법원의 상반 ruling)하고 `verify_courtlistener_primary.py`·`courtlistener_primary_verification.{json,md}`·부록 L을 갱신했습니다. ② `analyze_inference.py`로 exact McNemar·Clopper–Pearson OR CI·paired bootstrap·층화 pooled 검정·archetype별 오류 분해를 추가했습니다(matched removal 3 vs 6, p=0.51; gate-only prompt 16 vs 3, p=0.004; GPT-4o 라벨 16 vs 3, p=0.004; Gemini 9 vs 8, p=1.0). ③ §1·§2·§3.3·§7의 relational treatment-edge 유효구간 프레이밍을 날카롭게 다듬었습니다. 아래 P0-1·P0-3·P1-1은 저자 몫으로 그대로 남아 있습니다.

> **2026-12-19 10차 갱신:** Top-tier 리뷰(64/100, Probably reject) 대응으로 원고를 "supersession is not a date"와 "a gate is not a prompt" 두 명제 중심으로 재구성했습니다. 새 오프라인 오류 해부(`analyze_error_anatomy.py`, 부록 K.5: closed 21개 분포, 25개 full run의 precision/recall·stale 8/2,597, GPT-4o 라벨 유발 오탐 7/9 vs Gemini 1/6, 4계열 공통 64쌍 만장일치 50/50 정답, P2 오류 비대칭)를 반영했습니다. 아래 P0-1(372쌍 재현 불가), P0-3(독립 adjudication 없음), P1-1(추가 seed 없음)은 저자 몫으로 그대로 남아 있습니다.

판정 요약: **Borderline / Weak Reject (변동 없음).** 이번 실측으로 P0-2의 프롬프트 혼입을 분리했더니 **gate_only의 이득(0.902 vs. 0.851)은 프롬프트 어휘였고, 같은 프롬프트에서 닫힌 passage만 제거하면 이득이 없음**(F1 0.853 vs. 0.857, 1교정/1파괴, 동일 입력 80쌍 변화 0)을 확인했습니다. 다중 모델 교차 검증(Gemini 3.5 Flash-Lite 2 seed, GPT-OSS-20B/120B, Qwen 3.8-27B)에서도 같은 패턴이고, 라벨 표시 손실은 GPT-4o 특이적이며 모델 간 일치는 81–94%입니다. CourtListener 감사로 49개 authority 중 39개를 확인하고 교체 판결 1/5만 citing graph에서 확인했습니다. 이로써 논문의 정직성과 방법론적 기여("a gate is not a prompt")는 강해졌지만, **P0-1(372쌍 재현 불가), P0-3(독립 사람 adjudication 없음), P1-1(GPT-4o 추가 seed 없음)**는 남아 있어 Accept 확률은 여전히 낮습니다.

## P0 — 없으면 reject 위험

| # | 사유 | 현재 원고 상태 | 남은 주체·해결책 |
|---|---|---|---|
| P0-1 | 핵심 정량 결과(Table 3·4: 0.72→0.78, 12.7%→4.1%)가 2025년 계산값이고 held-out 372쌍 파일·예측이 소실 | 초록·§4.3·Limitations("Recoverability of the held-out set")·App. I.5(구 I.3)에 명시 | **저자**: 372쌍 재구축 후 파이프라인 재실행(완전 해결). 이번 리뷰 주기 내 불가 |
| P0-2 | 프롬프트 혼입 분리 결과: **gate_only vs no gate의 이득은 시스템 프롬프트 어휘**였다. 같은 프롬프트에서 닫힌 passage만 제거한 `gate_only_matched`는 F1 0.853 vs. 0.857(seed 0), 1교정/1파괴(plre_00017/plre_00023), 동일 입력 80쌍 변화 0/80, McNemar p=0.50. seed 1 distractor 20쌍 부분 재실행: 2교정/1파괴(누적 3/2, gate_only는 3/1). Gemini s0 0/1, s1 0/2, GPT-OSS-20B(39쌍) 2/2 — 어느 모델도 제거 이득 없음 | §5.4 "Gate only and the matched-prompt control", Table 5의 새 행, Discussion·Limitations("Input-matched audit...", "What the controlled re-run supports..."), App. I.3(`tab:matched`)에 수치와 함께 반영. 라벨 우위 주장은 "GPT-4o 특이적, 모델 의존"으로 한정 | **저자**: (1) GPT-4o seed 2~4 추가는 OpenRouter 선불 크레딧 소진($10 한도 중 잔여 약 $0.14로 추가 불가)으로 미실행 — 크레딧 충전 시 seed 2~4와 372쌍 재실행이 같은 해법, (2) 저자 보유 로그가 있으면 검토 |
| P0-3 | 100쌍 라벨이 저자 제안→저자 확정(100/100)으로 독립 adjudication 없음. 이번 다중 모델 교차 검증은 **사람 맹검 주석이 아님**을 명시 | §4.3, Limitations("What the 100-pair set can and cannot stand in for", "Other models"), App. I.4 | **저자**: 100쌍 중 30~50쌍을 외부·맹검 2인 재검토(가장 효과 큰 한 걸음). 교차 모델 일치는 이를 대신하지 못함(모델·데이터 편향 공유 가능) |
| P0-4 | 재현 실험의 stale-citation 이득이 seed 0에서 107건 중 1건, seed 1 0건 | 초록·§5.4·Limitations·결론에 "leaves no stale citation(the ungated run makes one)"로 고정 | 해결(서술). 실측 강화는 P0-1과 동일 |

## P1 — 점수를 크게 올림

| # | 사유 | 현재 원고 상태 | 남은 주체·해결책 |
|---|---|---|---|
| P1-1 | 통계력: 30 positive, GPT-4o seed 2개, 스냅샷 1종 | Limitations("Statistical uncertainty", "Power") | **저자**: GPT-4o seed 2~4(크레딧 충전 필요, 약 $0.11/조건·$0.55/seed). 이번에 Gemini 3.5 Flash-Lite seed 1 추가(2 seed, 4조건×100쌍) |
| P1-2 | κ = 0.71(§5.2)의 산출 대상이 원고에 서술되지 않음 | **저장소 근거 없음 확인(2026-12-19)**: 원고는 이제 "$\kappa=0.71$ is reported, its sample and raters undocumented in this release"로 명시(§5.2·Limitations·`tab:scope`), 372쌍 라벨에 귀속하지 않음 | **저자 확인**: 실제 산출 표본·주석자 수를 알고 있으면 §5.2에 기재 |
| P1-3 | 일반화: 미국 연방 판례·archetype 5종·상위 3 피고 41.3%, dispute-blocked split·leave-one-archetype-out 미실시 | **100쌍 재실험에서 실측(부록 K.8)**: LOAO 대비(부호 유지, 예외는 null Gemini 라벨)·조건 선택 전이, 27 dispute cluster bootstrap/sign-flip(p=0.055~1.0), top-3 피고 제외/포함 민감도(방향 유지, 검정력 절반). 372쌍 파이프라인 재분할은 여전히 미실시 | 100쌍 축 완료(2026-12-19). **저자**: 372쌍 재구축 후 dispute-blocked 재분할·재실행; 미국 연방 밖 전이는 미검증 |
| P1-4 | 372쌍에서 date filter·non-distractor subset 미실시(100쌍에서만 수행) | Limitations("Baselines not evaluated on PLRE", "Distractor composition")·App. I.2 | **저자**: P0-1 재구축 후 동시 수행. 100쌍에서는 날짜 필터 도달 불가(closed 21/21 pre-query)와 matched control의 동일 입력 0/80을 정량화 |
| P1-5 | gate_only vs no gate의 프롬프트 혼입 | **해결(실측)**: §5.4, Table 5, App. I.3, Limitations, Discussion | 완료. 결과는 P0-2 참조 |

## P2 — 마무리 품질

| # | 사유 | 현재 원고 상태 |
|---|---|---|
| P2-1 | 오류 유형 수동 라벨(`manual_label`) 미기입 → 법률적 오류 분포 없음 | App. I "buckets are mechanical … no error-type distribution is reported" |
| P2-2 | severity triage n=82, report rating n=15(75 reports) | App. A에서 "secondary", 상호 우위 주장 없음 |
| P2-3 | P2 citator의 제품명 비공개(라이선스) → 수치 완전 재현 불가 | App. C·Ethics("Data governance")에 명시 |
| P2-4 | Llama-3.1-70B 스택에서 baseline 미재실행 | App. F에서 한계 명시 |
| P2-5 | C1 나머지 실험 API 호출·토큰·GPU 시간 로그 미보존, C4 원 파이프라인 BM25·re-ranker·conformal 패키지 버전 미기록 | `ARR_CHECKLIST.md` C1·C4 |
| P2-6 | B4: 비공개 원 파이프라인의 별도 콘텐츠 심사 여부는 저장소로 확인 불가 | `ARR_CHECKLIST.md` B4 "남은 확인" |
| P2-7 | ~~Registry 서지 불일치 (CourtListener 감사)~~ **해결(원문 대조 교정, 2026-12-18)**: ① `t_tremblay_2024` 2024-02-12 주문은 23-cv-03223-AMO(Dkt. 104)와 23-cv-03416-AMO(Dkt. 32)를 함께 처리한 단일 주문(716 F. Supp. 3d 772, Tremblay 캡션) — CourtListener는 같은 주문을 *Silverman*(cluster 9611429, 인용 부여)과 *Tremblay*(cluster 9611445, 인용 없음)로 중복 등재하므로 registry docket에 두 사건번호를 명시. ② `t_fox_2018` docket = Nos. 15-3885(L), 15-3886(XAP)(구 16-3702). ③ `p_patel_2019` docket = No. 18-15982(구 17-16783은 *hiQ Labs v. LinkedIn*). ④ `d_garcia_2025` = 2025-05-21(2025-05-20 서명·2025-05-21 Dkt. 115 엔트리, 785 F. Supp. 3d 1157; 구 2025-05-20·Dkt. 122 표기 수정). 재실행 감사: 39/49 확인, 결정일·법원·docket 모두 39/39 일치. 그 외 미해결 10건은 주 법원·카운티·캐나다 법원·미수록 명령 | App. I(Registry audit)·Limitations("Registry audit")에 반영, `REVIEW_TODO.md` §35 |
| P2-8 | 교차 모델 범위 제한: Groq 일일 100회 한도로 GPT-OSS-120B는 vigil_full 64쌍, Qwen 3.8-27B는 75쌍만; GPT-OSS-20B는 39쌍 matched 대조만 | App. I.4, Limitations("Other models") |

## 이번 점검(2026-12-18 8차)에서 즉시 반영한 개선

1. **P0-2 프롬프트 혼입 분리(신규 실측, GPT-4o)**: `gate_only_matched` — no-gate와 **동일한** 시스템 프롬프트(`SYSTEM_PLRE_UNGATED`), 닫힌 passage만 제거.
   - seed 0 100쌍: P 0.763 / R 0.967 / F1 **0.853** / stale 0.0%. no gate(0.857) 대비 2쌍 변화 — 교정 1(`plre_00017`), 파괴 1(`plre_00023`), exact McNemar p=0.50, ΔF1 −0.004 [−0.049, +0.035]. **동일 입력 80쌍 변화 0/80**. gate only(0.896)는 같은 80쌍에서 3쌍(00034/00070/00094) 교정 — 프롬프트 어휘 효과. matched vs gate_only는 100쌍 동일 입력에서 5쌍 변화(1교정/4파괴), ΔF1 −0.043 [−0.109, +0.013].
   - seed 1 distractor 20쌍 부분 재실행: matched 2교정/1파괴(00017, 00027 교정; 00023 파괴) → 누적 matched 3/2 vs gate_only 3/1(20쌍, 두 seed).
   - Table 5에 새 행 추가, §5.4 단락 재작성, Fig. 1 Panel B를 seed 0 값(0.896/0.870/0.857/0.853/0.806)으로 수정.
2. **다중 모델 교차 검증(신규 실측, 사람 맹검 아님)**: 같은 프롬프트·temperature 0.2·seed.
   - Gemini 3.5 Flash-Lite(Google): seed 0·1, 100쌍, 4조건. F1 Full/Gate only/Matched/No gate = s0 0.857/0.800/0.743/0.761, s1 0.806/0.812/0.706/0.735. matched vs no gate: s0 0교정/1파괴, s1 0/2, **동일 입력 0/80**; gate only vs no gate: s0 5/1(동일 입력 3/80), s1 7/1(6/80). 라벨 표시: s0 Full 0.857 vs 0.800(5교정/1파괴, 라벨 쪽 우세), s1 0.806 vs 0.812(5/6) → **GPT-4o 라벨 페널티의 반대/무효**.
   - GPT-OSS-20B(Groq, 39쌍=distractor 20+non-distractor 19): matched 0.897 vs no gate 0.897, 2교정/2파괴(모두 distractor 20쌍), 동일 입력 0/19, stale 0.0% vs 2.7%.
   - GPT-OSS-120B(Groq, vigil_full 64쌍) F1 0.927; Qwen 3.8-27B(Groq, vigil_full 75쌍) F1 0.735 — 각각 Groq 일일 100회 한도로 중단.
   - 모델 간 일치율 0.81–0.94, κ 0.61–0.86 (예: matched Gemini–GPT-4o 0.880/0.748; vigil_full Gemini–GPT-OSS-120B 0.938/0.855; GPT-4o–Qwen 0.813/0.611).
   - App. I.4(`tab:crossmodel`, `tab:crossmodel_contrast`, `tab:crossmodel_agreement`)에 수록, 초록·서론·§5.4·Discussion·Limitations·결론에 반영.
3. **CourtListener REST API v4 감사(신규)**: `COURTLISTENER_TOKEN`으로 49개 authority의 citation lookup/opinion search/citing-opinion graph 조회.
   - 39/49 확인, 결정일 39/39 일치, 법원 39/39 일치, docket 39/39 일치(정규화 후; 원문 대조로 서지 불일치 4건 교정 — P2-7 참조). 닫힌 판례 9/9 `doc_id`(5개 판결) 확인, 교체 판결이 citing graph에 있는 것은 **1/5**(Oracle Fed. Cir.→SCOTUS Google v. Oracle; 16 citing). 나머지 4개(Gonzalez 9th 66 citing 포함) 미확인 → 공개 citation graph는 citator 대체 불가.
   - App. I(`app:audit`, `tab:cl_summary`, `tab:cl_closed`), Limitations("Registry audit")에 수록.
4. **예산·한도 사실 기록**: OpenRouter 선불 크레딧은 이번 gpt-4o matched 실행(120호출, 약 $0.12–0.19)으로 total_credits $10 대비 total_usage $10.205가 되어 잔여 크레딧이 소진됨(workspace 주간 한도는 5 USD 중 약 $0.63 남았으나 계정 크레딧이 0 이하라 추론 불가). GPT-4o 추가 seed 2–4는 미실행. Gemini/Groq는 무료 한도 사용.
5. **검증 결과**: `pytest -q`: **78 passed**(기존 58 + harness 1 + matched 6 + crossmodel 11 + courtlistener 2). `pdflatex`(3 pass): **26쪽**, **Conclusion이 8쪽에서 종료**(Limitations는 같은 쪽에서 시작), Overfull **0**, 미정의 참조 0, `??` 0, Type 3 폰트 0, 인용 키 52 = bib 52, PDF title/author 공란, `creationDate` UTC(Z). 최종(final) 모드 `aclpubcheck --paper_type long`: **All Clear**. `make_supplementary.sh`(`ANON_PATTERNS` 포함): **95 files**, 식별 문자열 0건, 수동 확인 대상 `label_review_sheet.xlsx`(creator=openpyxl만).
6. **서지 불일치 4건 원문 검증·교정**: P2-7 참조. registry·100쌍 passage 메타데이터·감사 출력·논문 Limitations/App. I·테스트를 함께 갱신했고, 감사 스크립트는 registry가 바뀐 행의 캐시를 자동으로 다시 조회하도록 고쳤습니다. 최종 검증 수치는 아홉 번째 점검 기록(`ARR_CHECKLIST.md` 9차)에 있습니다.

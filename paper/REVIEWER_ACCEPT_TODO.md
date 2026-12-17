# VIGIL — ACL/ARR 리뷰어 관점 남은 항목 (P0/P1/P2)

기준 커밋: `origin/main` (= 이 파일을 포함하는 커밋), 2026-12-17 점검.
이 파일은 **저자 결정·추가 실험·외부 검토가 필요한 항목만** 모은 실행 목록입니다.
이번 점검에서 직접 고친 내용과 그 근거는 `REVIEW_TODO.md` §32에, 제출 폼용 문구는 `ARR_CHECKLIST.md`에 있습니다.

판정 요약: **Borderline / Weak Reject.** 재현 가능한 유일한 실험(100쌍)이 헤드라인 메커니즘과 반대 방향(`vigil_full` < `gate_only`)이고, 핵심 표(372쌍)는 재계산 불가이므로, 아래 P0 세 항목이 남아 있는 한 Accept는 어렵습니다. P0-4는 이번 점검에서 원고 서술을 사실에 맞게 좁혀 과장 소지를 없앴습니다.

## P0 — 없으면 reject 위험

| # | 사유 | 현재 원고 상태 | 남은 주체·해결책 |
|---|---|---|---|
| P0-1 | 핵심 정량 결과(Table 3·4: 0.72→0.78, 12.7%→4.1%)가 2025년 계산값이고 held-out 372쌍 파일·예측이 소실 | §4.3, Limitations("Recoverability of the held-out set"), App. I.2에 명시 | **저자**: 372쌍 재구축 후 파이프라인 재실행(완전 해결). 이번 리뷰 주기 내 불가 |
| P0-2 | 유일하게 재현되는 실험에서 시스템 전체 조건이 최약(`vigil_full` 0.795±0.011 vs `gate_only` 0.902±0.007), gate vs no gate 이득도 4교정/1파괴(McNemar p=0.38) | §5.4·Discussion·App. I.1에서 "retrieval-time 제거는 지지, 프롬프트 라벨 표시는 반대"로 고정, 비유의성 명시 | **저자**: 이 방향을 그대로 제출할지 결정. 크기 주장은 독립 라벨 셋 없이는 불가 |
| P0-3 | 100쌍 라벨이 저자 제안→저자 확정(100/100)으로 독립 adjudication 없음 | §4.3, Limitations("What the 100-pair set can and cannot stand in for") | **저자**: 100쌍 중 30~50쌍을 외부·맹검 2인 재검토(가장 효과 큰 한 걸음) |
| P0-4 | 재현 실험의 stale-citation 이득이 사실상 1건인데 "removes every stale citation"로 읽힐 수 있음 | **2026-12-17 수정**: 초록·§5.4·결론을 "leaves no stale citation(the ungated run produces one)"로, Limitations에 "1 of 107 at seed 0, none at seed 1 → 게이트는 닫힌 판례를 검색 집합에서 빼는 것을 보이며 stale 감소량 자체는 372쌍 파이프라인에서만 측정" 명시 | 해결(서술). 실측 강화는 P0-1과 동일 |

## P1 — 점수를 크게 올림

| # | 사유 | 현재 원고 상태 | 남은 주체·해결책 |
|---|---|---|---|
| P1-1 | 통계력: 30 positive, seed 2개, 스냅샷 1종 | Limitations("Statistical uncertainty", "What the 100-pair set…") | **저자**: seed 2~4 추가(약 $1.1/seed). 단 CI는 쌍 단위라 효과 제한적 |
| P1-2 | κ = 0.71(§5.2)의 산출 대상이 원고에 서술되지 않음 | "the κ = 0.71 that §5.2 reports for them"로 대상 단정 회피 | **저자 확인**: 실제 산출 대상(쌍 라벨 3인 일치인지 여부) |
| P1-3 | 일반화: 미국 연방 판례·archetype 5종·상위 3 피고 41.3%, dispute-blocked split·leave-one-archetype-out 미실시 | Limitations("Split structure", "Extractor quality, transfer, and raters") | **저자**: dispute-blocked 재분할, leave-one-archetype-out |
| P1-4 | 372쌍에서 date filter·non-distractor subset 미실시(100쌍에서만 수행) | Limitations("Baselines not evaluated on PLRE") | **저자**: P0-1 재구축 후 동시 수행 |

## P2 — 마무리 품질

| # | 사유 | 현재 원고 상태 |
|---|---|---|
| P2-1 | 오류 유형 수동 라벨(`manual_label`) 미기입 → 법률적 오류 분포 없음 | App. I에서 "buckets are mechanical … no error-type distribution is reported"로 명시 |
| P2-2 | severity triage n=82, report rating n=15(75 reports) | App. A에서 "secondary", 상호 우위 주장 없음으로 명시 |
| P2-3 | P2 citator의 제품명 비공개(라이선스) → 수치 완전 재현 불가 | App. C·Ethics("Data governance")에 명시, crosswalk 공개 예정 |
| P2-4 | Llama-3.1-70B 스택에서 baseline 미재실행 | App. F에서 "not that its advantage is backbone-independent"로 명시 |
| P2-5 | C1: 나머지 실험 API 호출·토큰·GPU 시간 로그 미보존, C4: 원 파이프라인 BM25·re-ranker·conformal 패키지 버전 미기록 | `ARR_CHECKLIST.md` C1·C4 초안 문구로 제출 |
| P2-6 | B4: 비공개 원 파이프라인의 별도 콘텐츠 심사 여부는 저장소로 확인 불가 | `ARR_CHECKLIST.md` B4 "남은 확인" |

## 이번 점검(2026-12-17)에서 즉시 반영한 개선

1. **stale-citation 서술 정밀화**(P0-4): 초록 "removes stale citations" → "leaves no stale citation", §5.4 "(0.9% without the gate)" → "(the ungated run produces one)", 결론 동일. Limitations에 "1 of 107 at seed 0, none at seed 1" 근거와 "측정되는 것은 검색 집합에서의 제거이지 stale 감소량이 아니다"를 추가. 보충자료 예측 파일에서 직접 센 값(no gate 인용 107건 중 1건).
2. **과장 표현 축소**: §1 "isolates the gain to" → "attributes the gain to", PLRE 기여 항목 "benchmark" → "task"(1,856쌍 공개 예정 없음), §5.3 "controlled degradation … the paper's main methodological evidence" → "controlled ablation … our main pipeline-level evidence".
3. **archetype 강건성 재분석(신규, API 호출 0)**: `vigil_full`이 `gate_only`보다 **5개 archetype 중 4개에서 두 seed 모두 낮고, 나머지 1개(model-weight release)에서 동률(F1 1.000)**. App. I.1 "Is the penalty one archetype?" 단락 + `outputs/label_effect_seed*.md` §8 표 + `tests/test_label_effect.py::test_label_penalty_holds_in_every_archetype`로 수치 고정.
4. **빌드·규격 재검증**: 본문 Conclusion 8쪽 종료(추가 후에도 동일), 22쪽, Overfull 0, 미정의 참조 0, `??` 0, Type 3 폰트 0, PDF 메타데이터 비어 있음, 최종(final) 모드 `aclpubcheck --paper_type long` **All Clear**.
# 보충 자료(supplementary) 약속 대조표 — ACL 2027 제출용

작성일: 2026-12-13, 갱신: 2026-12-14, 2026-12-16. 이 파일은 논문 빌드에 포함되지 않습니다.

**배경:** 원고는 처음에 데이터셋·지침 등을 제출과 함께 제공한다고 썼지만, 저장소에는 평가 스크립트뿐이었습니다.
저자 결정(2026-12-14)에 따라 **약속을 줄였습니다.** 지금 확인할 수 있는 것(평가 스크립트)만 현재형으로 두고,
나머지는 "공개 예정(upon publication)"으로 낮췄습니다. 리뷰어가 보충 자료를 열었을 때 약속한 자료가 없는 상황을 피하기 위해서입니다.

## 현재 원고의 약속 대 현황

| 자료 | 원고 위치 | 현재 표현 | 저장소 현황 |
|---|---|---|---|
| 평가 스크립트 | 초록, §4.2, 부록 G | 보충 자료로 제공 | **있음.** `make_supplementary.sh`로 익명 zip 생성 |
| 100쌍 대체 평가셋과 라벨 검토 시트 | 초록, §4.3, §5.4, App. I | 보충 자료로 제공(이번 제출에 동봉) | **있음.** `data/plre_test_100.confirmed.jsonl`(확정 100/100), `plre_test_100.jsonl`(제안본), `label_review_sheet.*`, `authorities_2020_2025.csv`, `label_review_meta.json`이 zip에 포함 |
| 통제 재실험 모델 예측·집계 결과 | §4.2, §5.4, App. I | 보충 자료로 제공(2026-12-16 추가, 2026-12-18 프롬프트 일치·교차 모델·CourtListener 감사 추가, 2026-12-19 11차 paired inference·원문 대조 추가, 12차 일반화·민감도 추가) | **있음.** `outputs/preds_{조건}_seed{0,1}.jsonl`(6개 조건 × 2 seed × 100쌍), `metrics_seed{0,1}.txt`, `metrics_multiseed.txt`, `label_effect_seed{0,1}.{md,csv}`, `error_analysis_seed0.{md,csv}`, `mechanism_seed{0,1}.md`, `mechanism_summary.csv`, `matched_gate/*.jsonl` + `matched_gate_summary.{md,csv}`, `crossmodel/preds_*.jsonl` + `subset39.jsonl` + `crossmodel_summary.{md,csv}`, `courtlistener_audit.{csv,md,json}`, `error_anatomy.{md,csv}`, `inference_summary.{md,csv}`, `generalization_summary.{md,csv}`, `courtlistener_primary_verification.{json,md}`가 zip에 포함. `outputs/`는 git에는 올리지 않고 `make_supplementary.sh`가 zip에만 넣습니다 |
| 사전 라벨러 점수표 | §4.2 | 본문 부록 A(Table 6) | **있음 (본문에 수록)** |
| 데이터셋, 라벨 출처, split 파일, seed | 초록, §4.2 | 공개 예정 | 없음 (공개 시점에 저자가 준비) |
| 주석 지침, IRB 면제 판단 기록 | §4.2, Ethics, Limitations | 데이터셋과 함께 공개 예정 | 없음 |
| 방어자 빈도표 | §4.1 | 데이터셋과 함께 공개 예정 | 없음 |
| SCOTUS testbed | 서론, 부록 H | 공개 예정 | 없음 |
| P2 crosswalk, 표집 seed, 일치도 통계 (citator 내용 제외) | Ethics, 부록 C | 공개 예정 | 없음 |
| 센싱 파이프라인 문서 | §3.1 | **삭제** ("평가 대상 아님"으로만 서술) | 해당 없음 |
| 패키지 버전 고정 | 부록 G | 평가 스크립트의 의존성 파일 + 통제 재실험 고정 버전 | harness `requirements.txt`는 `>=` 범위이고, 통제 재실험 환경은 `requirements-lock.txt`(Python 3.12.16, `pip freeze`)에 고정해 익명 zip에 포함 |

## 저자가 결정해야 할 것

"공개 예정"은 여전히 약속입니다. 실제로 공개하지 않을 항목이 있으면 **해당 문장을 지우거나 바꾸십시오.**
특히 다음 문장은 데이터셋 공개를 전제로 쓰여 있습니다.
- Ethics: 데이터셋을 CC-BY-4.0으로 배포한다는 문장, 레코드에 당사자·변호인 이름이 들어 있다는 문장.
- 서론 기여 3번: "VIGIL-Dataset … 공개 예정".
- 초록: "plan to release VIGIL-Dataset, label provenance, and guidelines".

## 익명 zip 만들기

```bash
cd experiments
ANON_PATTERNS='<저자 이름|아이디|소속 키워드>' ./make_supplementary.sh -o dist/supplementary_anonymous.zip
# 이후에 추가 자료가 생기면: -x /path/to/extra_dir  (extra/ 아래에 들어가며 같은 검사를 받음)
```

- 이메일, GitHub·GitLab 사용자 URL, ORCID, 홈 경로, `Signed-off-by` 줄과 `ANON_PATTERNS`의 이름을 모든 텍스트 파일에서 검사하고,
  하나라도 나오면 zip을 만들지 않습니다. **`ANON_PATTERNS`에 저자 이름·아이디·소속을 반드시 넣으십시오.**
- PDF의 Author·Title 메타데이터도 검사합니다. 이미지·Office·압축 파일은 검사하지 못하므로 목록을 보고 직접 확인하십시오.

## 최종 검증 메모 (2026-12-16)

- `ANON_PATTERNS`에 저자명·아이디·소속 패턴을 넣어 `make_supplementary.sh`를 실행했습니다. 결과 zip은 36개 파일이며, 텍스트 파일 스캔(이메일·GitHub URL·ORCID·홈 경로·Signed-off-by·지정 패턴)에서 0건, 수동 확인 대상인 `label_review_sheet.xlsx`의 docProps 메타데이터(`creator=openpyxl`, 앱 이름만 기록)도 식별 정보 없음을 확인했습니다.
- zip README를 실제 구성에 맞게 고쳤습니다. 이전에는 "보충 자료에 결과 없음"과 "held-out 쌍은 추가 자료에 없는 한 포함되지 않음"으로만 적혀 있었는데, 이제 이 zip에 **100쌍 대체 평가셋(확정본)** 과 라벨 검토 시트가 들어 있으며 모델 예측·집계 결과는 들어 있지 않음을 명시합니다. 실행 예시도 `./run_all.sh ../data/plre_test_100.confirmed.jsonl`로 안내해 리뷰어가 바로 재실행할 수 있게 했습니다.
- 원고 초록·§4.2의 보충 자료 문장도 "평가 스크립트와 100쌍 대체 평가셋"으로 맞췄습니다.
- 2026-12-16 4차: 논문 본문·체크리스트 최종 수정 후 `make_supplementary.sh`를 `ANON_PATTERNS`와 함께 다시 실행해 36개 파일・텍스트 스캔 0건을 재확인했습니다.
- 2026-12-16 5차(추가 seed + 예측 공개): `make_supplementary.sh`가 `experiments/plre_reexperiment/outputs/`의 예측·집계 파일을 `outputs/`로 스테이징하도록 고쳤습니다(그 전에는 `outputs` 디렉터리를 통째로 지워 zip에서 빠졌습니다). `ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`으로 다시 실행한 결과 **61개 파일**, 텍스트 스캔 0건, 수동 확인 대상은 `label_review_sheet.xlsx` 하나(`creator=openpyxl`만)입니다. 예측 파일에는 pair_id·doc_id·라벨·인용·토큰 수만 있고 이메일·URL·홈 경로는 없습니다. zip README에 `outputs/` 목록과 “논문 §5.4·App. I 수치를 API 없이 재계산할 수 있다”는 설명을 추가했습니다.
- 2026-12-18 6차(Best Paper 재정비·메커니즘 감사): `analyze_mechanism.py`와 `tests/test_mechanism.py`를 추가하고 `make_supplementary.sh`가 `mechanism_seed{0,1}.md`, `mechanism_summary.csv`를 zip에 포함하도록 바꿨습니다. `ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`으로 실행한 결과 **66개 파일**, 텍스트 스캔 0건, 수동 확인 대상은 `label_review_sheet.xlsx` 하나(`creator=openpyxl`만)입니다. README(영문)에 새 스크립트·결과 파일을 추가했습니다.
- 2026-12-18 7차(프롬프트 일치 대조·다중 모델 교차 검증·CourtListener 감사): `make_supplementary.sh`가 `outputs/matched_gate/`, `outputs/crossmodel/`(예측 및 `subset39.jsonl`), `matched_gate_summary.*`, `crossmodel_summary.*`, `courtlistener_audit.{csv,md,json}`을 zip에 넣도록 확장했습니다. `ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`으로 실행한 결과 **95개 파일**, 텍스트 스캔 0건, 수동 확인 대상은 `label_review_sheet.xlsx` 하나(`creator=openpyxl`만)입니다. `courtlistener_audit`에는 공개 판례 메타데이터만 있고 식별 문자열은 0건입니다.
- 2026-12-18 8차(CourtListener 서지 불일치 4건 원문 대조 교정): `data/authorities_2020_2025.csv`·100쌍 passage 메타데이터·`outputs/courtlistener_audit.{csv,md,json}`·`outputs/crossmodel/subset39.jsonl`을 갱신해 같은 `ANON_PATTERNS`로 다시 실행했습니다. **95개 파일**, 텍스트 스캔 0건, 수동 확인 대상 `label_review_sheet.xlsx`(creator=openpyxl만), zip 안 감사 md에 결정일·법원·docket 39/39와 불일치 0건이 반영됐고 `courtlistener_cache.json`은 zip에 포함되지 않습니다.
- 2026-12-19 9차(Top-tier 리뷰 기반 오류 해부 추가): `analyze_error_anatomy.py`·`tests/test_error_anatomy.py`·`outputs/error_anatomy.{md,csv}`를 추가하고 `make_supplementary.sh` 패턴에 `error_anatomy.*`를 넣었습니다. 같은 `ANON_PATTERNS`로 실행한 결과 **99개 파일**, 텍스트 스캔 0건, 수동 확인 대상은 `label_review_sheet.xlsx` 하나(`creator=openpyxl`만)입니다.
- 2026-12-19 10차(일반화·민감도 보강): `analyze_generalization.py`·`tests/test_generalization.py`·`outputs/generalization_summary.{md,csv}`를 추가하고 `make_supplementary.sh` 패턴에 `generalization_summary.*`를 넣었습니다. 같은 `ANON_PATTERNS`로 실행한 결과 **111개 파일**, 텍스트 스캔 0건, 수동 확인 대상은 `label_review_sheet.xlsx` 하나(`creator=openpyxl`만)입니다.
- 2026-12-20 11차(가중 연산자·LOAO 분해·상위 3 피고 복잡도): `analyze_weighting_paths.py`·`analyze_loao_instability.py`·`analyze_defendant_complexity.py`(tests 13개)와 `outputs/weighting_paths_summary.*`·`loao_instability_summary.*`·`defendant_complexity_summary.*`를 추가하고 `make_supplementary.sh` 패턴에 세 패턴을 넣었습니다. 같은 `ANON_PATTERNS`로 실행한 결과 **123개 파일**, 텍스트 스캔 0건, 수동 확인 대상은 `label_review_sheet.xlsx` 하나(`creator=openpyxl`만)입니다.

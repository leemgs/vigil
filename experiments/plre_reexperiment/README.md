# PLRE re-experiment toolkit (P0 experiments for ACL 2027)

이 툴킷은 리뷰 대응에 필요한 P0·P1 실험을 실제 데이터로 돌리기 위한 것입니다(`paper/REVIEW_TODO.md` §3, §11).
저장소의 `tool/plre_reexperiment.zip`(옛 `backup/`, 커밋 `128228c`에서 확인)을 복원하고, 아래 결함을 고쳤습니다.
**이 저장소에는 실험 결과가 없습니다.** 결과는 실제 데이터와 API 키로 실행해야만 나옵니다.

원래 held-out 372쌍은 하드디스크 고장으로 소실되었고, 쌍 단위 예측값도 보관되어 있지 않습니다.
그래서 통제 재실험용 **100쌍 소규모 평가셋**(`data/plre_test_100.jsonl`)을 새로 만들었습니다.
이 셋의 라벨은 2026-12-15 저자가 100개를 모두 검토해 **확정(100/100, `label_status: "confirmed"`)** 했습니다.
라벨을 매길 사람이 저자이고 독립 주석자가 아니므로, 이 셋의 결과는 gold-label 결과가 아니라 소규모·저자 검토 라벨 결과로 보고해야 합니다.
자세한 내용은 아래 “100쌍 소규모 평가셋”과 `data/README_DATA.md`를 보십시오.

## 무엇을 측정하나

| 논문 TODO | 시스템 / 출력 |
|---|---|
| P0-1 gate 유무의 신뢰구간 | `vigil_full` vs `vigil_no_gate`: paired bootstrap 95% CI (F1, stale) |
| P0-2 오답 후보 제외 subset | 모든 지표를 `is_stale_distractor == false` subset에서도 출력 |
| P0-3 날짜 필터 baseline과 B5 | `date_filter`, `b5`(iteration-matched; `PLRE_B5_MAX_TOKENS`로 token-matched) |
| P0-4 Table 4 분해 (일부) | `gate_only`는 닫힌 판례만 제거하고 나머지 라벨은 숨김. "− treatment weighting"에 해당 |
| P1 사후 검증 baseline | `posthoc_filter`: 게이트 없이 생성 → 닫힌 판례를 인용했으면 제거하고 1회 재생성 |
| P1 오류 분석 (리뷰 W6) | `error_analysis.py`: 게이트가 결론을 바꾼 쌍(`gate_fixed`/`gate_broke`)과 게이트 오류(`gated_fp`/`gated_fn`)를 뽑아 CSV와 Markdown으로 정리. 법률적 오류 유형은 `manual_label` 열에 사람이 기입 |
| 라벨 표시 효과 분해 (부록 K.1) | `analyze_label_effect.py`: `vigil_full`과 `gate_only`는 같은 passage를 보므로, 둘의 차이는 프롬프트의 유효성 라벨뿐입니다. 이 차이로 생긴 오답을 분해합니다 |
| 날짜 필터 도달 범위·입력 일치 감사 (부록 K.2) | `analyze_mechanism.py`: 판례 결정일과 query_date의 관계(닫힌 판례 21/21이 쿼리 이전), 날짜 필터가 실제로 제거한 passage와 그 결정 변화(0건), 모든 조건 대비의 입력 일치/불일치 분해, 동일 호출 반복의 디코딩 변동(1/100)을 예측 파일만으로 계산합니다 |
| 프롬프트 일치 게이트 대조 (부록 K.3) | `gate_only_matched` 조건: `vigil_no_gate`와 **같은 시스템 프롬프트**를 쓰면서 닫힌 passage만 제거합니다. `analyze_matched_gate.py`가 `gate_only_matched` vs `vigil_no_gate`, `gate_only` vs `vigil_no_gate`, `gate_only_matched` vs `gate_only`의 짝지은 변화·입력 일치 분해·McNemar·bootstrap CI를 계산합니다 |
| 다중 모델 교차 검증 (부록 K.4) | `run_crossmodel.py` + `analyze_crossmodel.py`: 같은 프롬프트로 Gemini 3.5 Flash-Lite(2 seed, 100쌍, 4조건), GPT-OSS-20B(39쌍), GPT-OSS-120B(64쌍), Qwen 3.8-27B(75쌍)을 실행하고 조건별 F1·대비·모델 간 일치율/κ를 계산합니다 |
| 판례 registry 감사 (부록 I) | `audit_courtlistener.py`: CourtListener REST API v4로 49개 authority의 존재·결정일·법원·docket을 대조하고, 닫힌 판례의 citing graph에 교체 판결이 있는지 확인합니다 (`COURTLISTENER_TOKEN` 필요) |
| 오류 해부 (부록 K.5) | `analyze_error_anatomy.py`: 닫힌 passage 21개의 분포(20쌍·9 doc_id·5 판결, 전부 query 이전, 20/21이 1순위), 25개 full run의 TP/FP/FN/TN·stale/미노출 인용, GPT-4o/Gemini 라벨 표시 오탐 분해(약한 라벨/전부 open 층), 4개 계열 공통 64쌍의 합의(만장일치 50/50 정답)를 예측 파일만으로 계산합니다 |
| 짝지은 추론·효과 크기·archetype 오류 (부록 K.7) | `analyze_inference.py`: 조건 대비별 exact McNemar, Clopper–Pearson 승산비 CI, 짝지은 bootstrap CI(ΔF1·Δaccuracy·ΔYES율), 모델–seed 복제를 합친 층화 pooled 검정, 25개 full run 요약, archetype별 오류 분해를 예측 파일만으로 계산합니다 |
| 일반화·민감도 (부록 K.8) | `analyze_generalization.py`: archetype별 P/R/F1(모든 조건·복제)과 macro-F1, leave-one-archetype-out(LOAO) 대비 재계산과 조건 선택 전이, dispute-cluster bootstrap·dispute-level sign-flip·leave-one-dispute-out, dispute 균등 가중 F1, 상위 3개 피고 제외/포함 민감도(피고는 registry 초점 사건 caption에서 유도)를 예측 파일만으로 계산합니다 |
| 가중 연산자·stale 인용 진입 경로 (부록 K.9) | `analyze_weighting_paths.py`: 방출된 검색 점수·유효성 상태에 Eq. (1)을 결정적으로 적용해 indicator(closed 21개·20쌍 제거)와 w(·)(top-1 변경 14쌍·순서 변경 15쌍, 약한 판례 최대 0.716 < 최소 open 0.790)의 도달 범위를 계산하고, 25개 full run의 stale 인용 8/2,597건을 조건·쌍·순위(1순위 5, 3순위 3)·정오로 분해하며, w-민감 14쌍에서의 라벨 표시 효과(GPT-4o 7/0, 전부 정답 파괴 p=0.016)를 분리합니다 |
| LOAO 선택 불안정 분해 (부록 K.10) | `analyze_loao_instability.py`: 모든 복제·held-out archetype별 선택 마진(쌍 단위)과 전이 손실, Gemini seed 1의 archetype별 혼동행렬·쌍 단위 뒤집힘(11쌍: Full 우세 5, gate 우세 6), GPT-OSS-20B 부분집합의 선택 전이를 계산합니다(0.810→0.771은 80쌍 중 1쌍 마진으로 조건이 바뀐 3개 fold의 각 1쌍 손실) |
| 상위 3 피고 vs 복잡도 (부록 K.11) | `analyze_defendant_complexity.py`: 상위 3개 피고 44쌍과 나머지 56쌍의 공변량 균형(passage 수·텍스트 길이·약한 라벨·distractor·dispute 크기·CourtListener 인용 수, 순열 p), 피고군별 라벨 효과(Google 12/1, Meta 2/0, Anthropic 0/2, 기타 11/8; 쌍 단위 Fisher p=0.146), gold×약한 라벨 층화와 층화 순열 검정(p=0.278), 권위별 귀속(Google Books narrowed가 b 25건 중 10건), 27 dispute별 분해를 계산합니다 |
| 판례 원문 대조 (부록 L) | `verify_courtlistener_primary.py`: `courtlistener_primary_verification.json`(닫힌 판결 5건의 CourtListener 공개 opinion page 판독 기록)을 registry·API 감사와 대조·검증하고 마크다운을 렌더합니다. citation graph 1/5, 원문 확인 4/5, 나머지 1건은 같은 법원의 상반 판단 |

## 원본(backup) 대비 수정한 결함

1. **"no gate"가 실제로는 gate였습니다.** 원본 `vigil_no_gate`는 passage마다 `validity=closed`를 보여 주고, "closed는 근거로 쓰지 말라"는 프롬프트를 썼습니다. 그러면 gate 유무 차이가 과소 추정됩니다.
   이제 ungated 조건(`vigil_no_gate`, `date_filter`, `posthoc_filter` 1차, `b5`)은 유효성 라벨도, 관련 지시도 보지 않습니다.
2. **stale 인용이 모델의 자기 보고였습니다.** 원본은 모델이 반환한 `stale_cited`를 그대로 썼습니다.
   이제 모든 조건이 `supporting_doc_ids`를 반환하고, `compute_metrics.py`가 입력 데이터의 `validity_status == "closed"`와 대조해 측정합니다. 측정값은 두 가지입니다: 쌍 단위 `stale_pair`, 인용 단위 `stale_cite`.
3. **B5가 인용 문서를 반환하지 않았습니다.** 그래서 stale을 측정할 수 없었는데, 이제 반환합니다.
4. **CI 범위를 넓혔습니다.** 원본은 F1 차이만 계산했습니다. 이제 F1과 stale 차이 모두에 대해, 전체 쌍과 non-distractor subset 각각, 기준 시스템 대 모든 시스템의 CI를 계산합니다. 두 시스템의 gold가 다르면 오류로 멈춥니다.
5. **검증되지 않은 사본을 제거했습니다.** 원본의 `plre_reexperiment_all_in_one.py`는 모듈과 중복되는 비검증 사본이라 복원하지 않았습니다. 의존성에서 scikit-learn도 뺐습니다(F1은 직접 계산).

## 해석상 주의: 결과를 논문에 넣는 방법

- **이 하네스는 쌍마다 LLM을 한 번 호출합니다.** 논문 Table 4·5의 "VIGIL Full"(에이전트 루프, 판례 연쇄 확장 포함)과 같은 시스템이 아닙니다.
  - 따라서 여기 나온 수치로 **기존 표의 값을 바꾸면 안 됩니다.** 모든 조건을 같은 하네스에서 다시 돌린 **별도의 통제 실험**으로 보고해야 합니다(예: "single-call controlled re-run", 새 표 1개).
  - 기존 표와 수치가 다른 것은 정상입니다.
- 이 하네스의 `vigil_full`은 닫힌 판례를 아예 보여 주지 않습니다. 그래서 stale 인용은 모델이 보여 주지 않은 doc_id를 지어낸 경우에만 생깁니다. 이 경우는 `unknown_cited`로 따로 집계합니다.
  - 따라서 논문의 잔여 stale 4.1%(판례 연쇄 확장으로 문맥에 유입)는 이 하네스로 재현할 수 없습니다.
- **P0-4(Table 4 이상치)의 경로별 분해는 이 툴킷만으로는 불가능합니다.** 실제 VIGIL 파이프라인 로그에 stale 인용마다 다음 정보가 있어야 합니다.
  - 그 문서가 문맥에 들어온 경로: 게이트 통과 검색 / precedent chaining / 기타
  - 추출기가 해당 closure를 놓쳤는지
  - 같은 쌍에서 `w(·)` 제거 전후의 순위 변화
- `seed`는 디코딩(temperature 0.2)과 예시 순서만 바꿉니다. 여러 seed의 mean ± std는 신뢰구간이 아닙니다. CI는 한 seed 안에서 쌍 단위 bootstrap으로 계산합니다.

## 논문의 지표와의 대응

논문의 **stale-citation rate**는 *인용 단위*(전체 인용 중 이미 효력이 끝난 판례를 가리키는 비율)입니다(저자 확인, 2026-12-14).
`compute_metrics.py`의 `stale_cite`가 이에 해당하고, 이 값을 논문과 비교하십시오. `stale_pair`(stale 인용을 하나라도 포함한 결정의 비율)는 보조 지표이며 논문의 정의와 다릅니다.

## 데이터

- `data/plre_test_100.jsonl` — 통제 재실험용 100쌍 소규모 평가셋(검토 전 상태). 5개 archetype × 20쌍, 라벨 30 YES / 70 NO, stale distractor 20쌍. 모든 행에 `suggested_gold`(제안), `label_status: "proposed"`, `proposal_rationale`이 붙어 있습니다.
- `data/plre_test_100.confirmed.jsonl` — 저자 검토 반영본. `label_status: "confirmed"`, `gold` = 확정 라벨, `suggested_gold`는 감사 추적용으로 유지합니다. **하네스는 이 파일로 돌립니다.**
- `data/authorities_2020_2025.csv` — 위 100쌍이 인용하는 49개 판례·명령의 registry(법원, docket, 결정일, 효력 상태, 뒤집힌 근거, 확인 출처).
- `data/label_review_sheet.{xlsx,csv,md}` — 저자가 채운 확인 시트(확정본). `confirmed_gold` 100건, `reviewer_notes` 29건이 들어 있습니다.
- `data/label_review_meta.json` — 검토 출처(검토일, 되돌려받은 워크북 파일명, 확정·변경·메모 건수).
- `data/plre_test.jsonl` — (없음) 원래 372쌍 자리. 복구되면 여기에 넣습니다. 형식은 `data/SCHEMA.md`와 `data/README_DATA.md`를 따릅니다. `validity_status`는 treatment graph의 값입니다.
- `data/plre_test.example.jsonl`은 형식을 보여 주기 위한 예시 3쌍이며, 사건명과 내용은 가상입니다.
- 저장소 이력의 `plre_test_synthetic`(조작된 합성 데이터)은 **논문 결과에 절대 사용하지 마십시오.**

## 100쌍 소규모 평가셋

- **왜 100쌍인가:** 372쌍이 소실되어, 한 번의 리뷰 주기 안에 만들고 검토하고 돌릴 수 있는 크기로 다시 만들었습니다. 논문의 표에 있는 수치는 이 셋에서 나온 것이 아니며, 이 셋의 결과로 기존 표를 덮어쓰면 안 됩니다.
- **구성:** `plre_00001`–`plre_00100`, archetype별 20쌍, 제안 라벨 30 YES / 70 NO, `is_stale_distractor: true` 20쌍(20%).
- **라벨 상태:** 저자 검토 완료입니다. 100개 라벨을 모두 확인해 100/100을 확정했고, 제안과 다른 라벨로 바뀐 행은 0개, 검토 메모가 붙은 행은 29개입니다. 확정값은 `data/plre_test_100.confirmed.jsonl`(`label_status: "confirmed"`)에 있고, `data/plre_test_100.jsonl`은 검토 전 제안 상태로 남겨 둡니다.
- **검토 절차(재현):** 저자가 `label_review_sheet.xlsx`의 `confirmed_gold`·`reviewer_notes`를 채워 돌려주면, `python scripts/export_label_review.py --xlsx <되돌려받은 파일> --reviewed-on YYYY-MM-DD`로 시트(`.csv`/`.xlsx`/`.md`)를 확정본으로 다시 쓰고, `python scripts/apply_label_review.py --review data/label_review_sheet.csv`로 `plre_test_100.confirmed.jsonl`을 만듭니다.
- **stale distractor:** 효력이 끝난(closed) 판례를 1순위로 배치해, 게이트 없는 시스템이 그 인용을 따라가면 오답이 되도록 설계했습니다. `closed`는 파기·취소·같은 사건의 후속 명령으로 대체·해당 쟁점에서 더 이상 인용되지 않는 경우를 말하며, 근거는 `authorities_2020_2025.csv`의 `treatment_note`에 적었습니다.
- **쿼리 날짜 이후 판례:** 코퍼스는 고정되어 있고 쿼리 날짜는 과거이므로, 쿼리 날짜 이후 결정이 검색 결과에 섞일 수 있습니다. 그런 passage에는 `treatment_note`로 표시하고 1순위로는 두지 않았습니다. 날짜 필터 baseline이 의미를 가지려면 이런 문서가 필요합니다.
- **privacy / publicity에는 distractor가 없습니다.** 이 분야에서 날짜까지 확인된 파기·취소 사례를 넣지 못해 0쌍으로 두었습니다. archetype별 non-distractor 분석에서 이 점을 밝혀 주십시오.
- **검증:** `python scripts/validate_plre_100.py`가 행 수, archetype 수, 라벨 분포, 날짜, rank·score 단조성, distractor 규칙을 검사합니다. 확정본은 `python scripts/validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`로 같은 검사에 라벨 확정 상태까지 확인합니다. `pytest`에서도 함께 돌아갑니다.

## 실행

```bash
cd experiments/plre_reexperiment
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q tests          # 오프라인 검증(모의 LLM, API 호출 없음)
python scripts/validate_plre_100.py  # 100쌍 평가셋 검사(검토 전 제안본)
python scripts/validate_plre_100.py --data data/plre_test_100.confirmed.jsonl  # 확정본 검사

export OPENAI_API_KEY=...          # 또는 AZURE_OPENAI_API_KEY + AZURE_OPENAI_ENDPOINT (+ AZURE_OPENAI_DEPLOYMENT)
export PLRE_MODEL=gpt-4o-2024-08-06
cd scripts
python run_plre_infer.py --input ../data/plre_test_100.confirmed.jsonl --systems vigil_full,vigil_no_gate --limit 2   # 스모크 테스트
./run_all.sh ../data/plre_test_100.confirmed.jsonl   # 전체: 6개 조건 × 5 seed, 이후 metrics
```

결과는 `outputs/`에 저장되며, git에는 올라가지 않습니다(`.gitignore`). 요약은 `outputs/metrics_seed0.txt`, 오류 분석 재료는 `outputs/error_analysis_seed0.{csv,md}`, 라벨 효과 분해는 `outputs/label_effect_seed0.{csv,md}`입니다(`python scripts/analyze_label_effect.py`; 논문 부록 K.1의 표가 이 출력입니다). 날짜 필터 도달 범위와 입력 일치 감사는 `outputs/mechanism_seed{0,1}.md`와 `outputs/mechanism_summary.csv`입니다(`python scripts/analyze_mechanism.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --seeds 0,1`; 논문 부록 K.2의 표가 이 출력입니다). 오류 해부는 `python scripts/analyze_error_anatomy.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel`으로 만들어 `outputs/error_anatomy.{md,csv}`에 저장합니다(논문 부록 K.5). 짝지은 추론은 `python scripts/analyze_inference.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel`으로 `outputs/inference_summary.{md,csv}`에 저장합니다(부록 K.7). 일반화·민감도는 `python scripts/analyze_generalization.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel`으로 `outputs/generalization_summary.{md,csv}`에 저장합니다(부록 K.8). 가중 연산자·stale 진입 경로는 `python scripts/analyze_weighting_paths.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel`으로 `outputs/weighting_paths_summary.{md,csv}`에 저장합니다(부록 K.9). LOAO 선택 불안정 분해는 `python scripts/analyze_loao_instability.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel`으로 `outputs/loao_instability_summary.{md,csv}`에 저장합니다(부록 K.10). 상위 3 피고 vs 복잡도는 `python scripts/analyze_defendant_complexity.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel --audit ../outputs/courtlistener_audit.json`으로 `outputs/defendant_complexity_summary.{md,csv}`에 저장합니다(부록 K.11). 판례 원문 대조는 `python scripts/verify_courtlistener_primary.py`로 검증·렌더합니다(`outputs/courtlistener_primary_verification.{json,md}`, 부록 L).

**2026-12-18 추가 실험(부록 K.3–K.4, 판례 감사).**
- 프롬프트 일치 게이트 대조: `PLRE_SEEDS=0 PLRE_OUT_DIR=../outputs/matched_gate python run_plre_infer.py --input ../data/plre_test_100.confirmed.jsonl --systems gate_only_matched`로 실행했고, 공개 파일은 `outputs/matched_gate/gpt4o_matched_seed0_full.jsonl`(100쌍)과 `gpt4o_matched_seed1_distractors20.jsonl`(seed 1, distractor 20쌍 부분 재실행)입니다. 요약은 `analyze_matched_gate.py` → `outputs/matched_gate_summary.{md,csv}`.
- 다중 모델 교차 검증: `python scripts/run_crossmodel.py --provider gemini --model gemini-3.5-flash-lite --model-slug gemini-3.5-flash-lite --seeds 0,1`(4조건×100쌍×2 seed), `--provider groq --model openai/gpt-oss-20b`(39쌍, `outputs/crossmodel/subset39.jsonl`), `--provider groq --model openai/gpt-oss-120b --systems vigil_full`(64쌍), `--provider groq --model qwen/qwen3.8-27b --systems vigil_full`(75쌍). 예측은 `outputs/crossmodel/`, 요약은 `analyze_crossmodel.py` → `outputs/crossmodel_summary.{md,csv}`. Groq 모델은 일일 100회 요청 한도로 중단된 부분 실행입니다.
- CourtListener 감사: `COURTLISTENER_TOKEN=... python scripts/audit_courtlistener.py --registry data/authorities_2020_2025.csv --out-dir outputs` → `outputs/courtlistener_audit.{csv,md,json}`. 49개 중 39개 확인, 결정일 39 일치, 법원 39 일치, docket 39 일치(원문 대조 교정 후), 닫힌 판례 9/9(5개 판결) 확인, 교체 판결이 citing graph에 있는 것은 1/5입니다. 초기 감사에서 드러난 서지 불일치 4건은 원문·공식 레코드로 검증해 교정했습니다: t_tremblay_2024는 23-cv-03223-AMO(Dkt. 104)·23-cv-03416-AMO(Dkt. 32) 공동 주문(716 F. Supp. 3d 772, CourtListener cluster 9611429/9611445 중복), t_fox_2018은 Docket Nos. 15-3885(L)/15-3886(XAP), p_patel_2019는 No. 18-15982, d_garcia_2025는 2025-05-21(2025-05-20 서명, Dkt. 115로 엔트리).

통제 재실험은 **seed 0과 seed 1 두 번** 돌렸습니다(100쌍, 2026-12-16). seed별 요약은 `outputs/metrics_seed{0,1}.txt`, 두 seed를 나란히 놓은 집계는 `python scripts/multi_seed_summary.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --seeds 0,1 --out ../outputs/metrics_multiseed.txt`로 만들며(`outputs/metrics_multiseed.txt`), 표준편차는 디코딩 변동일 뿐 신뢰구간이 아닙니다. 예측·집계 파일은 익명 보충자료 zip에도 들어갑니다(`../make_supplementary.sh`, 저장소에는 커밋하지 않음).
통제 재실험(seed 0, 100쌍, 2026-12-16)에 쓴 `.venv`의 `pip freeze` 결과는 `requirements-lock.txt`에 고정해 두었습니다(Python 3.12.16, `openai==3.69.1`, `numpy==2.5.5`, `pytest==9.2.0` 및 이행 의존성). 라벨 검토 워크북(`export_label_review.py`)만 선택적으로 `openpyxl`을 쓰며, 이 패키지는 통제 재실험 환경에는 설치되어 있지 않습니다.
오류 분석의 분류(`gate_fixed` 등)는 예측과 인용 문서만으로 기계적으로 나눈 것입니다. 논문에 "오류 유형별 비율"을 보고하려면 `manual_label`을 사람이 채워야 합니다.

## 비용 감각

조건 5개 × seed 5개 × 100쌍이면 약 2,500회 호출입니다. 여기에 `posthoc_filter` 재생성분과 B5(반복 횟수만큼)가 추가됩니다.
CI 자체는 seed 하나로 계산하므로, 예산이 부족하면 `PLRE_SEEDS=0`으로 먼저 돌려도 P0 판단에는 충분합니다.

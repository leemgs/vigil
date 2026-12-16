# ARR Responsible NLP Research Checklist — VIGIL (ACL 2027)

작성일: 2026-10-23. 이 파일은 논문 빌드에 포함되지 않습니다.
ARR 제출 폼에 그대로 옮겨 적을 수 있도록, 항목별 답·근거 위치·영문 서술 초안을 정리했습니다.
질문 목록은 공식 페이지(aclrollingreview.org/responsibleNLPresearch)에서 가져왔습니다.

**왜 중요한가:** ARR은 관련 질문에 **근거 섹션이나 사유를 체계적으로 제시하지 않은 제출물을 desk reject**합니다.
"No"라고 답해도 되지만, 반드시 사유를 적어야 합니다. "No" 자체는 거절 사유가 아닙니다.

섹션 번호는 현재 빌드(`main.aux`) 기준입니다. Limitations와 Ethical Considerations는 번호 없는 섹션입니다.
본문 §1–§8, 부록은 다음과 같습니다.
A 트리아지·보고서 평가 / B 엣지 추출 / C P2 / D 오류 전파 / E ablation / F 이론·보정·backbone / G 하이퍼파라미터·모델 / H P1

2026-12-16: B2·B4·C1·C4·D5의 붙여넣기용 문장을 채웠습니다. 저장소에 근거가 없는 사실(GPU 시간, 주석자 특성, 필터링 여부, 외부 약관)은 지어내지 않고 "저자 확인 필요"로 표시했습니다.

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
| B2 라이선스·이용 조건 | Yes (부분) | Ethical Considerations ("Data governance") | **보완 필요:** P1 파일럿이 쓴 CAP와 CONAN의 이용 조건이 원고에 없습니다. |
| B3 의도된 용도 | Yes | Ethical Considerations ("Data governance": research use, not automated legal decisions; P2 citator under institutional subscription) | |
| B4 개인정보·불쾌 콘텐츠 | Yes (부분) | Ethical Considerations ("Data governance": party/counsel names from public filings, no other personal information) | 불쾌 콘텐츠 점검 여부는 서술 없음 → 아래 초안 |
| B5 산출물 문서화 | Yes | §4.1, Table 2, Limitations ("Extractor quality…": U.S.-federal, large-defendant skew) | |
| B6 통계·분할 | Yes (부분) | §4.1, Table 2, §5.1, §4.3 | held-out 372쌍 파일은 소실되어 재계산 불가. 100쌍 대체 셋의 라벨은 저자 제안(§4.3) |

**B2 보완 초안 (붙여넣기용, 2026-12-16 채움):** "The P1 pilot uses the Caselaw Access Project corpus and the Constitution Annotated table of overruled Supreme Court decisions. Both are publicly released U.S. legal materials (the former released by the Harvard Library Innovation Lab as open data, the latter a U.S. government publication); we use them for non-commercial research only and redistribute neither, releasing only identifiers and derived labels."
→ **저자 확인 필요:** CAP의 현재 이용 조건(라이선스 문구)과 CONAN 사용 방식은 제가 네트워크로 확인하지 못했습니다. 위 문장은 제 기억에 근거하므로, 제출 전에 두 출처의 공식 약관과 대조하십시오. 파일럿이 실제로 재배포 없이 파생 라벨만 공개하는 것이 맞는지도 확인하십시오.

**B4 초안 (불쾌 콘텐츠, 붙여넣기용):** "Records are public U.S. federal court filings, and the data we plan to release consist of docket metadata and machine-generated summaries. We did not run a dedicated offensive-content filter; the filings are legal records of AI-related disputes, and the annotators who read them reported no concerns." → **저자 확인 필요:** 마지막 절(주석자 보고 없음)과 "필터를 돌리지 않았다"는 사실은 저장소에 근거가 없습니다. 사실이 아니면 해당 문장을 고치거나 지우십시오.

## C. 계산 실험

| 항목 | 답 | 근거 위치 | 비고 |
|---|---|---|---|
| C1 파라미터 수·총 연산량·인프라 | **No (부분)** | App. G ("Models, compute, and software") | GPT-4o API 총 연산량은 통제 실험분(901호출, 입력 281,202 / 출력 41,636 토큰)만 보고됨. Llama-3.1-70B GPU 시간은 없음 |
| C2 실험 설정·하이퍼파라미터 | Yes | §5.1, App. G (Table: hyperparameters; "Runs and seeds") | 임계값은 validation으로 튜닝, `w(·)`는 고정 schedule |
| C3 기술통계(오차 막대 등) | Yes (부분) | Limitations ("Statistical uncertainty"), §5.4 Table 3, App. I, App. F, App. E | 372쌍 비교는 여전히 점추정이고 CI 없음. 100쌍 통제 실험은 paired bootstrap 95% CI 보고(Table 3, App. I). P0 CI 항목은 100쌍에 대해 완료, 372쌍에는 불가(파일 소실) |
| C4 사용 패키지·설정 | Yes (부분) | App. G | 패키지 요구사항은 보충 평가 스크립트의 의존성 파일(`>=` 범위, 고정 아님)에만 있음. 고정 목록은 저자가 생성 |

**C1 사유 초안 (붙여넣기용):** "Parameter counts are reported for open models (Llama-3.1-70B; App. G). GPT-4o and the OpenAI embedding model are accessed through an API, and their parameter counts are not public. The controlled re-run of Section 5.4 made 901 API calls (281,202 prompt and 41,636 completion tokens, about USD 1.11; App. I). We did not log total API usage or GPU hours for the remaining experiments." → **저자 확인 필요:** 마지막 문장이 사실이면 그대로 두고, 로그가 있으면 총 호출·토큰과 Llama-3.1-70B의 GPU 종류·시간(제가 알 수 없음)으로 바꾸십시오.

**C3 사유 초안:** "The tables built on the 372-pair held-out set are point estimates without confidence intervals (Limitations, 'Statistical uncertainty'); that file and its per-instance predictions were lost to a hardware failure. A 100-pair replacement with author-reviewed, confirmed labels (100/100) is included, and the single-call controlled re-run on it (\S5.4, App. I) reports paired bootstrap 95% CIs and a non-distractor subset. In that re-run the gate reduced F1 loss and stale citations relative to the ungated conditions but the label-carrying condition did not reproduce the pipeline's F1 gain, which we report as a qualifying result."
→ 372쌍 CI는 파일 복구 없이는 불가. 100쌍 CI는 완료.

**B6 사유 초안:** "Splits are stratified by year and litigation type (cases) or by product archetype and year (PLRE). The original 372-pair PLRE test file was lost to a hardware failure. The replacement 100-pair set (20 pairs per archetype, 20 stale-authority distractor pairs) carries an author-reviewed, confirmed label per row (100/100) and is reported separately from the original point estimates as a small, single-reviewer controlled re-run."

**C4 보완 (확인된 사실만):** 보충 평가 스크립트의 의존성은 `openai>=1.40.0`, `numpy>=1.24.0`, `pytest>=7.0`입니다(`requirements.txt`, 고정 버전 아님). 제출 시점에 `pip freeze`로 고정 목록을 만들어 두십시오. BM25 구현, re-ranker, conformal 보정 코드의 이름·버전은 저장소에 없어 저자만 알 수 있습니다(`[AUTHORS: package names/versions]`).

## D. 사람 주석자

| 항목 | 답 | 근거 위치 | 비고 |
|---|---|---|---|
| D1 지시문 전문 | **No** | §4.2, Ethical Considerations ("Annotators and raters") | 가이드라인은 데이터셋과 함께 공개할 예정이며(원고에 "공개 예정"으로 명시), 논문에는 싣지 않음 |
| D2 모집·보상 | Yes | Ethical Considerations ("Annotators and raters": institutional staff within regular paid duties) | |
| D3 동의 | Yes | Ethical Considerations ("Annotators and raters": written task description, verbal consent recorded) | |
| D4 윤리 심의 | Yes | Ethical Considerations ("Annotators and raters": determined not to be human-subjects research under institutional policy) | |
| D5 주석자 인구통계 | **No** | — | 서술 없음 |

**D1 사유 초안:** "The full annotation guidelines, including the task description given to annotators, will be released with the dataset upon publication."

**D5 사유 초안 (붙여넣기용, 생략 사유 선택지):** "We do not report annotator demographics: the group is small (three adjudicators, two report raters) and individual characteristics could identify them. All were legal research specialists employed by the authors' institution (Ethical Considerations)." → **저자 결정 필요:** 생략하는 쪽으로 썼습니다. 국가·경력 연수를 보고하려면 직접 적어야 합니다(제가 알 수 없음).

## E. AI 도구 사용

| 항목 | 답 | 근거 위치 |
|---|---|---|
| E1 AI 도구 사용 공개 | Yes | Ethical Considerations ("Use of AI assistants") |

---

## 제출 전 저자 할 일 요약

1. **C1:** 총 연산량(API 호출·토큰, GPU 종류·시간)을 기재합니다. 통제 실험분 호출·토큰은 확보됨(App. I) — Llama-3.1-70B GPU 시간은 여전히 필요합니다.
2. **B2:** CAP·CONAN 이용 조건을 확인하고 Ethics에 한 문장을 추가합니다.
3. **D5:** 주석자 특성을 보고하거나 생략 사유를 적습니다.
4. **C4:** 패키지 이름과 버전을 App. G에 넣습니다(권장).
5. **C3:** ~~P0 bootstrap CI를 마치면 답을 "Yes"로 갱신합니다.~~ **완료(2026-12-16):** 100쌍 통제 실험에 paired bootstrap 95% CI를 넣었습니다(Table 3, App. I). 372쌍 표는 파일 소실로 점추정 유지.
6. **라벨 확인(2026-12-15 추가, 완료):** 100쌍 라벨은 저자 검토로 100/100 확정되었습니다. 결과는 "author-reviewed, single-reviewer, 100 pairs"로만 표기합니다.
7. **재현성(2026-12-15 추가):** 372쌍 held-out 파일과 예측값이 소실되었습니다(§4.3). 논문의 점추정을 재계산할 계획이 없다면 재현성 항목에 그 사실과 100쌍 대체 셋의 지위를 그대로 적으십시오.
8. **AI 사용 공개(2026-12-16 갱신):** 보충 스크립트가 이제 논문 데이터(100쌍)로 실행되었으므로 Ethics의 "실행된 적 없음" 문장을 "authors' direction으로 실행, 그 결과는 §5.4/App. I에서만 나옴"으로 바꿨습니다. 제출 전에 이 표현을 다시 확인하십시오.
9. **pdflatex 빌드(남음):** 이 환경에는 `pdflatex`가 없어 `main.pdf`를 다시 빌드하지 못했습니다. 빌드 후 새 표(Table 3) 폭, `tab:controlled`·`sec:controlled`·`app:controlled` 참조, `??`를 확인하십시오.

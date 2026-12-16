# 보충 자료(supplementary) 약속 대조표 — ACL 2027 제출용

작성일: 2026-12-13, 갱신: 2026-12-14, 2026-12-16. 이 파일은 논문 빌드에 포함되지 않습니다.

**배경:** 원고는 처음에 데이터셋·지침 등을 제출과 함께 제공한다고 썼지만, 저장소에는 평가 스크립트뿐이었습니다.
저자 결정(2026-12-14)에 따라 **약속을 줄였습니다.** 지금 확인할 수 있는 것(평가 스크립트)만 현재형으로 두고,
나머지는 "공개 예정(upon publication)"으로 낮췄습니다. 리뷰어가 보충 자료를 열었을 때 약속한 자료가 없는 상황을 피하기 위해서입니다.

## 현재 원고의 약속 대 현황

| 자료 | 원고 위치 | 현재 표현 | 저장소 현황 |
|---|---|---|---|
| 평가 스크립트 | 초록, §4.2, 부록 G | 보충 자료로 제공 | **있음.** `make_supplementary.sh`로 익명 zip 생성 |
| 사전 라벨러 점수표 | §4.2 | 본문 부록 A(Table 5) | **있음 (본문에 수록)** |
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
- 초록: "plan to release the dataset, label provenance, and guidelines".

## 익명 zip 만들기

```bash
cd experiments
ANON_PATTERNS='<저자 이름|아이디|소속 키워드>' ./make_supplementary.sh -o dist/supplementary_anonymous.zip
# 이후에 추가 자료가 생기면: -x /path/to/extra_dir  (extra/ 아래에 들어가며 같은 검사를 받음)
```

- 이메일, GitHub·GitLab 사용자 URL, ORCID, 홈 경로, `Signed-off-by` 줄과 `ANON_PATTERNS`의 이름을 모든 텍스트 파일에서 검사하고,
  하나라도 나오면 zip을 만들지 않습니다. **`ANON_PATTERNS`에 저자 이름·아이디·소속을 반드시 넣으십시오.**
- PDF의 Author·Title 메타데이터도 검사합니다. 이미지·Office·압축 파일은 검사하지 못하므로 목록을 보고 직접 확인하십시오.

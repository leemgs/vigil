# 보충 자료(supplementary) 약속 대조표 — ACL 2027 제출용

작성일: 2026-12-13. 이 파일은 논문 빌드에 포함되지 않습니다.

**왜 중요한가:** 원고는 아래 자료를 "공개한다 / 보충 자료로 제공한다"고 약속합니다. 리뷰어는 이 약속을 확인하고,
약속한 자료가 없으면 재현성 점수와 신뢰도가 떨어집니다. 보충 자료에 저자 정보가 남아 있으면 이중맹검 위반으로
desk reject될 수 있습니다.

## 약속 대 현황

| # | 약속 (원고 위치) | 저장소 현황 | 필요한 조치 |
|---|---|---|---|
| 1 | 평가 스크립트 (초록, §4.2) | **있음** `experiments/plre_reexperiment/` (PLRE 평가 harness, 테스트 13개) | `make_supplementary.sh`로 익명 zip 생성 |
| 2 | VIGIL-Dataset 레코드와 라벨 출처(per-record provenance) (초록, §4.2, Ethics) | 없음 (양식과 가상 예시 3쌍만) | **저자가 준비** |
| 3 | 주석 지침 전문과 IRB 면제 판단 기록 (§4.2, Ethics, Limitations) | 없음 | **저자가 준비** |
| 4 | split 파일, seed (§4.2) | 없음 (양식만) | **저자가 준비** |
| 5 | 방어자 빈도표 (§4.1) | 없음 | 저자가 데이터셋에서 산출 |
| 6 | SCOTUS testbed: 질의, 관련성 판단, gold closure, 코퍼스 식별자, scorer (부록 H) | 없음 | **저자가 준비** |
| 7 | P2 crosswalk, 표집 seed, 일치도 통계 (부록 C, Ethics). 상용 citator 내용은 제외 | 없음 | **저자가 준비** |
| 8 | 센싱 파이프라인 문서 (§3.1: "supplementary material에 문서화") | 없음 | 문서를 제공하거나 해당 문장을 지움 |
| 9 | 사전 라벨러 점수표 (§4.2) | **본문에 복원함** (부록 A, Table 5) | 완료 |
| 10 | "공개 코드의 의존성 파일에 패키지 버전 고정" (부록 G) | harness의 `requirements.txt`는 `>=` 범위이고 고정되지 않음. 주 파이프라인 코드는 없음 | 실제 실행 환경에서 `pip freeze`로 고정 목록 생성 |

2–8번은 원고에 근거가 되는 자료가 저장소에 없어 제가 만들 수 없습니다(만들면 데이터를 조작하는 일이 됩니다).

## 익명 zip 만들기

```bash
cd experiments
ANON_PATTERNS='<저자 이름|아이디|소속 키워드>' \
  ./make_supplementary.sh -o dist/supplementary_anonymous.zip \
  -x /path/to/dataset -x /path/to/guidelines -x /path/to/scotus_testbed
```

- 이메일, GitHub·GitLab 사용자 URL, ORCID, 홈 경로, `Signed-off-by` 줄과 `ANON_PATTERNS`에 적은 이름을 모든 텍스트
  파일에서 검사하고, 하나라도 나오면 zip을 만들지 않습니다.
- **`ANON_PATTERNS`에 저자 이름, 아이디, 소속을 반드시 넣으십시오.** 스크립트는 저자가 누구인지 모릅니다.
- PDF의 Author·Title 메타데이터도 검사합니다. 이미지, Office 파일, 압축 파일은 검사하지 못하며, 그런 파일이 있으면
  목록을 출력하니 메타데이터를 직접 확인하십시오.
- zip의 수정 시각은 지워지고, 한국어 README와 저장소 내부 경로는 포함되지 않습니다.

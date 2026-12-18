# 최근 3년 ACL Best Paper 공통점 분석과 VIGIL 논문 대응

작성일: 2026-12-18 · 이 문서는 논문 빌드에 포함되지 않습니다.

## 1. 확인한 수상작과 확인 수준

| 연도 | 논문 | 확인 수준 |
|---|---|---|
| 2026 | The Imperfective Paradox in Large Language Models (Ma, Miyao) | [ACL 2026 공식 페이지](https://2026.aclweb.org/program/best_papers/)에 최상단 3편으로 게재. 페이지에 범주 제목이 없어 "Best Paper" 표기는 검색 요약에 의존 |
| 2026 | Memory Efficiency and Resource-Rational Encoding in Sentence Processing (Xu, Dillon, Futrell) | 위와 같음 |
| 2026 | Characterizing the Expressivity of Local Attention in Transformers (Li, Cotterell) | 위와 같음 |
| 2025 | Native Sparse Attention: Hardware-Aligned and Natively Trainable Sparse Attention | ACL Anthology 2025.acl-long.1126, 수상 보도로 확인 |
| 2025 | Language Models Resist Alignment: Evidence From Data Compression | ACL Anthology 2025.acl-long.1141의 Award: Best Paper |
| 2025 | 나머지 2편 | **미확인** (위원회 보고서에 best paper 4편이라고만 확인) |
| 2024 | Deciphering Oracle Bone Language with Diffusion Models; Causal Estimation of Memorisation Profiles; Natural Language Satisfiability; Mission: Impossible Language Models; Why are Sensitive Functions Hard for Transformers | 2차 자료(hyper.ai) 기반. 공식 목록 미확인, 7편 중 5편만 확인 |

표본은 확인된 약 10편이며, 아래 공통점은 이 표본에 대한 제 해석입니다. 위원회의 선정 기준을 직접 확인한 것이 아닙니다. 2026년 페이지에는 심사 근거문이 없습니다.

## 2. 공통점 (표본 기준)

1. **하나의 선명한 개념적·이론적 주장.** 표현력(expressivity) 정리, 민감 함수의 학습 난이도, 데이터 압축으로 본 정렬 저항, 자연어 충족가능성처럼 형식적 근거가 있는 주장이 다수입니다.
2. **언어 모델 또는 언어 자체에 대한 근본 질문.** 응용 시스템보다 모델의 능력과 한계, 언어 처리의 원리를 묻습니다. 언어학·인지과학 연결(imperfective, 문장 처리의 기억 효율, minimal-pair 방식의 불가능 언어)이 반복됩니다.
3. **통제된 실험 설계.** 변수를 하나씩 분리해 가설을 검증하는 방식(불가능 언어 대조, 기억 프로파일의 인과 추정)입니다.
4. **큰 효과 또는 큰 일반성.** 새로운 아키텍처의 효율, 또는 모델 전반에 적용되는 결론입니다.
5. **짧고 개념적인 제목과 명확한 한 줄 메시지.**
6. **규모와 엄밀성.** 재현 가능한 자료와 충분한 표본 위에서 주장합니다.

## 3. VIGIL 논문의 현재 위치 (솔직한 평가)

- **맞는 점:** 하나의 선명한 개념 주장("효력 종료는 날짜가 아니다"), 통제된 대조(같은 구절, 라벨 표시 여부만 다름), 명시적 한계 서술, 짧은 개념적 제목.
- **맞지 않는 점:**
  - 응용·도메인 논문이라 근본 질문형 수상작과 결이 다릅니다. 법률 RAG 시스템이 best paper에 오른 사례는 확인된 표본에 없습니다.
  - 핵심 수치(372쌍)가 유실됐고, 재현 가능한 세트는 100쌍이며 라벨이 저자 검토입니다.
  - 효과의 통계적 근거가 약합니다(McNemar p=0.38, 0.06).
  - 모델 하나, 프롬프트 하나입니다.
- **현실적 판단:** 이 상태에서 best paper는 낮은 확률의 목표이며, 어떤 편집으로도 보장할 수 없습니다. accept 가능성을 높이는 방향이 현실적입니다.

## 4. 이번에 직접 반영한 것

- **형식적 근거 보강:** 2번 공통점에 대응해 Proposition 1을 추가했습니다(본문 §2, 증명은 부록).
  - (i) 문서 국소 필터는 베이즈 오류 E[min(p, 1−p)] 이하로 내려갈 수 없고, 날짜 필터는 모든 폐쇄 판례를 통과시킵니다.
  - (ii) 게이트의 stale 통과율은 폐쇄 edge 누락률 이하입니다.
  - 초등적 결과이며 학습이론적 보장이 아니라고 부록에 명시했습니다. 기존 edge 마스킹 실험(Table 1, RQ2)과 연결됩니다.
- 이미 반영된 것: 주장 수위 조정(방향이지 크기가 아님), 범위 축소(에이전트 루프 부록 이동), 아티팩트 공개 상태 표.

## 5. 저자만 할 수 있는 보강 (우선순위)

1. 372쌍 복구 또는 독립 주석자 1명 이상의 100쌍 재검토. 수정 없이는 증거 수준이 올라가지 않습니다.
2. 다른 모델(오픈 가중치 포함)과 여러 프롬프트로 라벨 표시 대 제거 대조 반복, 신뢰구간 보고.
3. 판례 49건의 모델 사전지식 통제(익명화한 판례, 컷오프 이후 판례).
4. 이 대조를 일반 RAG의 시간 민감 근거 문제로 확장한 일반성 검증(법률 외 도메인 1개 이상). 근본 질문형 논문에 가까워지는 가장 큰 경로입니다.

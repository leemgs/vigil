# VIGIL 참고문헌 라이브 전수 검증 · 주장–문헌 정합성 감사 및 갱신 (2027-01-02)

<!-- at-a-glance -->
> **이 문서로 알 수 있는 것:** 참고문헌 73개 전수 라이브 재검증과 **주장–문헌 정합성 감사**(2027-01-02) — 본문 문구 3건 수정, DOI·arXiv·URL·판례 검증 상세, 빌드·재현 결과, 73개 검증표.

## 한눈에 보기

| 항목 | 값 | 근거(아래 절) |
|---|---|---|
| `.bib` 전체 항목 | **73개** (중복 0, 필수 필드 누락 0) | §1 |
| 9쪽 PDF 실제 인용 | **30개** (`\bibitem` 30과 1:1) | §1 |
| 슬림 부록만 인용 · 미인용 | 13개 · 30개 | §1, §6 |
| DOI 라이브 검증 | **45개** (Crossref 43/43 HTTP 200 + arXiv DOI 2) | §1, §3-1 |
| URL 검증 | 56개 (200: 51 · 발행사 봇 차단 403: 5) | §1, §3-4 |
| 철회 | ✅ 0 | §1 |
| `.bib` 메타 오류 수정 | ✅ 0 (`references.bib` 무변경) | §1, §2-C |
| 본문 주장–문헌 정합성 수정 | 🔧 **3건** (`paper/060-related.tex`) | §2-A |
| 검증 | `reproduce_vigil.py --mode bare` 95/95 · `pytest` 154 passed, 155 skipped, 0 failed | §7 |
| `paper/main.pdf` | **9쪽** (7+2) · 참고문헌 30개 | §7 |

**검증 경로별 항목 수** (§1):

```mermaid
xychart-beta
    title "라이브 검증 대상 수"
    x-axis [ "URL", "DOI", "ACL Anthology bib", "arXiv ID", "OpenReview", "PMLR" ]
    y-axis "개수" 0 --> 60
    bar [56, 45, 23, 9, 3, 2]
```

**73개 항목의 인용 위치** (§1):

```mermaid
pie showData
    title 73개 bib 항목의 인용 위치
    "9쪽 본문 인용" : 30
    "슬림 부록만 인용" : 13
    "미인용 (검증 후 유지)" : 30
```

**이번 감사의 2단 구조**:

```mermaid
flowchart TD
    B["references.bib 73개"] --> M["1단: 메타데이터 라이브 대조<br/>DOI, arXiv, ACL, PMLR, URL, 판례"]
    B --> C["2단: 본문 인용 30개의 주장을<br/>인용 문헌 초록·본문과 대조"]
    M --> R1["메타 오류 0<br/>bib 무변경"]
    C --> R2{"주장과 문헌이 부합?"}
    R2 -- 예 --> OK["✅ 유지"]
    R2 -- 아니오 --> FIX["✏️ 060-related.tex 문구 3건 수정"]
    FIX --> BLD["재빌드 9쪽<br/>pdflatex 교차 빌드도 9쪽"]
```

> [!NOTE]
> 73개 전수 검증표(§9)는 아래에 접어 두었습니다. `--mode full`은 `outputs/`가 없는 스냅샷이라 exit 2로 끝나며, 이는 논문 §4.3의 공시와 같습니다.

---

- 저장소: `leemgs/vigil` (로컬 `/workspace/repos/vigil`). 브리프 기준 base commit `cd51660e1e4d196c2366fb91c3d81b6b26ed969b` → 감사 전 `origin/main` HEAD **`acf9473343ccb7f7fd89eb25a1a44b1cf12b25d0`** (`cd51660`의 후속이며 `cd51660`을 조상으로 포함함을 확인).
- 감사 대상: IJCAI 2027 제출 9쪽 빌드(`paper/ijcai_main.tex` → `paper/main.pdf`)의 본문(7쪽) + Ethical Statement/Use of AI/References(2쪽). 보충 슬림 부록(`paper/110-appendix-slim.tex`)의 인용도 함께 점검.
- 감사일: 2027-01-02 (KST).
- 원칙: DOI·쪽번호·저자·URL·판례 정보는 라이브 API/페이지가 반환한 값만 사용했다(추정·날조 0). `references.bib`에 저자 소속·이메일 표기는 없고, PDF는 익명(IJCAI 이중맹검) 상태를 유지한다.
- 라이브 대조 출처: Crossref REST(`api.crossref.org/works/<doi>`), arXiv API(`export.arxiv.org/api/query`), OpenAlex(`api.openalex.org`), ACL Anthology(논문 페이지 + 공식 `.bib`), PMLR, NeurIPS Proceedings, JMLR, CEUR-WS, OpenReview(브라우저 세션), doi.org 리졸버, CourtListener(docket 페이지·검색), GovInfo, Iowa Law Review, UW Digital Commons, LexisNexis, Thomson Reuters, 일반 웹 검색.

## 1. 요약

| 항목 | 값 |
|---|---|
| `.bib` 전체 항목 | **73개** (`paper/references.bib`; 키 중복 0, 같은 문헌 중복 0, 필수 필드 누락 0) |
| 9쪽 제출 PDF 실제 인용 | **30개** = 재빌드 `ijcai_main.bbl` `\bibitem` 30개와 1:1 (미정의 0, 미인용 0) |
| 보충 슬림 부록만 인용 | **13개** (본문 30개와 합집합 43개) |
| 어디에도 미인용 | **30개** (삭제하지 않고 전수 라이브 검증 후 유지) |
| DOI 라이브 검증 | **45개**: Crossref 43/43 HTTP 200 + 필드 대조, arXiv DOI 2개(`10.48550/arXiv.2510.08109`, `10.48550/arXiv.2604.14488`)는 arXiv API로 확인 |
| arXiv ID 검증 | **9개** API 레코드 제목·저자·공개일·주석 대조 |
| URL 검증 | **56개**: 51×HTTP 200(리다이렉트 7 포함), 5×HTTP 403(발행사 봇 차단 — DOI 리졸버 타깃/대체 출처로 동일 문헌 확인) |
| OpenReview forum | 3개(ReAct·Voyager·Adaptive Chameleon) 브라우저로 직접 확인 |
| ACL Anthology 공식 `.bib` 대조 | 23개 전부 제목·쪽·연도·게재처·저자 일치 |
| 철회·정정 | 철회 **0**. Crossref `updated-by` 신호 1건(`xiao2021lawformer` — AI Open 2025년 일괄 COI 성명 에라텀, 내용 정정·철회 아님). OpenAlex `is_retracted` 조회 가능 45건 전부 False |
| 법률 인용(법원·docket) | bib 3건 전부 공개 docket과 일치. 본문에 등장하는 레지스트리 판례 노드 9개(+CSL 폐쇄 엣지 원천 4개)를 공개 기록과 대조, 일치 |
| `.bib` 메타 오류 수정 | **0** → `references.bib` 무변경 (`appendix_moved/references.bib`와 MD5 동일 유지) |
| 본문 주장–문헌 정합성 수정 | **3건** (`paper/060-related.tex`; §2-A) |
| `paper/main.pdf` | **9쪽**(7+2), **176,859 바이트**, SHA-256 `1f8966418e20d373c13038de94f56fdf1e0b85655d4713e52591fc4c678c8a6e` (감사 전: 176,997 B, `74b4bd87…`) |
| 검증 스크립트 | `reproduce_vigil.py --mode bare` **95/95 PASS**; `--mode full` 은 exit 2 (`outputs/` 미포함 스냅샷 — 논문 §4.3 공시 그대로); `pytest` **154 passed, 155 skipped, 0 failed** (7 subtests passed) |

## 2. 수정 내역 (Before → After, 전수)

### 2-A. 주장–문헌 정합성 3건 — `paper/060-related.tex`

| # | 수정 전 | 수정 후 | 근거(라이브 확인) |
|---|---|---|---|
| 1 | `legal RAG tools hallucinate citations~\citep{dahl2024hallucinating}` | `legal LLMs hallucinate citations~\citep{dahl2024hallucinating}` | Dahl, Magesh, Suzgun & Ho, *Large Legal Fictions* (J. Legal Analysis 16(1):64–93, 2024)는 ChatGPT 4 등 **public-facing LLM**의 법률 환각(≥58%)을 측정한다. 논문 본문에서 RAG는 환각을 줄이는 기법으로만 언급되며 RAG 도구를 평가하지 않는다. 피인용 문헌의 연구대상을 "RAG tools"라 부른 것은 오귀속. |
| 2 | `under knowledge conflicts, RAG generators over-rely on memory~\citep{lewis2020retrieval,xie2024adaptive}.` | `under knowledge conflicts, RAG generators over-rely on memory~\citep{xie2024adaptive}.` | Xie et al. (ICLR 2024)이 knowledge conflict에서 parametric memory 쪽 confirmation bias/over-reliance를 직접 보고한다(초록: "strong confirmation bias toward parametric memory"). Lewis et al. (NeurIPS 2020)은 RAG가 parametric+non-parametric memory를 결합한다는 원 논문으로 knowledge-conflict/over-reliance 실험은 없다(본문에 "RAG can rely on parametric knowledge" 언급은 있으나 conflict 연구 아님). Lewis는 §1에서 이미 인용하므로 참고문헌 수·목록은 변하지 않음(30개 유지). |
| 3 | `temporal RAG scores against timestamps~\citep{zhang2025mrag,ouyang2025hoh,stuhlmann2026versionrag}` | `temporal RAG scores against timestamps or evaluates outdated evidence~\citep{zhang2025mrag,ouyang2025hoh,stuhlmann2026versionrag}` | MRAG(Zhang et al., Findings EMNLP 2025)는 semantic-temporal hybrid ranking으로 점수화하고 VersionRAG(Stuhlmann et al., arXiv:2510.08109)는 temporal distance로 버전을 라우팅한다. 그러나 HoH(Ouyang et al., ACL 2025)는 timestamp 점수화 기법이 아니라 **outdated information의 영향 벤치마크**이므로 "scores against timestamps"로 묶으면 과잉 일반화. |

- 길이 균형: 세 수정의 순증이 0에 가깝도록 2번에서 `lewis2020retrieval` 인용을 덜어냈다. (초안처럼 2번을 "RAG generators combine parametric and non-parametric memory~\citep{lewis2020retrieval} and, …"로 늘리면 Tectonic은 9쪽이지만 **pdflatex 교차 빌드가 10쪽으로 넘침**을 확인 → 문장을 줄여 두 엔진 모두 9쪽으로 복귀.)
- 인용 수 변동: 없음(본문 고유 인용 키 30개 → 30개, `\bibitem` 30개). 9쪽 PDF 본문 내 반영 확인(§7).

### 2-B. 산출물·문서 동기화

| 파일 | 변경 |
|---|---|
| `paper/main.pdf` | `paper/run.sh`(Tectonic 0.15.0, `SOURCE_DATE_EPOCH=1798588800`)로 재빌드. 176,997 → **176,859 B**, SHA-256 `74b4bd87…` → **`1f8966418e20d373c13038de94f56fdf1e0b85655d4713e52591fc4c678c8a6e`** |
| `paper/060-related.tex` | 위 3문장 수정 (3,809 → 3,816 B) |
| `experiments/plre_reexperiment/MANIFEST_SHA256.csv` | `paper/060-related.tex`, `paper/main.pdf`, `README.md` 행의 bytes/SHA-256 갱신 + `docs/reference_audit_2027-01-02.md` 행 추가 |
| `README.md` | "26 references" → "30 references"(현재 PDF 실제 `\bibitem` 30개), 현재 PDF 해시 갱신, 이번 감사 검증 문단 추가 |
| `docs/reference_audit_2027-01-02.md` | 신규 = 이 보고서 |

### 2-C. 변경하지 않은 것

- `paper/references.bib` — 73개 전 항목을 라이브 대조한 결과 원고 기재가 정확해 무변경. `paper/appendix_moved/references.bib`와 여전히 바이트 동일(MD5 `7c82088f365accacf15d39bd241abb09`).
- `paper/main.bbl` — 레거시 `main.tex` 빌드 산출물(43 `\bibitem` = 본문 30 + 부록 13). `references.bib`와 정합, 무변경.
- `paper/110-appendix-slim.tex`, `paper/appendix_slim.pdf`, `paper/appendix_moved/appendix_moved.pdf` — 인용 변경 없음(부록 인용 15개는 전부 부합, §5), 무변경.

## 3. 라이브 검증 상세

### 3-1. DOI (45개) — Crossref / arXiv

- Crossref: DOI 보유 43개 전부 `HTTP 200`. 제목(정규화 후), 저자 전원(family name), 게재처, 연도, 권·호·쪽, 문헌 유형을 자동 비교하고 불일치·유사도 저하 항목을 수동 확인.
- arXiv DOI 2개(`10.48550/arXiv.2510.08109`, `10.48550/arXiv.2604.14488`)는 Crossref에 없어 arXiv API 레코드로 확인(§3-2).
- 철회·정정 신호: Crossref `update-to`/`updated-by` 검사 결과 1건 검출 — `10.1016/j.aiopen.2021.06.003`(xiao2021lawformer)의 `10.1016/j.aiopen.2024.01.002`: *"Erratum regarding Declaration of Competing Interest statements in previously published articles"*(AI Open vol. 6, pp. 331–332, 2025). AI Open 논문 다수에 대한 **COI 성명 일괄 에라텀**이며 내용 정정·철회가 아니다. 그 외 retraction/correction 신호 없음. OpenAlex `is_retracted` 조회 가능한 45건 모두 `False`.
- **해소한 메타데이터 불일치**(모두 원고 유지, 근거 기록):
  - `hou2025clerc` — Crossref `7898–7913` vs ACL Anthology 공식 페이지·`.bib` **7913–7928** → 원고(7913–7928)가 ACL 공식값과 일치.
  - `robertson2009bm25` — Crossref/OpenAlex(DOI `10.1561/1500000019`, Emerald가 2026년 재예탁)는 `4(1-2):1–174`를 반환하지만, 논문 PDF 자체 헤더가 "Foundations and Trends® in Information Retrieval **Vol. 3, No. 4 (2009) 333–389**, DOI: 10.1561/1500000019"이며 DBLP·Semantic Scholar도 `3(4):333–389`. 원고 기재가 정확(발행사 재예탁 메타데이터 오류).
  - `campos2014temporal` — Crossref `page: 1–41`(ACM은 article 번호와 함께 `15:1–15:41`로 인용). 원고 표기 `15:1--15:41` 유지.
  - `deMartim2025satgraph`, `zhang2025overruled` — Crossref type `book-chapter`(IOS Press FAIA vol. 416, JURIX 2025) ↔ bib `@inproceedings`: 학회 논문집(book chapter)으로 문헌 유형 타당, 유지.
  - `zheng2021legalbert`, `manor2019plain`, `magesh2024hallucination` — Crossref 제목 문자열이 마크업/절단 때문에 짧게 반환됨(각각 "when does pretraining help?", "plain", `<scp>AI</scp>` 포함). ACM DL/arXiv:2104.08671·ACL Anthology W19-2201·OUP 1차 출처의 정식 제목과 원고가 일치.
  - `kasai2023realtimeqa` — Crossref family name `Bras`(given "Ronan Le Bras") ↔ 원고 `Le Bras`: 원고가 정확.
  - `guha2023legalbench` — 실제 저자 40인; bib `and others`는 타당한 관행.
  - `karpukhin2020dense` — `O{\u{g}}uz`(Oğuz) 표기 정확.
  - ACL Anthology 메타 오류 2건: `fan2026legalsearchr1`("Yining, ZHOU"·"Yanbing, WENG"), `zhou2026lexagenthallu`("Yidan, Huang") — Anthology `.bib`이 성/이름을 뒤바꿔 기록. 원고의 `Zhou, Yining` / `Huang, Yidan`이 올바름.

### 3-2. arXiv (9개) — `export.arxiv.org/api/query?id_list=…`

| arXiv ID | 제목·저자 | 비고(라이브) |
|---|---|---|
| 2005.05257 | SARA (Holzenberger et al., 3인) | v3 2020-08-12; CEUR Vol-2645 pp. 31–38과 일치 |
| 2103.14749 | Pervasive Label Errors… (Northcutt et al., 3인) | journal_ref "NeurIPS 2021 Track on Datasets and Benchmarks" |
| 2108.07258 | On the Opportunities and Risks of Foundation Models (Bommasani et al.) | v3 2022-07-12 |
| 2208.02814 | Conformal Risk Control (Angelopoulos et al., 5인) | ICLR 2024 게재 확인(ICLR proceedings 페이지) |
| 2312.10997 | RAG for LLMs: A Survey (10인, 2024-03-27 v5) | 원고 저자 10인과 일치 |
| 2407.21783 | The Llama 3 Herd of Models | v3 2024-11-23 |
| 2510.08109 | VersionRAG (Stuhlmann et al., 5인) | v1 2025-10-09 / v2 2026-11-27, comment "Findings of EACL 2027". 원고 `year=2026`은 인용한 v2 연도이며 OpenAlex는 최초 제출연도 2025로 색인 — 유지·기록 |
| 2511.04703 | Measuring What Matters: Construct Validity in LLM Benchmarks (Bean et al.) | comment "NeurIPS 2025 Track on Datasets and Benchmarks"; 원고 note `arXiv:2511.04703` 일치 |
| 2604.14488 | Controlling Authority Retrieval (Bacellar) | v3 2026-04-28 |

### 3-3. ACL Anthology (23개) · PMLR (2개) · 기타 1차 출처

- ACL Anthology 공식 `.bib` 23건을 받아 제목·쪽·연도·booktitle·저자를 대조: 전부 일치(위 §3-1의 Anthology 저자 표기 오류 2건 제외).
- PMLR: `liska2022streamingqa` → "PMLR 162:13604-13622, 2022" 일치; `cymbler2026fiscalqa` → "Proceedings of the AI for Law Workshop at ICML 2026, PMLR 356:137-149, 2026" 일치.
- JMLR `v24/23-0569`: "24(400):1−79, 2023" 일치. CEUR `Vol-2645`: "A Dataset for Statutory Reasoning… 31-38" 일치.
- Washington Law Review 93(2) (Digital Commons): "93 Wash. L. Rev. 579 (2018)", pp. 579–630 (Georgetown 저장소 PDF와 교차 확인). Iowa Law Review 101: "101 Iowa L. Rev. 657 (2016)", pp. 657–681.
- OpenReview(브라우저 직접 확인): `WE_vluYUL-X` = ReAct, ICLR 2023, 저자 7인(원고와 일치); `ehfRiF0R3a` = Voyager, TMLR accepted, Published 20 Mar 2024, 저자 8인; `auKAUJZMO6` = Adaptive Chameleon or Stubborn Sloth, ICLR 2024 Spotlight(별도 ICLR proceedings 페이지로 교차 확인).
- NeurIPS Proceedings: `chen2021timeqa`(TimeQA), `geifman2017selective`, `lewis2020retrieval`, `wei2022chain`, `shinn2023reflexion` 페이지 HTTP 200 + 초록 대조.
- 정부·데이터: GovInfo `GPO-CONAN-2022` = Senate Doc. 117-12, "The Constitution of the United States of America: Analysis and Interpretation — Analysis of Cases Decided by the Supreme Court… to June 30, 2022", 목차에 "Table of Supreme Court Decisions Overruled by Subsequent Decisions" 포함. Caselaw Access Project: U.S. Reports vols. 1–572(2014년까지), CC0.
- 제품·플랫폼: `courtlistener.com`(REST API v4), LexisNexis Shepard's Citations Service 페이지, Thomson Reuters KeyCite–Westlaw 페이지 HTTP 200.

### 3-4. URL (56개)

- 51×HTTP 200. 그중 리다이렉트 7: ACL 트레일링 슬래시 정규화 4(`/P19-1424`→`/P19-1424/` 등), OpenReview 3은 스크립트 접근 시 `openreview.net/challenge?redirect=…`로 302 → 브라우저 세션으로 forum 페이지 원문(제목·저자·게재 정보) 확인.
- 5×HTTP 403(발행사 봇 차단): `dl.acm.org` ×2, `sciencedirect.com`, `academic.oup.com`, `papers.ssrn.com`.
  - `doi.org` 리졸버 `Location` 확인 결과 4건이 원고 URL과 **동일한 랜딩 URL**임을 확인: `10.1145/3462757.3466088`→`dl.acm.org/doi/10.1145/3462757.3466088`; `10.1145/3586183.3606763`→`dl.acm.org/doi/10.1145/3586183.3606763`; `10.1016/j.aiopen.2021.06.003`→`linkinghub.elsevier.com/retrieve/pii/S2666651021000176`(원고 ScienceDirect URL의 PII와 동일); `10.1093/jla/laae003`→`academic.oup.com/jla/article/16/1/64/7699227`.
  - `papers.ssrn.com/…abstract_id=2606731`은 Cloudflare 403으로 직접 열람 불가. Iowa Law Review·Cornell 법대 페이지·배포 PDF로 문헌(101 Iowa L. Rev. 657, 2016)을 확인했고 링크 자체는 미확인으로 기록.

### 3-5. 법률 인용(판례·docket) — 공개 기록 대조

**bib의 docket 3건 (CourtListener 페이지 확인)**

| 키 | 기재 | 확인 |
|---|---|---|
| `getty_stability_2023` | Getty Images (US), Inc. v. Stability AI, Inc., No. 1:23-cv-00135, D. Del., 2023; "Filed February 2023; later refiled in N.D. California" | docket 66788385: D. Delaware, Date Filed Feb. 3, 2023, Date Terminated Aug. 18, 2025. 2025-08-14 D. Del. 사건 자발적 취하 후 같은 날 N.D. Cal. 3:25-cv-06891-TLT-SK로 재제소(변호인 신고서·Bloomberg Law 보도 교차 확인) — 기재 부합 |
| `nyt_openai_2023` | The New York Times Company v. Microsoft Corporation et al., No. 1:23-cv-11195, S.D.N.Y., 2023 | docket 68117049: S.D. New York, 1:23-cv-11195, Date Filed Dec. 27, 2023, Judge Sidney H. Stein — 부합 |
| `kadrey_meta_2023` | Kadrey et al. v. Meta Platforms, Inc., No. 3:23-cv-03417, N.D. Cal., 2023 | docket 67569326: N.D. California, 3:23-cv-03417, Date Filed July 7, 2023, Judge Vince Chhabria — 부합 |

**본문에 등장하는 레지스트리 판례 노드 (`authority_graph_nodes.csv`, 49개 중)**

- `d_gonzalez_2023` Gonzalez v. Google LLC — U.S. Supreme Court, No. 21-1333, 2023-05-18 (598 U.S. 617, per curiam). §230 쟁점을 판단하지 않고("declined to resolve") Ninth Circuit 판결을 파기환송 — 본문 서술과 일치.
- `d_gonzalez_2021` / `d_gonzalez_2021b` — Gonzalez v. Google LLC, 9th Cir., No. 18-16700, 2021-06-22. 같은 판결(2 F.4th 871)의 이슈별 홀딩 2노드 — 부합.
- `t_andersen_2023` / `t_andersen_2024` — Andersen v. Stability AI Ltd., No. 3:23-cv-00201-WHO (Orrick, J.), N.D. Cal. 2023-10-30 / 2024-08-12 orders(공개 PDF·GovInfo 교차 확인) — 부합. 2024-08-12 order가 2023-10-30 order를 대체(supersedes)하는 관계로 기록된 것은 데이터 레지스트리 판단.
- `t_rawstory_2024` / `t_rawstory_2024b` — Raw Story Media, Inc. v. OpenAI, Inc., S.D.N.Y., No. 1:24-cv-01514-CM (McMahon, J.), order 2024-11-07 (DMCA §1202(b) CMI 청구 Article III standing 기각) — docket 68290709(2024-02-28 제소)·법원 PDF 판결문(24 Civ. 01514, Filed 11/07/24)과 부합.
- `t_intercept_2025` — The Intercept Media, Inc. v. OpenAI, Inc., S.D.N.Y., No. 1:24-cv-01515 (Rakoff, J.), opinion 2025-02-20 (bottom-line 2024-11-21) — §1202(b)(1) 청구 생존, Raw Story와 상충 → 레지스트리의 `not followed` 엣지 근거로 타당.
- CSL 폐쇄 엣지의 나머지 원천: `t_fox_2015`(S.D.N.Y. 13-cv-05315-AKH, 2015-08-25) → `t_fox_2018`(2d Cir. Nos. 15-3885(L), 15-3886(XAP), 2018-02-27, reverses); `t_oracle_fedcir_2018`(Fed. Cir. 17-1118, 2018-03-27) → `t_oracle_scotus_2021`(Google LLC v. Oracle America, No. 18-956, 2021-04-05, reverses) — 실제 기록과 일치.
- 참고: `t_doe_github_2024`의 docket `4:22-cv-06823-JST (Tigar, J.)`도 CourtListener(4:22-cv-06823, N.D. Cal., filed 2022-11-03, Judge Jon S. Tigar)와 일치.

## 4. 본문 인용 주장 정합성 전수(30개)

판정: ✅ 부합 · ✏️ 문구 수정(§2-A)

| 키 | 본문 주장(요지) | 판정 및 근거 |
|---|---|---|
| `lewis2020retrieval` | §1 "RAG는 의미상 유사 문서를 상호교환적 근거로 취급" | ✅ (RAG 원논문의 검색·생성 구조 서술에 부합). §6 "under knowledge conflicts … over-rely on memory"의 공동 인용은 ✏️ 로 수정(#2) |
| `nyt_openai_2023` | "Generative-AI litigation spans copyright, DMCA § 1202, output-reproduction theories" | ✅ S.D.N.Y. 1:23-cv-11195 청구(저작권, DMCA §1202(b) CMI, 부정경쟁 + 출력물 재현 주장)와 부합하는 일반 서술 |
| `grimmelmann2015copyright` | 위 문장의 2차 출처 | ✅ 101 Iowa L. Rev. 657(2016), 자동화된 "읽기"와 저작권 법리 — 배경 문헌으로 타당 |
| `rabelo2022coliee` | "legal textual entailment" / "Legal NLP spans judgment prediction, retrieval and entailment" | ✅ COLIEE 2021 개요: case law·statute law의 retrieval·entailment 5개 태스크 |
| `shepards2024`, `keycite2024` | "상업용 citator는 부정적 treatment를 표시하나 공개된 query-date validity-interval 연산자는 없다" | ✅ Shepard's/KeyCite 제품 페이지 확인(negative treatment flag) |
| `zhang2025mrag` | "temporal RAG scores against timestamps" | ✅ 초록: temporal constraint 분해 + Semantic-Temporal Hybrid Ranking |
| `yao2026lawinforce` | "LawInForce-eCFR은 date-filtered BM25와 authority-first retrieval을 비교" / 표 "amendments, not case law" | ✅ 초록: 805 eCFR/CFR amendment 쌍, BM25-date-filter Recall@1 2.80% vs AuthorityFirst-RAG 30.90% |
| `deMartim2025satgraph` | "SAT-Graph RAG models normative versions" / 표 "normative versions as metadata" | ✅ 초록: LRMoo 기반 versioned Expressions, hierarchical·diachronic·deterministic |
| `cymbler2026fiscalqa` | "systems miss date-applicable versions" | ✅ 초록: Static RAG retrieves the date-applicable version 0% of the time |
| `zhang2025overruled` | "citation analysis treats treatment as edge classification over a static corpus" / "LLM temporal failures" | ✅ SCOTUS 236 판례 쌍의 overruling 관계 식별 평가, era sensitivity(temporal bias) 보고 — 분류 태스크로 묶음 타당 |
| `bacellar2026car` | "assumes a known deterministic authority closure" | ✅ CAR: active authority frontier `front(cl(A_k(q)))`, SCOTUS overruling pairs 평가 — 결정론적 closure 전제 부합 |
| `bean2025construct` | "Construct-validity failures pervade LLM benchmarks" | ✅ 29인 전문가 검토, 445 LLM benchmark 전수 검토 |
| `northcutt2021labelerrors` | "test-set label errors alone destabilize rankings" | ✅ 제목·초록 그대로 |
| `courtlistener2023` | "CourtListener/RECAP sensing front end (not evaluated)" | ✅ 사이트·REST API v4 확인 |
| `robertson2009bm25` | "embedding uses BM25 + a neural re-ranker" | ✅ BM25 원논문(FnT IR 3(4):333–389) — BM25를 검색 파이프라인에 사용한다는 서술 |
| `dahl2024hallucinating` | "legal RAG tools hallucinate citations" | ✏️ → "legal LLMs hallucinate citations" |
| `magesh2024hallucination` | "leading commercial legal-AI tools still hallucinate on 17–33% of queries" | ✅ 초록: "each hallucinate between 17% and 33% of the time"(Lexis+ AI, Westlaw AI-Assisted Research 등) |
| `zhou2026lexagenthallu` | "legal-agent hallucination benchmarks profile such failures" | ✅ LexAgentHallu: 3,414 instances, 18 agents |
| `sadeghian2018semantic` | "citation analysis treats treatment as edge classification" | ✅ legal citation graph의 semantic edge labeling |
| `demir2025validate` | 같은 문장 | ✅ negative treatment multi-label classification benchmark(239 citations) |
| `chen2021timeqa` | "Time-sensitive QA conditions on question time" | ✅ TimeQA: 시간 민감 QA 데이터셋 |
| `dhingra2022timeaware` | "time-aware LMs encode timestamps" | ✅ 초록: "jointly modeling text with its timestamp" |
| `ouyang2025hoh` | "temporal RAG scores against timestamps" | ✏️ → "… or evaluates outdated evidence"로 수정(#3) |
| `stuhlmann2026versionrag` | "temporal RAG scores against timestamps" / "supplied lineages" | ✅ 초록: explicit version lineage, temporal distance ranking |
| `fan2026legalsearchr1` | "LegalSearch-R1 trains temporal consistency into legal agentic search" / 표 "temporal consistency via RL; trained method only" | ✅ 초록: end-to-end RL framework, temporally-indexed data |
| `putta2026casefacts` | "CaseFacts verifies lay claims against Supreme Court precedents" / 표 "Supreme Court validity (supplied); SCOTUS only" | ✅ 초록: colloquial legal claims vs U.S. Supreme Court precedents, temporal validity, Supported/Refuted/Overruled |
| `geifman2017selective` | "selective classification trades coverage for risk" | ✅ 초록: reject option, trading-off coverage |
| `fowler2007network` | "graph representations remain unevaluated directions" | ✅ SCOTUS citation network 분석(26,681 majority opinions) |
| `xie2024adaptive` | "under knowledge conflicts, RAG generators over-rely on memory" | ✅ 초록: confirmation bias toward parametric memory — 단독 인용으로 수정(#2) |

## 5. 보충 슬림 부록(`110-appendix-slim.tex`) 인용 15개

| 키 | 주장 | 판정 |
|---|---|---|
| `shinn2023reflexion` | "B5 Iteration-Matched Self-Refinement (Reflexion-style)" | ✅ |
| `grattafiori2024llama3` | "Llama-3.1-70B" | ✅ Llama 3 Herd 모델 계열 |
| `xiao2024cpack` | "bge" (bge-small-en-v1.5) | ✅ C-Pack(BGE) |
| `wei2022chain`, `yao2022react`, `shinn2023reflexion`, `park2023generative`, `wang2024voyager`, `wang2024multiagent` | "work that leaves termination to the model" | ✅ 묶음 포지셔닝(다소 느슨하나 오귀속은 아님; 부록은 9쪽 제출 PDF 외) |
| `angelopoulos2023conformalrisk` | conformal risk control, `n/(n+1) R̂ + 1/(n+1) ≤ α` | ✅ 초록·본문 식 (4)와 일치 |
| `angelopoulos2021ltt` | "Learn-then-Test grid with fixed-sequence testing" | ✅ |
| `geifman2017selective` | conformal risk control 묶음 | ✅ |
| `conan2022` | "Constitution Annotated table of overruled U.S. Supreme Court decisions" | ✅ 2022판 목차에 해당 표 포함 |
| `cap2024` | "Caselaw Access Project opinions" | ✅ |
| `robertson2009bm25` | "Hosts are BM25" | ✅ |
| `chalkidis2020legalbert` | "LegalBERT" | ✅ LEGAL-BERT (Findings EMNLP 2020) |

## 6. 중복·미인용·형식 점검

- 키 중복 0, 동일 문헌 중복 0, 필수 필드(author/title/year) 누락 0, 깨진 인용 키 0.
- 미인용 30개(`barale2025lextime`, `bommasani2021opportunities`, `campos2014temporal`, `chalkidis2019neural`, `chalkidis2022lexglue`, `chen2022rich`, `gade2025tempralm`, `gao2023retrieval`, `getty_stability_2023`, `guha2023legalbench`, `henderson2023foundation`, `holzenberger2020sara`, `hou2025clerc`, `huang2021efficient`, `kadrey_meta_2023`, `karpukhin2020dense`, `kasai2023realtimeqa`, `levendowski2018copyright`, `li2025tgrag`, `liska2022streamingqa`, `longpre2021entity`, `manor2019plain`, `molfetta2026sycophants`, `nam2026timelyrag`, `qian2024timer4`, `xiao2021lawformer`, `yang2026lifecycle`, `zhang2021situatedqa`, `zhao2026canlegal`, `zheng2021legalbert`) — 삭제하지 않고 전수 라이브 검증 후 유지.
- 부록만 인용 13개: `angelopoulos2021ltt`, `angelopoulos2023conformalrisk`, `cap2024`, `chalkidis2020legalbert`, `conan2022`, `grattafiori2024llama3`, `park2023generative`, `shinn2023reflexion`, `wang2024multiagent`, `wang2024voyager`, `wei2022chain`, `xiao2024cpack`, `yao2022react`.
- `paper/references.bib` = `paper/appendix_moved/references.bib` (MD5 동일). `paper/main.bbl` 43 `\bibitem` = 본문 30 ∪ 부록 13.

## 7. 빌드·검증 결과

| 항목 | 결과 |
|---|---|
| 빌드 | `paper/run.sh` (Tectonic 0.15.0, `SOURCE_DATE_EPOCH=1798588800`, `--outdir .tectonic_out`) exit 0 |
| `paper/main.pdf` | **9쪽** — 본문 p.1–7(§7 Conclusion, Limitations, Ethical Statement가 p.7에서 종료, Ethical Statement p.7 시작), Use of AI p.8, References p.8–9 (30개, `\bibitem` 30 = `\cite` 키 30). 176,859 B, SHA-256 `1f8966418e20d373c13038de94f56fdf1e0b85655d4713e52591fc4c678c8a6e` |
| LaTeX 경고 | 미정의 인용/참조 0, overfull hbox 0, `??` 0. (Tectonic 특유의 "bbl changed" 재실행 안내는 감사 전 HEAD 빌드에서도 동일하게 나타나는 정상 동작이며 최종 PDF는 재현 가능) |
| pdflatex 교차 빌드 | TinyTeX 1.40.29(pdflatex 3.141592653-2.6-1.40.29, TeX Live 2026): **9쪽**, overfull 0, 미정의 0, `\bibitem` 30 — Tectonic 결과와 페이지 구성 동일 |
| PDF 메타·익명성 | Title/Author/Subject 공란, creationDate `D:20261230000000-00'00'`(타임존 없음), producer `xdvipdfmx (0.1)`; PDF 텍스트에 `leemgs`/`Geunsik`/`g.skku`/`Samsung`/`Sungkyunkwan`/`github.com/leemgs` 0건 |
| 재현성 | 감사 전 HEAD를 같은 명령으로 빌드하면 `74b4bd87…`(커밋된 원본과 바이트 동일) 재현 → 빌드 환경·방법 검증됨 |
| `reproduce_vigil.py --mode full` | **exit 2** — "ERROR: --mode full requires stored predictions under …/outputs; use --mode bare on a checkout without outputs/ (this snapshot does not include outputs/; restore the 231 stored files to run --mode full)." 논문 §4.3·README가 공시한 "outputs/ 미포함 스냅샷" 상태와 일치(실행 불가 사유 확인). |
| `reproduce_vigil.py --mode bare` | **95/95 checks passed** (manifest committed 290/290 ok, mismatches 0) — MANIFEST 갱신 후 |
| `pytest -q tests` | **154 passed, 155 skipped, 7 subtests passed** (0 failed, 7.13s) |

## 8. 변경 파일 목록 (이번 커밋)

- `paper/060-related.tex` — 주장–문헌 정합성 3문장 수정
- `paper/main.pdf` — 9쪽 재빌드
- `experiments/plre_reexperiment/MANIFEST_SHA256.csv` — `paper/060-related.tex`, `paper/main.pdf`, `README.md` 갱신, `docs/reference_audit_2027-01-02.md` 행 추가
- `README.md` — 참고문헌 수 26→30, 현재 PDF 해시 갱신, 이번 감사 검증 문단 추가
- `docs/reference_audit_2027-01-02.md` — 신규(= 이 보고서)
- (작업 산출물, 저장소 밖) `downloads/ref-audit-20270102/vigil_ref_audit_20270102.md`, `downloads/ref-audit-20270102/vigil_main.pdf`

## 9. `.bib` 73개 전수 검증표

<details><summary>`.bib` 73개 전수 검증표 (펼치기)</summary>

| # | 키 | 인용 | 식별자 | 라이브 검증 |
|---|---|---|---|---|
| 1 | `getty_stability_2023` | 미인용 | — | URL 200; CourtListener docket 66788385 일치 |
| 2 | `nyt_openai_2023` | 본문 | — | URL 200; docket 68117049 일치 |
| 3 | `kadrey_meta_2023` | 미인용 | — | URL 200; docket 67569326 일치 |
| 4 | `chalkidis2020legalbert` | 부록만 | DOI 10.18653/v1/2020.findings-emnlp.261 | Crossref 200; URL 200; ACL .bib 일치 |
| 5 | `zheng2021legalbert` | 미인용 | DOI 10.1145/3462757.3466088 | Crossref 200; URL 403(봇 차단, DOI 타깃 동일); ACM DL·arXiv 제목 일치 |
| 6 | `xiao2021lawformer` | 미인용 | DOI 10.1016/j.aiopen.2021.06.003 | Crossref 200; URL 403(DOI→동일 PII); COI 일괄 에라텀만 존재 |
| 7 | `holzenberger2020sara` | 미인용 | — | URL 200; arXiv 2005.05257; CEUR pp. 31–38 |
| 8 | `dahl2024hallucinating` | 본문 | DOI 10.1093/jla/laae003 | Crossref 200; URL 403(DOI 타깃 동일); 초록 대조 |
| 9 | `yao2022react` | 부록만 | — | URL 200; OpenReview 브라우저 확인(ICLR 2023) |
| 10 | `shinn2023reflexion` | 부록만 | — | URL 200 |
| 11 | `wei2022chain` | 부록만 | — | URL 200 |
| 12 | `lewis2020retrieval` | 본문 | — | URL 200; 초록·본문 대조 |
| 13 | `karpukhin2020dense` | 미인용 | DOI 10.18653/v1/2020.emnlp-main.550 | Crossref 200; URL 200; ACL .bib 일치 |
| 14 | `henderson2023foundation` | 미인용 | — | URL 200; JMLR 24(400):1–79 |
| 15 | `levendowski2018copyright` | 미인용 | — | URL 200; 93 Wash. L. Rev. 579 (2018), 579–630 |
| 16 | `grimmelmann2015copyright` | 본문 | — | URL 403(Cloudflare); 101 Iowa L. Rev. 657–681 (2016) 교차 확인 |
| 17 | `bommasani2021opportunities` | 미인용 | arXiv:2108.07258 | arXiv API 일치; URL 200 |
| 18 | `huang2021efficient` | 미인용 | DOI 10.18653/v1/2021.naacl-main.112 | Crossref 200; URL 200; ACL .bib 일치 |
| 19 | `manor2019plain` | 미인용 | DOI 10.18653/v1/W19-2201 | Crossref 200; URL 200; ACL .bib 일치 |
| 20 | `courtlistener2023` | 본문 | — | URL 200 |
| 21 | `grattafiori2024llama3` | 부록만 | arXiv:2407.21783 | arXiv API 일치; URL 200 |
| 22 | `park2023generative` | 부록만 | DOI 10.1145/3586183.3606763 | Crossref 200; URL 403(DOI 타깃 동일) |
| 23 | `wang2024voyager` | 부록만 | — | URL 200; OpenReview 브라우저 확인(TMLR 2024) |
| 24 | `gao2023retrieval` | 미인용 | arXiv:2312.10997 | arXiv API 일치; URL 200 |
| 25 | `wang2024multiagent` | 부록만 | DOI 10.1007/s11704-024-40231-1 | Crossref 200; URL 200 |
| 26 | `angelopoulos2023conformalrisk` | 부록만 | — | URL 200; arXiv 2208.02814; ICLR 2024 확인 |
| 27 | `angelopoulos2021ltt` | 부록만 | DOI 10.1214/24-AOAS1998 | Crossref 200 |
| 28 | `geifman2017selective` | 본문 | — | URL 200 |
| 29 | `shepards2024` | 본문 | — | URL 200 |
| 30 | `keycite2024` | 본문 | — | URL 200 |
| 31 | `chalkidis2019neural` | 미인용 | DOI 10.18653/v1/P19-1424 | Crossref 200; URL 200(슬래시 정규화) |
| 32 | `chalkidis2022lexglue` | 미인용 | DOI 10.18653/v1/2022.acl-long.297 | Crossref 200; URL 200(슬래시 정규화) |
| 33 | `rabelo2022coliee` | 본문 | DOI 10.1007/s12626-022-00105-z | Crossref 200 |
| 34 | `dhingra2022timeaware` | 본문 | DOI 10.1162/tacl_a_00459 | Crossref 200; URL 200(슬래시 정규화) |
| 35 | `zhang2021situatedqa` | 미인용 | DOI 10.18653/v1/2021.emnlp-main.586 | Crossref 200; URL 200(슬래시 정규화) |
| 36 | `chen2021timeqa` | 본문 | — | URL 200 |
| 37 | `liska2022streamingqa` | 미인용 | — | URL 200; PMLR 162:13604–13622 |
| 38 | `kasai2023realtimeqa` | 미인용 | DOI 10.52202/075280-2130 | Crossref 200 |
| 39 | `campos2014temporal` | 미인용 | DOI 10.1145/2619088 | Crossref 200 |
| 40 | `fowler2007network` | 본문 | DOI 10.1093/pan/mpm011 | Crossref 200 |
| 41 | `sadeghian2018semantic` | 본문 | DOI 10.1007/s10506-018-9217-1 | Crossref 200 |
| 42 | `guha2023legalbench` | 미인용 | DOI 10.52202/075280-1915 | Crossref 200 |
| 43 | `magesh2024hallucination` | 본문 | DOI 10.1111/jels.12413 | Crossref 200; 초록 대조 |
| 44 | `robertson2009bm25` | 본문 | DOI 10.1561/1500000019 | Crossref 200; 논문 PDF 헤더 3(4):333–389 |
| 45 | `xiao2024cpack` | 부록만 | DOI 10.1145/3626772.3657878 | Crossref 200 |
| 46 | `cap2024` | 부록만 | — | case.law 200; U.S. Reports v.1–572, CC0 |
| 47 | `conan2022` | 부록만 | — | GovInfo GPO-CONAN-2022; Senate Doc 117-12 |
| 48 | `gade2025tempralm` | 미인용 | DOI 10.1109/CAI64502.2025.00019 | Crossref 200 |
| 49 | `qian2024timer4` | 미인용 | DOI 10.18653/v1/2024.emnlp-main.394 | Crossref 200; URL 200 |
| 50 | `longpre2021entity` | 미인용 | DOI 10.18653/v1/2021.emnlp-main.565 | Crossref 200 |
| 51 | `chen2022rich` | 미인용 | DOI 10.18653/v1/2022.emnlp-main.146 | Crossref 200; URL 200 |
| 52 | `xie2024adaptive` | 본문 | — | URL 200; OpenReview 브라우저 확인(ICLR 2024) |
| 53 | `zhang2025mrag` | 본문 | DOI 10.18653/v1/2025.findings-emnlp.167 | Crossref 200; URL 200; ACL .bib 일치 |
| 54 | `ouyang2025hoh` | 본문 | DOI 10.18653/v1/2025.acl-long.301 | Crossref 200; URL 200; ACL .bib 일치 |
| 55 | `li2025tgrag` | 미인용 | DOI 10.1145/3746027.3755628 | Crossref 200 |
| 56 | `nam2026timelyrag` | 미인용 | DOI 10.18653/2026.findings-emnlp.398 | Crossref 200; URL 200 |
| 57 | `stuhlmann2026versionrag` | 본문 | arXiv:2510.08109 | arXiv API 일치; URL 200 |
| 58 | `deMartim2025satgraph` | 본문 | DOI 10.3233/faia251598 | Crossref 200; 초록 대조 |
| 59 | `yao2026lawinforce` | 본문 | DOI 10.18653/2026.aacl-long.42 | Crossref 200; URL 200; 초록 대조 |
| 60 | `cymbler2026fiscalqa` | 본문 | — | URL 200; PMLR 356:137–149; 초록 대조 |
| 61 | `yang2026lifecycle` | 미인용 | DOI 10.18653/2026.groundlm-1.18 | Crossref 200; URL 200 |
| 62 | `bacellar2026car` | 본문 | arXiv:2604.14488 | arXiv API 일치; URL 200; 초록 대조 |
| 63 | `demir2025validate` | 본문 | DOI 10.18653/v1/2025.nllp-1.13 | Crossref 200; URL 200; 초록 대조 |
| 64 | `zhang2025overruled` | 본문 | DOI 10.3233/FAIA251592 | Crossref 200; 초록 대조 |
| 65 | `fan2026legalsearchr1` | 본문 | DOI 10.18653/2026.nllp-1.2 | Crossref 200; URL 200; 초록 대조 |
| 66 | `barale2025lextime` | 미인용 | DOI 10.18653/v1/2025.findings-emnlp.280 | Crossref 200; URL 200 |
| 67 | `molfetta2026sycophants` | 미인용 | DOI 10.18653/v1/2026.acl-long.497 | Crossref 200; URL 200 |
| 68 | `zhou2026lexagenthallu` | 본문 | DOI 10.18653/2026.emnlp-main.2121 | Crossref 200; URL 200; 초록 대조 |
| 69 | `zhao2026canlegal` | 미인용 | DOI 10.18653/2026.nllp-1.28 | Crossref 200; URL 200 |
| 70 | `hou2025clerc` | 미인용 | DOI 10.18653/v1/2025.findings-naacl.441 | Crossref 200; URL 200; ACL 7913–7928 |
| 71 | `putta2026casefacts` | 본문 | DOI 10.18653/v1/2026.acl-long.785 | Crossref 200; URL 200; 초록 대조 |
| 72 | `bean2025construct` | 본문 | — | arXiv 2511.04703 API 일치(NeurIPS 2025 D&B) |
| 73 | `northcutt2021labelerrors` | 본문 | — | arXiv 2103.14749 API 일치(NeurIPS 2021 D&B) |

</details>

## 10. 남긴 메모 · 후속

1. **보충 익명 ZIP**(`experiments/dist/`, gitignored)은 이 클론에 없어 재빌드하지 않았다. ZIP에는 `paper/main.pdf`·`paper/060-related.tex`는 포함되지 않지만 `MANIFEST_SHA256.csv`는 포함되므로, 배포 중인 ZIP이 있으면 갱신된 MANIFEST 기준으로 재생성하는 것이 좋다(`experiments/make_supplementary.sh`).
2. `stuhlmann2026versionrag`: arXiv v2(2026-11-27) 기준 `year=2026` 유지. OpenAlex는 최초 제출연도 2025로 색인한다(선택 사항).
3. `robertson2009bm25`: Crossref/Emerald 재예탁 레코드의 권·호·쪽 오류(4(1-2):1–174). DOI는 유효(200), 논문 원문 PDF 헤더(3(4):333–389)와 원고가 정확 → 유지.
4. `hou2025clerc`: Crossref 쪽(7898–7913)과 ACL 공식(7913–7928) 불일치 → ACL 우선, 원고 유지.
5. `xiao2021lawformer`의 erratum은 AI Open의 COI 성명 일괄 게재 정정이며 연구 내용 정정·철회가 아님.
6. 부록의 "work that leaves termination to the model" 묶음 인용(6편)은 느슨한 포지셔닝이지만 오귀속은 아니어서 수정하지 않았다.

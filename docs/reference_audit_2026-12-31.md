# VIGIL 참고문헌 전수 라이브 검증 감사 (2026-12-31)

<!-- at-a-glance -->
> **이 문서로 알 수 있는 것:** IJCAI 2027 제출본의 참고문헌 71개 전수를 라이브 출처와 대조한 결과(2026-12-31) — 무엇을 고쳤는지(Before → After), 71개 항목별 검증표, 소스 간 충돌과 저자 결정 사항, 재빌드 검증.

## 한눈에 보기

| 항목 | 값 | 근거(아래 절) |
|---|---|---|
| `.bib` 전체 항목 | **71개** (키 중복 0, 미정의 인용 0) | §1 |
| 실재 확인 | ✅ **71 / 71** (가짜·환각 0) | §1 |
| 철회 논문 | ✅ 0 | §1 |
| 9쪽 PDF 실제 인용 | **26개** (`\cite` 26 = `\bibitem` 26) | §1, §3 동기화 |
| 슬림 부록만 인용 · 미인용 | 14개 · 31개 (삭제 없이 검증 후 유지) | §1 |
| 확인된 오류 수정 | 🔧 **3개 항목** (저자 1 · 게재처/유형 2) + `main.bbl` 레거시 3건 동기화 | §2 |
| 검증 DOI 추가 · 공식 URL 추가 | **16개** · **3개** | §2-A |
| 저자 결정 필요(충돌) | ⚠️ 3건 유지 | §4 |
| `paper/main.pdf` | **9쪽** (본문 p.7 종료), 익명 메타데이터 | §5 |

**71개 검증표의 상태 분포** (§3 상태 칸에서 산출):

```mermaid
pie showData
    title 71개 참고문헌 상태
    "일치 (DOI/URL 추가 포함)" : 65
    "수정함" : 3
    "충돌, 원고 유지" : 3
```

```mermaid
xychart-beta
    title "이번 감사의 변경 유형별 건수 (§1, §2)"
    x-axis [ "DOI 추가", "공식 URL 추가", "내용 수정", "main.bbl 동기화" ]
    y-axis "건수" 0 --> 18
    bar [16, 3, 3, 3]
```

```mermaid
flowchart LR
    B["paper/references.bib<br/>71개"] --> L["라이브 대조<br/>Crossref, OpenAlex, arXiv,<br/>ACL Anthology, PMLR, NeurIPS 등"]
    L --> J{"원고 기재와 일치?"}
    J -- 예 --> OK["유지 (DOI/URL만 보강)"]
    J -- 아니오, 근거 명확 --> FIX["수정 3건"]
    J -- 소스 간 충돌 --> KEEP["원고 유지 + 저자 결정 메모"]
    FIX --> R["Tectonic 재빌드<br/>9쪽, 익명성 확인"]
```

> [!NOTE]
> 71개 전수 검증표(§3)는 아래에 접어 두었습니다. 펼치면 원문 그대로 모든 행을 볼 수 있습니다.

---

- 저장소: `leemgs/vigil` (로컬 `reviews/repos/vigil`)
- 감사 대상: IJCAI 2027 제출본 VIGIL (`paper/ijcai_main.tex` → `paper/main.pdf`, 9쪽)
- 감사 전 `main` HEAD: `a8345b9c4eb4487e3476a10588476c397df77d67`
- 라이브 대조 API/출처: Crossref REST (`api.crossref.org/works`), OpenAlex (`api.openalex.org`), arXiv API (`export.arxiv.org/api/query`), ACL Anthology (`aclanthology.org`, 논문 페이지 메타태그·`.bib`), PMLR (`proceedings.mlr.press`), NeurIPS Proceedings (`proceedings.neurips.cc` / `datasets-benchmarks-proceedings.neurips.cc`), IOS Press Ebooks, JMLR, CEUR-WS, DOI resolver (`doi.org`), Digital Commons, Iowa Law Review, CourtListener/PACER docket, GovInfo, LexisNexis/Thomson Reuters 제품 페이지, 일반 웹 검색.
- 감사 기간 중 Crossref는 간헐적 HTTP 429(공유 IP rate limit), OpenAlex는 무료 일일 예산 소진이 있어 polite-pool `mailto`와 항목별 재시도로 100% 조회했습니다. DOI는 **어떠한 것도 추정·날조하지 않았고**, `doi.org` 해석(302 → 발행사 URL) 또는 Crossref 레코드로 확인된 것만 추가했습니다.

## 1. 감사 요약

| 항목 | 값 |
|---|---|
| `.bib` 전체 항목 | **71개** (`paper/references.bib`, 키 중복 0, 미정의 인용 0) |
| 실재 확인(real) | **71 / 71** (가짜·환각 0) |
| 철회(retracted) 논문 | **0** (OpenAlex `is_retracted` 전 항목 해당 없음, Crossref retraction 신호 없음) |
| 9쪽 제출 PDF 실제 인용 | **26개** (재빌드 후 `ijcai_main.bbl` \bibitem 26개 = 본문 `\cite` 키 26개, 1:1) |
| 보충 슬림 부록(`110-appendix-slim.tex`)만 인용 | **14개** (메인 26개와 합집합 40개) |
| 현재 소스에서 미인용 | **31개** (삭제하지 않고 실재·메타 검증 후 유지) |
| 확인된 오류 수정 | **3개 항목**(저자 1건, 게재처/유형 2건) + `main.bbl` 레거시 3건 동기화 |
| 검증 DOI 추가 | **16개** + 게재판 전환으로 교체 2개 |
| 공식 URL 추가 | **3개** |
| `paper/main.pdf` | **9쪽** (본문 p.7 종료, p.8–9 윤리성명·AI 사용·참고문헌), 172,403 bytes, SHA-256 `5d8a1f18adaabcc36b10a0ef43db1ca1041ae8b0ede47a0d23fd0c9a32a064f9` |
| `paper/appendix_moved/appendix_moved.pdf` | **36쪽** (변경 없음), 400,708 bytes, SHA-256 `1462149a8267ba8f097fb4757e7ad69ccf11b4a293d9562d8e026d39945f4f3d` |
| 빌드 | `/workspace/.tools/tectonic` (run.sh 경유), exit 0, LaTeX 오류 0, Overfull hbox 0, 미정의 인용/참조 0, PDF 내 `??` 0, PDF 메타데이터 익명·타임존 없음 |

### 검사 범위 메모

- `paper/references.bib` 71개가 유일한 서지 원본이며, `paper/appendix_moved/references.bib`는 동일 파일의 복사본(감사 전후 MD5 동일 유지)입니다.
- `paper/main.bbl`은 저장소에 추적되는 레거시 빌드 산출물(71개 `\bibitem`, 2026-12-29 생성)입니다. 제출용 9쪽 PDF는 `ijcai_main.tex` 빌드 시 생성되는 `ijcai_main.bbl`(26개)을 사용합니다. `main.bbl`은 오래된 상태 3건(deMartim arXiv preprint 표기, li2025tgrag·zhang2025overruled arXiv preprint 표기)이 있어 `references.bib`와 동일하게 수동 동기화했습니다(§2-B).
- `appendix_moved.pdf`(36쪽)와 `appendix_moved/*.tex`에는 `\cite`가 0개이고 참고문헌 섹션이 없으므로(appendix는 표·결과만 수록) PDF 재빌드는 하지 않았고, `appendix_moved/references.bib`만 최신 `references.bib`와 동일하게 맞췄습니다.

## 2. 수정 내역 (Before → After, 전수)

### 2-A. `paper/references.bib` (내용 수정 3건 + DOI 16건 + URL 3건)

| # | 키 | 수정 전 | 수정 후 | 근거 |
|---|---|---|---|---|
| 1 | `gao2023retrieval` | 저자 11인: … and Sun, Jiawei and **Guo, Qianyu** and Wang, Meng and Wang, Haofen | 저자 10인: … and Sun, Jiawei and Wang, Meng and Wang, Haofen (**Guo, Qianyu 제거**) | arXiv:2312.10997은 v1(2023-12-18) 9인 → v2에 Qianyu Guo 추가(11인) → 현재 v5(2024-03-27, `arxiv.org/abs/2312.10997`) 저자 목록 10인. 최신 arXiv 레코드와 일치시킴(미인용 항목). |
| 2 | `zhang2025overruled` | `@misc` arXiv preprint, eprint 2510.20941, doi 10.48550/arXiv.2510.20941, url arxiv.org/abs/2510.20941 | `@inproceedings`, booktitle *Legal Knowledge and Information Systems (JURIX 2025)*, series FAIA, volume 416, pages 239--250, year 2025, publisher IOS Press, **doi 10.3233/FAIA251592** | DOI 10.3233/FAIA251592 Crossref(2025-12-02, IOS Press book-chapter) + IOS Press Ebooks 페이지("Pages 239-250", "Volume 416: Legal Knowledge and Information Systems") + arXiv:2510.20941 `journal_ref`("Proceedings of the 2025 Conference on Legal Knowledge and Information Systems")·comment("JURIX 2025")·doi 필드와 일치. 【본문 인용 3곳 — PDF 참고문헌 표시가 게재판으로 변경됨】 |
| 3 | `li2025tgrag` | `@misc` arXiv preprint, eprint 2508.01680, doi 10.48550/arXiv.2508.01680, url arxiv.org/abs/2508.01680 | `@inproceedings`, booktitle *Proceedings of the 33rd ACM International Conference on Multimedia (MM '25)*, pages 11880--11889, year 2025, publisher ACM, **doi 10.1145/3746027.3755628** | Crossref 10.1145/3746027.3755628(ACM MM '25, pp. 11880-11889, published 2025-10-27) + `doi.org` 302 → ACM DL. (제목·저자 6인 동일; 미인용 항목) |

**추가한 검증 DOI (16건)** — 모두 ACL Anthology 페이지 메타태그 또는 Crossref 레코드와 `doi.org` 해석으로 확인:

| 키 | 추가 DOI | 확인 |
|---|---|---|
| `chalkidis2020legalbert` | `10.18653/v1/2020.findings-emnlp.261` | ACL 페이지 · DOI 302 |
| `karpukhin2020dense` | `10.18653/v1/2020.emnlp-main.550` | ACL 페이지 · DOI 302 |
| `huang2021efficient` | `10.18653/v1/2021.naacl-main.112` | ACL 페이지 · DOI 302 |
| `manor2019plain` | `10.18653/v1/W19-2201` | ACL 페이지 · DOI 302 |
| `chalkidis2019neural` | `10.18653/v1/P19-1424` | ACL 페이지 · DOI 302 |
| `chalkidis2022lexglue` | `10.18653/v1/2022.acl-long.297` | ACL 페이지 · DOI 302 |
| `dhingra2022timeaware` | `10.1162/tacl_a_00459` | ACL 페이지 · DOI 302 |
| `zhang2021situatedqa` | `10.18653/v1/2021.emnlp-main.586` | ACL 페이지 · DOI 302 |
| `chen2022rich` | `10.18653/v1/2022.emnlp-main.146` | ACL 페이지 · DOI 302 |
| `dahl2024hallucinating` | `10.1093/jla/laae003` | Crossref (JLA 16(1):64–93) · DOI 302 |
| `zheng2021legalbert` | `10.1145/3462757.3466088` | Crossref (ICAIL '21, 159–168) · DOI 302 |
| `park2023generative` | `10.1145/3586183.3606763` | Crossref (UIST '23, 1–22) · DOI 302 |
| `wang2024multiagent` | `10.1007/s11704-024-40231-1` | Crossref (FCS 18(6):186345) · DOI 302 |
| `xiao2021lawformer` | `10.1016/j.aiopen.2021.06.003` | Crossref 제목 검색 (AI Open 2:79–84) · DOI 302 → ScienceDirect PII S2666651021000176(원 URL과 동일 논문) |
| `kasai2023realtimeqa` | `10.52202/075280-2130` | NeurIPS 2023 D&B 페이지(DOI 표기) · OpenAlex · DOI 302 |
| `guha2023legalbench` | `10.52202/075280-1915` | NeurIPS 2023 D&B 페이지(DOI 표기) · OpenAlex · DOI 302 |

**추가한 공식 URL (3건, 기존에 URL/DOI 없던 항목):**

| 키 | 추가 URL | 확인 |
|---|---|---|
| `liska2022streamingqa` | `https://proceedings.mlr.press/v162/liska22a.html` | PMLR v162 페이지(162:13604–13622, 2022) HTTP 200 |
| `chen2021timeqa` | `https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/1f0e3dad99908345f7439f8ffabdffc4-Abstract-round2.html` | NeurIPS D&B 2021 공식 페이지 HTTP 200 |
| `kadrey_meta_2023` | `https://www.courtlistener.com/docket/67569326/kadrey-v-meta-platforms-inc/` | CourtListener docket 67569326 (3:23-cv-03417, N.D. Cal., 2023-07-07) |

> 참고: `named.bst`(IJCAI 2027 공식)는 `doi`/`url` 필드를 출력하지 않으므로(ENTRY 목록에 없음) DOI/URL 추가는 9쪽 PDF의 조판·쪽수에 영향을 주지 않습니다. PDF 참고문헌 표시가 바뀐 것은 #2, #3 두 항목뿐입니다.

### 2-B. `paper/main.bbl` (추적 중인 레거시 산출물 동기화)

| \bibitem 키 | 수정 전 | 수정 후 | 근거 |
|---|---|---|---|
| `deMartim2025satgraph` | arXiv:2505.00039 preprint, 제목 "A structural, temporal, and deterministic approach" | DOI 10.3233/faia251598, 제목 "A hierarchical, temporal, and deterministic approach", JURIX 2025 FAIA 416 pp. 282--287, IOS Press 2025 | `references.bib` 최신값과 일치. Crossref 10.3233/faia251598 + IOS Press Ebooks("Pages 282-287", "Volume 416") 확인 |
| `li2025tgrag` | arXiv:2508.01680 preprint | ACM MM '25 pp. 11880--11889, ACM 2025 | §2-A #3과 동일 |
| `zhang2025overruled` | arXiv:2510.20941 preprint | JURIX 2025 FAIA 416 pp. 239--250, IOS Press 2025 | §2-A #2와 동일 |

### 2-C. 변경하지 않은 파일

- `paper/appendix_moved/appendix_moved.pdf`: 인용·참고문헌 없음 → 변경 없음 (36쪽).
- 본문 서술·실험 수치·표·그림·윤리성명/AI 사용 공시: 무변경(참고문헌만 수정).

## 3. 참고문헌 71개 전수 검증표

상태: ✅ = 라이브 대조 결과 원고 기재와 일치 · ✏️ = 수정함 · ⚠️ = 소스 간 메타데이터 충돌, 원고 유지(§4).

<details><summary>참고문헌 71개 전수 검증표 (펼치기)</summary>

| # | 키 | 참고문헌(저자·연도·게재처) | 검증 출처 / 식별자 | 상태 |
|---|---|---|---|---|
| 1 | `getty_stability_2023` | Getty Images v. Stability AI, No. 1:23-cv-00135 (D. Del., 2023) | CourtListener docket 66788385 (filed 2023-02-03, D. Del.); N.D. Cal. 3:25-cv-06891로 이관·재제소(2025-08-14) 확인 | ✅ |
| 2 | `nyt_openai_2023` | NYT v. Microsoft, No. 1:23-cv-11195 (S.D.N.Y., 2023) | CourtListener docket 68117049; S.D.N.Y. 의견서 23-cv-11195 (filed 2023-12-27) | ✅ |
| 3 | `kadrey_meta_2023` | Kadrey v. Meta, No. 3:23-cv-03417 (N.D. Cal., 2023) | CourtListener docket 67569326; GovInfo 3:23-cv-03417 문서(2023-07-07 제소) | ✅ |
| 4 | `chalkidis2020legalbert` | LEGAL-BERT (Findings EMNLP 2020, 2898–2904) | ACL `2020.findings-emnlp.261` + DOI 10.18653/v1/2020.findings-emnlp.261 | ✅ (DOI 추가) |
| 5 | `zheng2021legalbert` | CaseHOLD / When Does Pretraining Help? (ICAIL 2021, 159–168) | Crossref DOI 10.1145/3462757.3466088 | ✅ (DOI 추가) |
| 6 | `xiao2021lawformer` | Lawformer (AI Open 2:79–84, 2021) | Crossref 제목 검색 DOI 10.1016/j.aiopen.2021.06.003 | ✅ (DOI 추가) |
| 7 | `holzenberger2020sara` | SARA (NLLP 2020, CEUR 2645:31–38) | CEUR-WS Vol-2645 목차("31-38", 저자 3인 일치) + arXiv:2005.05257 | ✅ |
| 8 | `dahl2024hallucinating` | Large Legal Fictions (J. Legal Analysis 16(1):64–93, 2024) | Crossref DOI 10.1093/jla/laae003 | ✅ (DOI 추가) |
| 9 | `yao2022react` | ReAct (ICLR 2023) | OpenReview `WE_vluYUL-X` HTTP 200; OpenAlex(ICLR 2023) | ✅ |
| 10 | `shinn2023reflexion` | Reflexion (NeurIPS 36:8634–8652, 2023) | NeurIPS proceedings 페이지 HTTP 200; OpenAlex 36:8634–8652 | ✅ |
| 11 | `wei2022chain` | CoT Prompting (NeurIPS 35:24824–24837, 2022) | NeurIPS proceedings 페이지 HTTP 200; OpenAlex 35:24824–24837 | ✅ |
| 12 | `lewis2020retrieval` | RAG (NeurIPS 33:9459–9474, 2020) | NeurIPS proceedings 페이지 HTTP 200; OpenAlex 33:9459–9474 | ✅ |
| 13 | `karpukhin2020dense` | Dense Passage Retrieval (EMNLP 2020, 6769–6781) | ACL `2020.emnlp-main.550` + DOI 10.18653/v1/2020.emnlp-main.550 | ✅ (DOI 추가) |
| 14 | `henderson2023foundation` | Foundation Models and Fair Use (JMLR 24(400):1–79, 2023) | JMLR `v24/23-0569.html` ("24(400):1−79, 2023") | ✅ |
| 15 | `levendowski2018copyright` | How Copyright Law Can Fix AI's Implicit Bias (93 Wash. L. Rev. 579, 2018) | Digital Commons WLR vol93 iss2/2 ("93 Wash. L. Rev. 579 (2018)") | ✅ |
| 16 | `grimmelmann2015copyright` | Copyright for Literate Robots (101 Iowa L. Rev. 657–681, 2016) | Iowa Law Review vol.101 iss.2 (2016-01-15); 저자 PDF p.657–681 | ✅ |
| 17 | `bommasani2021opportunities` | On the Opportunities and Risks of Foundation Models (arXiv) | arXiv:2108.07258 (pub 2021-08-16) | ✅ |
| 18 | `huang2021efficient` | Efficient Attentions for Long Document Summarization (NAACL 2021, 1419–1436) | ACL `2021.naacl-main.112` + DOI 10.18653/v1/2021.naacl-main.112 | ✅ (DOI 추가) |
| 19 | `manor2019plain` | Plain English Summarization of Contracts (NLLP 2019, 1–11) | ACL `W19-2201` + DOI 10.18653/v1/W19-2201 | ✅ (DOI 추가) |
| 20 | `courtlistener2023` | CourtListener (Free Law Project, 2023) | courtlistener.com; FLP REST API v4.7 문서(2026-04-25) | ✅ |
| 21 | `grattafiori2024llama3` | The Llama 3 Herd of Models (arXiv, 2024) | arXiv:2407.21783 (pub 2024-07-31) | ✅ |
| 22 | `park2023generative` | Generative Agents (UIST 2023, 1–22) | Crossref DOI 10.1145/3586183.3606763 (UIST '23, 1–22) | ✅ (DOI 추가) |
| 23 | `wang2024voyager` | Voyager (TMLR 2024) | OpenReview `ehfRiF0R3a` HTTP 200; OpenAlex(TMLR 2024) | ✅ |
| 24 | `gao2023retrieval` | RAG for LLMs: A Survey (arXiv:2312.10997) | arXiv:2312.10997v5 (2024-03-27) 저자 10인 확인 | ✏️ 저자 1인 제거 |
| 25 | `wang2024multiagent` | A Survey on LLM-based Autonomous Agents (FCS 18(6):186345, 2024) | Crossref DOI 10.1007/s11704-024-40231-1 | ✅ (DOI 추가) |
| 26 | `angelopoulos2023conformalrisk` | Conformal Risk Control (ICLR 2024) | arXiv:2208.02814 (저자 5인 일치); OpenAlex ICLR 2024 | ✅ |
| 27 | `angelopoulos2021ltt` | Learn then Test (AOAS 19(2):1641–1662, 2025) | Crossref DOI 10.1214/24-AOAS1998 | ✅ |
| 28 | `geifman2017selective` | Selective Classification for DNNs (NeurIPS 30:4878–4887, 2017) | NeurIPS proceedings 페이지 HTTP 200; OpenAlex 30:4878–4887 | ✅ |
| 29 | `shepards2024` | Shepard's Citation Service (LexisNexis, 2024) | lexisnexis.com 제품 페이지 HTTP 200("Shepard's Citations Service") | ✅ |
| 30 | `keycite2024` | KeyCite (Thomson Reuters, 2024) | legal.thomsonreuters.com 페이지 HTTP 200("KeyCite - Westlaw") | ✅ |
| 31 | `chalkidis2019neural` | Neural Legal Judgment Prediction (ACL 2019, 4317–4323) | ACL `P19-1424` + DOI 10.18653/v1/P19-1424 | ✅ (DOI 추가) |
| 32 | `chalkidis2022lexglue` | LexGLUE (ACL 2022, 4310–4330) | ACL `2022.acl-long.297` + DOI 10.18653/v1/2022.acl-long.297 | ✅ (DOI 추가) |
| 33 | `rabelo2022coliee` | COLIEE 2021 Overview (Rev. Socionetwork Strategies 16(1):111–133, 2022) | Crossref DOI 10.1007/s12626-022-00105-z | ✅ |
| 34 | `dhingra2022timeaware` | Time-Aware Language Models (TACL 10:257–273, 2022) | ACL `2022.tacl-1.15` + DOI 10.1162/tacl_a_00459 | ✅ (DOI 추가) |
| 35 | `zhang2021situatedqa` | SituatedQA (EMNLP 2021, 7371–7387) | ACL `2021.emnlp-main.586` + DOI 10.18653/v1/2021.emnlp-main.586 | ✅ (DOI 추가) |
| 36 | `chen2021timeqa` | A Dataset for Answering Time-Sensitive Questions (NeurIPS D&B 2021) | NeurIPS D&B 2021 공식 페이지(1f0e…-Abstract-round2.html) | ✅ (URL 추가) |
| 37 | `liska2022streamingqa` | StreamingQA (ICML 2022, PMLR 162:13604–13622) | PMLR `v162/liska22a` ("PMLR 162:13604-13622, 2022") | ✅ (URL 추가) |
| 38 | `kasai2023realtimeqa` | RealTime QA (NeurIPS 36 D&B, 49025–49043, 2023) | NeurIPS 2023 D&B 페이지(9941624…); OpenAlex 36:49025–49043 | ✅ (DOI 추가) |
| 39 | `campos2014temporal` | Survey of Temporal IR (ACM CSUR 47(2):15:1–15:41, 2014) | Crossref DOI 10.1145/2619088 | ✅ |
| 40 | `fowler2007network` | Network Analysis and the Law (Political Analysis 15(3):324–346, 2007) | Crossref DOI 10.1093/pan/mpm011 | ✅ |
| 41 | `sadeghian2018semantic` | Semantic Edge Labeling over Legal Citation Graphs (AI & Law 26(2):127–144, 2018) | Crossref DOI 10.1007/s10506-018-9217-1 | ✅ |
| 42 | `guha2023legalbench` | LegalBench (NeurIPS 36 D&B, 44123–44279, 2023) | NeurIPS 2023 D&B 페이지(89e445…); OpenAlex 36:44123–44279 | ✅ (DOI 추가) |
| 43 | `magesh2024hallucination` | Hallucination-Free? (J. Empirical Legal Studies 22(2):216–242, 2025) | Crossref DOI 10.1111/jels.12413 | ✅ |
| 44 | `robertson2009bm25` | The Probabilistic Relevance Framework: BM25 and Beyond (FnT IR 3(4):333–389, 2009) | DOI 10.1561/1500000019; 논문 PDF 헤더·저자 출판목록·Gauis 레코드 | ⚠️ 유지 (Crossref/OpenAlex 충돌, §4-1) |
| 45 | `xiao2024cpack` | C-Pack (SIGIR 2024, 641–649) | Crossref DOI 10.1145/3626772.3657878 | ✅ |
| 46 | `cap2024` | Caselaw Access Project (Harvard Law School Library, 2024) | case.law; Harvard LIL / Georgetown 가이드(v.1–v.572, CC0) | ✅ |
| 47 | `conan2022` | Constitution Annotated 2022 Edition (CRS/GPO, 2022) | GovInfo GPO-CONAN-2022; Senate Doc 117-12(Table of Supreme Court Decisions Overruled by Subsequent Decisions 수록 확인) | ✅ |
| 48 | `gade2025tempralm` | It's About Time (IEEE CAI 2025, 75–82) | Crossref DOI 10.1109/CAI64502.2025.00019 | ✅ |
| 49 | `qian2024timer4` | TimeR⁴ (EMNLP 2024, 6942–6952) | ACL `2024.emnlp-main.394` + DOI 10.18653/v1/2024.emnlp-main.394 | ✅ |
| 50 | `longpre2021entity` | Entity-Based Knowledge Conflicts (EMNLP 2021, 7052–7063) | Crossref DOI 10.18653/v1/2021.emnlp-main.565 | ✅ |
| 51 | `chen2022rich` | Rich Knowledge Sources Bring Complex Knowledge Conflicts (EMNLP 2022, 2292–2307) | ACL `2022.emnlp-main.146` + DOI 10.18653/v1/2022.emnlp-main.146 | ✅ (DOI 추가) |
| 52 | `xie2024adaptive` | Adaptive Chameleon or Stubborn Sloth (ICLR 2024) | OpenReview `auKAUJZMO6` HTTP 200; OpenAlex ICLR 2024 | ✅ |
| 53 | `zhang2025mrag` | MRAG (Findings EMNLP 2025, 3080–3118) | ACL `2025.findings-emnlp.167` + DOI 10.18653/v1/2025.findings-emnlp.167 | ✅ |
| 54 | `ouyang2025hoh` | HoH (ACL 2025, 6036–6063) | ACL `2025.acl-long.301` + DOI 10.18653/v1/2025.acl-long.301 | ✅ |
| 55 | `li2025tgrag` | T-GRAG (ACM MM '25, 11880–11889) | Crossref DOI 10.1145/3746027.3755628 | ✏️ 게재판 전환 |
| 56 | `nam2026timelyrag` | TimelyRAG (Findings EMNLP 2026, 8414–8430) | ACL `2026.findings-emnlp.398` + DOI 10.18653/2026.findings-emnlp.398 | ✅ |
| 57 | `stuhlmann2026versionrag` | VersionRAG (arXiv:2510.08109) | arXiv v1 2025-10-09 / v2 2026-11-27; comment "Findings of EACL 2027" | ⚠️ 유지 (§4-2) |
| 58 | `deMartim2025satgraph` | Ontology-Driven Graph RAG for Legal Norms (JURIX 2025, FAIA 416:282–287) | Crossref DOI 10.3233/faia251598; IOS Press Ebooks("Pages 282-287, Volume 416") | ✅ |
| 59 | `yao2026lawinforce` | When the Correct Law Still Fails (IJCNLP-AACL 2026, 879–893) | ACL `2026.aacl-long.42` + DOI 10.18653/2026.aacl-long.42 | ✅ |
| 60 | `cymbler2026fiscalqa` | Temporal Misgrounding in Legal RAG (AI for Law @ ICML 2026, PMLR 356:137–149) | PMLR `v356/cymbler26a` ("PMLR 356:137-149, 2026") | ✅ |
| 61 | `yang2026lifecycle` | Lifecycle Faithfulness … Vera-Life (GroundLM 2026, 211–240) | ACL `2026.groundlm-1.18` + DOI 10.18653/2026.groundlm-1.18 | ✅ |
| 62 | `bacellar2026car` | Controlling Authority Retrieval (arXiv:2604.14488, 2026) | arXiv:2604.14488 (pub 2026-04-15) | ✅ |
| 63 | `demir2025validate` | Validate Your Authority (NLLP 2025, 172–183) | ACL `2025.nllp-1.13` + DOI 10.18653/v1/2025.nllp-1.13 | ✅ |
| 64 | `zhang2025overruled` | Do LLMs Truly "Understand" When a Precedent Is Overruled? (JURIX 2025, FAIA 416:239–250) | Crossref DOI 10.3233/FAIA251592; IOS Press Ebooks("Pages 239-250, Volume 416"); arXiv:2510.20941 | ✏️ 게재판 전환 |
| 65 | `fan2026legalsearchr1` | Can LLMs Time Travel? (NLLP 2026, 12–12) | ACL `2026.nllp-1.2` + DOI 10.18653/2026.nllp-1.2 (ACL 표기 pp.12–12 그대로) | ✅ |
| 66 | `barale2025lextime` | LexTime (Findings EMNLP 2025, 5220–5236) | ACL `2025.findings-emnlp.280` + DOI 10.18653/v1/2025.findings-emnlp.280 | ✅ |
| 67 | `molfetta2026sycophants` | Sycophants in the Courtroom (ACL 2026, 10865–10886) | ACL `2026.acl-long.497` + DOI 10.18653/v1/2026.acl-long.497 | ✅ |
| 68 | `zhou2026lexagenthallu` | LexAgentHallu (EMNLP 2026, 48241–48269) | ACL `2026.emnlp-main.2121` + DOI 10.18653/2026.emnlp-main.2121 | ✅ |
| 69 | `zhao2026canlegal` | CANLEGALRAGBENCH (NLLP 2026, 322–322) | ACL `2026.nllp-1.28` + DOI 10.18653/2026.nllp-1.28 (ACL 표기 pp.322–322 그대로) | ✅ |
| 70 | `hou2025clerc` | CLERC (Findings NAACL 2025, 7913–7928) | ACL `2025.findings-naacl.441` + DOI 10.18653/v1/2025.findings-naacl.441 (ACL 공식 .bib pp.7913--7928) | ⚠️ 유지 (§4-3) |
| 71 | `putta2026casefacts` | CaseFacts (ACL 2026, 17246–17265) | ACL `2026.acl-long.785` + DOI 10.18653/v1/2026.acl-long.785 | ✅ |

</details>

### \cite ↔ \bibitem ↔ .bib 동기화

- 9쪽 제출 PDF(`ijcai_main.tex`): `\cite` 키 **26개** = 재빌드된 `ijcai_main.bbl` \bibitem **26개** = 정확히 일치. 미정의 인용 0, 정의되었으나 미인용 0.
- 보충 슬림 부록(`110-appendix-slim.tex`, 컴패니언 `main.tex`에 포함): 인용 15개 중 14개가 메인과 별개(합집합 40개), 모두 `references.bib`에 존재.
- `references.bib` 71개 중 현재 소스 어디에서도 인용되지 않는 항목 **31개** (삭제하지 않고 전수 검증 후 유지):
  `getty_stability_2023`, `kadrey_meta_2023`, `zheng2021legalbert`, `xiao2021lawformer`, `holzenberger2020sara`, `karpukhin2020dense`, `henderson2023foundation`, `levendowski2018copyright`, `bommasani2021opportunities`, `huang2021efficient`, `manor2019plain`, `gao2023retrieval`, `chalkidis2019neural`, `chalkidis2022lexglue`, `zhang2021situatedqa`, `liska2022streamingqa`, `kasai2023realtimeqa`, `campos2014temporal`, `guha2023legalbench`, `magesh2024hallucination`, `gade2025tempralm`, `qian2024timer4`, `longpre2021entity`, `chen2022rich`, `li2025tgrag`, `nam2026timelyrag`, `yang2026lifecycle`, `barale2025lextime`, `molfetta2026sycophants`, `zhao2026canlegal`, `hou2025clerc`.
- 중복 키 0, 중복 항목 0.

## 4. 소스 간 충돌 및 저자 결정 사항

1. **`robertson2009bm25` (⚠️ 원고 유지)** — Crossref/OpenAlex 레코드(DOI 10.1561/1500000019)는 Emerald가 2026-04-29 재예탁한 메타데이터로 **Vol. 4, No. 1–2, pp. 1–174**를 반환합니다. 그러나 논문 PDF 자체의 헤더("Foundations and Trends® in Information Retrieval **Vol. 3, No. 4 (2009) 333–389**"), 저자 출판목록(Stephen Robertson 출판목록 54번, "3 no. 4, 333-389 (2009)"), Gauis 레코드, 다수 대학 미러 PDF가 모두 **3(4):333–389**를 확인해 주며 원고 기재가 정확합니다. 원고 수치는 유지하고 사유를 기록합니다. (Emerald 측 Crossref 재예탁 메타데이터 오류로 판단)
2. **`stuhlmann2026versionrag` (⚠️ 원고 유지)** — arXiv:2510.08109은 **v1 2025-10-09, v2 2026-11-27**(현재 버전)이며 v2 comment에 "Findings of EACL 2027"이 표기됩니다(2026-12-31 현재 ACL Anthology에 EACL 2027 게재판은 아직 없음). 원고의 `year=2026`은 인용 중인 v2(2026)와 맞으므로 유지했으나, OpenAlex는 최초 제출연도 **2025**로 색인합니다. 만약 저자가 "arXiv 최초 제출연도" 관례를 선호하면 `year`를 2025로 바꾸는 것을 선택할 수 있습니다(DOI 10.48550/arXiv.2510.08109, eprint 2510.08109는 동일).
3. **`hou2025clerc` (⚠️ 원고 유지)** — ACL Anthology 논문 페이지·공식 `.bib`은 **pp. 7913–7928**을 주지만, Crossref/OpenAlex는 **7898–7913**을 반환합니다. ACL 공식 `.bib`을 우선해 원고 기재(7913–7928)를 유지했습니다.
4. **참고(수정 완료 사항 중 주의했던 것)** — Lawformer의 DOI를 초기 후보 `10.1016/j.aiopen.2021.06.001`로 조회하면 전혀 다른 논문(*WuDaoCorpora*)이 나오므로, 제목 검색으로 정확한 DOI `10.1016/j.aiopen.2021.06.003`을 확인해 추가했습니다. `zhang2025overruled`·`li2025tgrag`는 arXiv 프리프린트로 기재되어 있었으나 Crossref/IOS Press/ACM DL에서 게재판이 확인되어 게재판으로 전환했습니다(원한다면 프리프린트 표기 유지도 가능하나, 최신 게재 상태 반영이 더 정확).
5. **저자 표기 미세 차이(수정 안 함)** — ACL 메타데이터와 원고의 middle initial 차이(예: `dhingra2022timeaware` "Dan Gillick"/"William Cohen" vs 원고 "Daniel Gillick"/"William W. Cohen"; `chen2022rich` "Michael Zhang" vs "Michael J.Q. Zhang"; `demir2025validate` "M. Abdullah" vs "Muhammed Abdullah")는 실제 논문 byline과 일치하는 원고 표기를 유지했습니다. `karpukhin2020dense`의 `O{\u{g}}uz`(Oğuz)는 논문 표기(Oğuz)와 일치.

## 5. 빌드·PDF 검증

- 빌드 명령: `paper/run.sh` (내부적으로 `/workspace/.tools/tectonic -X compile ijcai_main.tex`, `SOURCE_DATE_EPOCH=1798588800`)
- 결과물: `paper/main.pdf` — **9쪽**, 172,403 bytes, SHA-256 `5d8a1f18adaabcc36b10a0ef43db1ca1041ae8b0ede47a0d23fd0c9a32a064f9`
  - 감사 전: 9쪽, 172,191 bytes, SHA-256 `f415c14d2ab90fc7a7a69cbf42cda019aeb7ab665beb116507afaf809ad4faeb`
  - 쪽 구성: 본문(Conclusion 포함) p.7 종료 → Limitations/Ethical Considerations/Use of AI/References가 p.8–9 (감사 전과 동일한 7+2 구조)
  - LaTeX 오류 0, Overfull hbox 0, 미정의 인용/참조 0, PDF 텍스트 내 `??` 0, BibTeX 경고 0
  - PDF 메타데이터: title/author/subject 비어 있음(익명), creationDate `D:20261230000000-00'00'` (타임존 없음), creator "LaTeX with hyperref", producer "xdvipdfmx (0.1)" — 감사 전과 동일. 본문·메타데이터에 저자명/핸들/이메일/로컬 경로 없음.
- `paper/appendix_moved/appendix_moved.pdf` — **36쪽**, 400,708 bytes, SHA-256 `1462149a8267ba8f097fb4757e7ad69ccf11b4a293d9562d8e026d39945f4f3d` (변경 없음). `appendix_moved/*.tex`에 `\cite` 0개, 참고문헌 섹션 없음 → 서지 변경의 영향 없음. `appendix_moved/references.bib`는 `paper/references.bib`와 바이트 동일하게 동기화(감사 후 MD5 `bc142d65a1aec376f97c0b990e1d016a`).

## 6. 변경 파일 목록 (커밋 대상)

- `paper/references.bib` — 수정 3건 + DOI 16건 + URL 3건
- `paper/appendix_moved/references.bib` — `paper/references.bib`와 동일 사본
- `paper/main.bbl` — 레거시 \bibitem 3건 동기화
- `paper/main.pdf` — 재빌드 (9쪽)
- `docs/reference_audit_2026-12-31.md` — 본 문서 (신규)

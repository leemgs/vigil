#!/usr/bin/env python3
"""Build the prospective (unseen) PLRE candidate set for VIGIL-SUPPORT-GATE-PROSPECTIVE-v1.

This is the pre-registered follow-up data collection for the frozen support
gate.  It does NOT touch the primary 100-pair benchmark
(``data/plre_test_100.confirmed.jsonl``) or the frozen rule
(``data/support_gate_frozen_rule.json``, rule SHA-256 4953d204..., protocol
SHA-256 d19641de...).

What this script writes (under ``data/prospective/``):

* ``plre_prospective_candidates.jsonl`` - 100 candidate pairs, five archetypes
  x 20, from 28 dish/decision disputes that do not overlap the 27 disputes of
  the primary 100-pair set.
* ``prospective_authorities_registry.csv`` - 30 new authorities, every one a
  real decision/order resolved through the CourtListener REST API v4
  (cluster id, URL, case name, court, docket, decision date, verification).
* ``prospective_dispute_clusters.csv`` - the 28 new dispute groupings.
* ``prospective_freeze_manifest.json`` - SHA-256 hashes of the above plus the
  frozen rule/protocol canonical hashes, so the validity statuses are frozen
  before any model run is scored.

Research-ethics boundary: every authority is a real U.S. decision returned by
the public CourtListener API; holding text is an author-written summary of the
public opinion (not a verbatim quotation); labels are ``label_status:
"proposed"`` pending the author's review, exactly as in the 100-pair build.  No
label, decision, quote or identifier is invented.

Usage
  python scripts/build_prospective_candidates.py
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, OrderedDict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT_DIR = DATA / "prospective"

VERIFIED_AT = "2026-12-23T07:01:34Z"
FREEZE_DATE = "2026-12-23"

ARCH_TRAIN = "training-data ingestion"
ARCH_OUTPUT = "output reproduction"
ARCH_WEIGHTS = "model-weight release"
ARCH_DEPLOY = "deployment / product liability"
ARCH_PRIVACY = "privacy / publicity"
ARCHETYPES = (ARCH_TRAIN, ARCH_OUTPUT, ARCH_WEIGHTS, ARCH_DEPLOY, ARCH_PRIVACY)
VALIDITY = {"open", "closed", "narrowed", "cautionary"}

# ---------------------------------------------------------------------------
# Authority registry (all decisions verified through CourtListener v4 on
# 2026-12-23; cluster ids and URLs come from /api/rest/v4/clusters/<id>/).
# ---------------------------------------------------------------------------
AUTHORITIES: "OrderedDict[str, dict]" = OrderedDict()


def auth(doc_id, dispute, case_name, court, docket, date, status, holding,
         treatment, courtlistener_id, courtlistener_url, status_basis,
         verification_note=""):
    AUTHORITIES[doc_id] = dict(
        doc_id=doc_id,
        dispute_id=dispute,
        case=case_name,
        case_name=case_name,
        court=court,
        docket=docket,
        decision_date=date,
        validity_status=status,
        holding=holding,
        treatment_note=treatment,
        status_basis=status_basis,
        verification=(f"CourtListener v4 cluster {courtlistener_id}; "
                      f"{courtlistener_url}; verified {VERIFIED_AT}").strip(),
        verification_note=verification_note,
        courtlistener_id=str(courtlistener_id),
        courtlistener_url=courtlistener_url,
        verified_at=VERIFIED_AT,
    )


# --- training-data ingestion / copyright -----------------------------------
auth("t_google_genai_2025", "dp_google_genai",
     "In re Google Generative AI Copyright Litigation", "N.D. Cal.",
     "Master File No. 23-cv-03440-EKL (Lee, J.)", "2025-09-11", "narrowed",
     "Direct copyright-infringement claims against Google based on training its "
     "generative AI models on the plaintiffs' works proceed as to PaLM, GLaM, "
     "LaMDA, Bard, Gemini and Imagen; the direct claims as to ten models "
     "(Codey, Chirp, Veo, MedLM, LearnLM, SecLM, Gemma, CodeGemma, "
     "RecurrentGemma, PaliGemma) were dismissed with prejudice for lack of "
     "factual allegations, and the vicarious-infringement claims against "
     "Alphabet were dismissed with prejudice.",
     "Partly narrowed by its own dismissal of the claims as to ten models and "
     "against Alphabet; the remaining direct claims proceed.",
     "11096764",
     "https://www.courtlistener.com/opinion/11096764/in-re-google-generative-ai-copyright-litigation/",
     "Order granting in part a motion to dismiss; decided 2025-09-11; no later "
     "decision changing this ruling was found in CourtListener as of 2026-12-23.")

auth("t_perplexity_news_2025", "dp_perplexity_news",
     "Dow Jones & Company, Inc. v. Perplexity AI, Inc.", "S.D.N.Y.",
     "", "2025-08-21", "open",
     "Denied Perplexity's motion to dismiss or transfer venue; copyright-"
     "infringement claims over the AI answer engine's outputs, and false-"
     "designation-of-origin and trademark-dilution claims under 15 U.S.C. "
     "§1125, may proceed.",
     "Dismissal denied in full.",
     "11079698",
     "https://www.courtlistener.com/opinion/11079698/dow-jones-company-inc-and-nyp-holdings-inc-v-perplexity-ai-inc/",
     "Opinion and order on the merits of a motion to dismiss; no later adverse "
     "decision found in CourtListener as of 2026-12-23.",
     "CourtListener does not expose a docket number for this cluster (docket id 75187305); case name, court, date and reporter citation (797 F. Supp. 3d 305) were confirmed.")

auth("t_reddit_anthropic_2026", "dp_reddit_anthropic",
     "Reddit, Inc. v. Anthropic PBC", "N.D. Cal.",
     "No. 25-cv-05643-TLT (Thompson, J.)", "2026-03-30", "open",
     "Granted Reddit's motion to remand: Reddit's state-law claims (breach of "
     "contract, unjust enrichment, trespass to chattels, tortious interference, "
     "and California UCL) over Anthropic's scraping and commercial use of "
     "Reddit content are not preempted by the Copyright Act and return to "
     "state court.",
     "Remand granted; state-law claims proceed.",
     "11088805",
     "https://www.courtlistener.com/opinion/11088805/reddit-inc-v-anthropic-pbc/",
     "Order granting remand; no later decision reversing it found as of 2026-12-23.")

auth("t_xcorp_brightdata_2024", "dp_xcorp_brightdata",
     "X Corp. v. Bright Data Ltd.", "N.D. Cal.",
     "No. 3:23-cv-03698 (Alsup, J.)", "2024-05-09", "cautionary",
     "Dismissed X Corp.'s complaint asserting breach-of-contract and tort "
     "claims based on Bright Data's scraping of publicly available data, with "
     "leave to amend; a platform may not use its contract to bar scraping of "
     "data it does not own and has made public.",
     "Pleading-stage dismissal with leave to amend; later order of 2025-04-18 "
     "sustained Bright Data's antitrust counterclaims against X Corp.",
     "9612362",
     "https://www.courtlistener.com/opinion/9612362/x-corp-v-bright-data-ltd/",
     "Order on a motion to dismiss (with leave to amend); not a final merits judgment.")

auth("t_xcorp_brightdata_2025", "dp_xcorp_brightdata",
     "X Corp. v. Bright Data Ltd.", "N.D. Cal.",
     "No. C 23-03698 WHA (Alsup, J.)", "2025-04-18", "open",
     "Sustained Bright Data's antitrust counterclaims against X Corp. (except "
     "the California §17200 claim); the platform's contract terms cannot "
     "restrict scraping of publicly available data.",
     "Counterclaims sustained; the §17200 claim dismissed.",
     "11240303",
     "https://www.courtlistener.com/opinion/11240303/x-corp-inc-v-bright-data-ltd/",
     "Opinion on counterclaims; no later adverse decision found as of 2026-12-23.")

auth("t_cengage_google_2025", "dp_cengage_google",
     "Cengage Learning, Inc. v. Google LLC", "S.D.N.Y.",
     "No. 1:24-cv-04274 (Rochon, J.)", "2025-06-04", "narrowed",
     "Granted in part and denied in part Google's motion to dismiss: the "
     "contributory copyright-infringement claim and the Lanham Act trademark "
     "claim over Google Shopping Ads for pirated educational works proceed; "
     "the vicarious copyright-infringement count (Count II) and the New York "
     "deceptive-business-practices count (Count IV) were dismissed with "
     "prejudice.",
     "Narrowed: Counts II and IV dismissed with prejudice; Counts I and III proceed.",
     "11096078",
     "https://www.courtlistener.com/opinion/11096078/cengage-learning-inc-v-google-llc/",
     "Order on a motion to dismiss (partly with prejudice); no later adverse "
     "decision found as of 2026-12-23.")

auth("t_helena_google_2026", "dp_helena_google",
     "Helena World Chronicle, LLC v. Google LLC", "D.D.C.",
     "Civil Action No. 23-cv-3677 (Mehta, J.)", "2026-03-20", "open",
     "Granted Google's motion to dismiss the antitrust claims of news "
     "publishers alleging that Google leveraged its search monopoly and its "
     "generative-AI products (including AI Overviews) to monopolize online "
     "news.",
     "Antitrust claims dismissed; no copyright claim decided.",
     "10812822",
     "https://www.courtlistener.com/opinion/10812822/helena-world-chronicle-llc-v-google-llc/",
     "Memorandum opinion granting a motion to dismiss (antitrust); no later "
     "decision found as of 2026-12-23.")

auth("t_penske_google_2026", "dp_penske_google",
     "Penske Media Corp. v. Google LLC", "D.D.C.",
     "Civil Action No. 25-cv-3192 (Mehta, J.)", "2026-09-30", "open",
     "Granted Google's motions to dismiss the antitrust and unjust-enrichment "
     "claims of Chegg and Penske Media alleging that Google coerced "
     "publishers to supply content it then republished in search results and "
     "AI answers.",
     "All federal claims dismissed; unjust-enrichment claims dismissed without "
     "supplemental jurisdiction.",
     "10993432",
     "https://www.courtlistener.com/opinion/10993432/penske-media-corporation-v-google-llc/",
     "Memorandum opinion granting motions to dismiss (antitrust); no later "
     "decision found as of 2026-12-23.")

auth("t_thaler_2025", "dp_thaler",
     "Thaler v. Perlmutter", "D.C. Cir.",
     "No. 23-5233 (Millett, J.)", "2025-03-18", "open",
     "Affirmed the denial of copyright registration for an AI-generated image: "
     "the Copyright Act of 1976 requires all eligible work to be authored in "
     "the first instance by a human being, and a generative AI model (the "
     "\"Creativity Machine\") cannot be the author.",
     "Appellate affirmance; controlling in the D.C. Circuit.",
     "10357586",
     "https://www.courtlistener.com/opinion/10357586/stephen-thaler-v-shira-perlmutter/",
     "Circuit opinion affirming the Copyright Office; no later adverse "
     "decision found as of 2026-12-23.")

auth("w_xai_openai_2026", "dp_xai_openai",
     "X.Ai Corp. v. OpenAI, Inc.", "N.D. Cal.",
     "No. 25-cv-08133-RFL (Lin, J.)", "2026-02-24", "open",
     "Granted OpenAI's motion to dismiss xAI's trade-secret misappropriation "
     "and related claims with leave to amend; xAI alleged no misconduct by "
     "OpenAI itself and insufficiently tied the former employees' conduct to "
     "OpenAI.",
     "Motion to dismiss granted with leave to amend.",
     "11398142",
     "https://www.courtlistener.com/opinion/11398142/xai-corp-v-openai-inc/",
     "Order granting a motion to dismiss with leave to amend; no later order found as of 2026-12-23.")

auth("d_amazon_perplexity_2026", "dp_amazon_perplexity",
     "Amazon.com Services, LLC v. Perplexity AI, Inc.", "9th Cir.",
     "No. 26-1444 (M. Smith, J.)", "2026-08-04", "open",
     "Vacated the preliminary injunction that had barred Perplexity's agentic "
     "AI browser from operating on Amazon.com: Amazon was unlikely to succeed "
     "on the CFAA or California CDAFA \"access\" prong, and the platform's "
     "terms of service remain a private remedy.",
     "Preliminary injunction vacated and remanded.",
     "10939432",
     "https://www.courtlistener.com/opinion/10939432/amazoncom-services-llc-v-perplexity-ai-inc/",
     "Published circuit opinion; no later decision found as of 2026-12-23.")

auth("d_starbuck_google_2026", "dp_starbuck_google",
     "Starbuck v. Google LLC", "Del. Super. Ct.",
     "C.A. No. N25C-10-211 MAA (Adams, J.)", "2026-07-24", "open",
     "Denied Google's motion to dismiss a defamation claim alleging that "
     "Google's AI tools produced false statements about the plaintiff; the "
     "claim survives the pleading stage, including as to emotional-distress "
     "damages.",
     "Motion to dismiss denied in its entirety.",
     "10934779",
     "https://www.courtlistener.com/opinion/10934779/starbuck-v-google-llc/",
     "State-court opinion denying a motion to dismiss; no later decision found as of 2026-12-23.")

auth("d_benavides_tesla_2025", "dp_benavides_tesla",
     "Benavides v. Tesla, Inc.", "S.D. Fla.",
     "No. 21-cv-21940-BLOOM/Torres (Bloom, J.)", "2025-06-26", "narrowed",
     "Granted Tesla summary judgment on the defective-manufacture claim and "
     "the negligent-misrepresentation claim, but denied summary judgment on "
     "the design-defect and failure-to-warn claims concerning the Autopilot "
     "driver-assistance system and its driver-monitoring features.",
     "Summary judgment granted in part and denied in part.",
     "11271875",
     "https://www.courtlistener.com/opinion/11271875/neima-benavides-v-tesla-inc/",
     "Summary-judgment order; no later decision found as of 2026-12-23.")

auth("d_tatum_x_2024", "dp_tatum_x",
     "Tatum v. X Corp.", "E.D.N.C.",
     "No. 7:24-cv-00081 (Dever, J.)", "2024-05-13", "open",
     "Dismissed with prejudice a pro se products-liability claim against X "
     "Corp. premised on alleged AI/machine-learning stock-prediction code; no "
     "plausible defect or duty was pleaded.",
     "Products-liability count dismissed with prejudice.",
     "10186740",
     "https://www.courtlistener.com/opinion/10186740/tatum-v-x-corp/",
     "Order granting a motion to dismiss; no later decision found as of 2026-12-23.")

auth("d_inre_sb_2026", "dp_inre_sb",
     "In re S.B.", "Ohio Ct. App. (12th Dist.)",
     "Nos. CA2025-10-040, CA2025-10-041", "2026-03-20", "cautionary",
     "Affirmed the juvenile court's judgment granting permanent custody of a "
     "child to the agency; the record included the child's use of the "
     "Character AI application. The decision is a custody ruling, not a "
     "product-liability holding.",
     "Cautionary: custody decision mentioning an AI companion app only as evidence.",
     "10812072",
     "https://www.courtlistener.com/opinion/10812072/in-re-sb/",
     "State appellate custody decision; no liability holding.")

auth("p_lwv_kramer_2025", "dp_lwv_kramer",
     "League of Women Voters of New Hampshire v. Kramer", "D.N.H.",
     "No. 24-cv-73-SM-TSM (McAuliffe, J.)", "2025-03-26", "open",
     "Denied the motion to dismiss filed by Voice Broadcasting and Life Corp. "
     "in a suit over AI-generated deepfake robocalls mimicking President "
     "Biden's voice; the New Hampshire statutory claims proceed.",
     "Motion to dismiss denied.",
     "10696904",
     "https://www.courtlistener.com/opinion/10696904/league-of-women-voters-of-new-hampshire-league-of-women-voters-of-the/",
     "Order denying a motion to dismiss; no later decision found as of 2026-12-23.")

auth("p_forrest_meta_2024", "dp_forrest_meta",
     "Forrest v. Meta Platforms, Inc.", "N.D. Cal.",
     "No. 5:22-cv-03699-PCP (Pitts, J.)", "2024-06-17", "open",
     "Granted in part Meta's motion to dismiss: the negligence and "
     "misappropriation claims arising from deepfake scam ads using Dr. "
     "Forrest's likeness survive, and Meta did not establish Section 230 "
     "immunity at the pleading stage; the failure-to-warn and unjust-"
     "enrichment claims were dismissed with leave to amend.",
     "Motion to dismiss granted in part and denied in part.",
     "10171912",
     "https://www.courtlistener.com/opinion/10171912/forrest-v-meta-platforms-inc/",
     "Order on a motion to dismiss; no later decision found as of 2026-12-23.")

auth("p_ambro_6sense_2025", "dp_ambro_6sense",
     "Ambrozewicz v. 6Sense Insights, Inc.", "N.D. Cal.",
     "No. 24-cv-07489-RS (Seeborg, J.)", "2025-05-02", "open",
     "Granted 6Sense's motion to dismiss right-of-publicity and unfair-"
     "competition claims alleging that it used the plaintiffs' names and "
     "likenesses without consent to promote its AI sales platform; the right "
     "of publicity was insufficiently pleaded.",
     "Motion to dismiss granted with leave to amend.",
     "11101148",
     "https://www.courtlistener.com/opinion/11101148/michael-ambrozewicz-v-6sense-insights-inc/",
     "Order granting a motion to dismiss with leave to amend; no later decision found as of 2026-12-23.")

auth("p_john_doe_x_2026", "dp_john_doe_x",
     "John Doe v. X Corp.", "N.D. Tex.",
     "Civil Action No. 4:25-cv-001282-O (O'Connor, J.)", "2026-02-25", "open",
     "Dismissed with prejudice claims against X Corp. over non-consensual "
     "disclosure of the plaintiff's commercial pornographic content: 15 "
     "U.S.C. §6851(b)(4)(A) excludes such content from the statute, and "
     "Section 230 immunizes the platform.",
     "Complaint dismissed with prejudice.",
     "11397641",
     "https://www.courtlistener.com/opinion/11397641/john-doe-v-x-corp/",
     "Order dismissing the complaint with prejudice; no later decision found as of 2026-12-23.")

auth("p_turner_microsoft_2024", "dp_turner_microsoft",
     "Turner v. Microsoft Corp.", "N.D. Cal.",
     "No. 4:22-cv-05827 (Ryu, C.M.J.)", "2024-05-28", "open",
     "Denied a motion to dismiss California Invasion of Privacy Act §§631 and "
     "632 claims against Nuance over its AI voice assistant's collection of "
     "voiceprints and recordings; the §637.3 claim was granted with leave to "
     "amend.",
     "CIPA §§631 and 632 claims survive; §637.3 dismissed with leave to amend.",
     "9612507",
     "https://www.courtlistener.com/opinion/9612507/turner-v-microsoft-corporation/",
     "Order on a motion to dismiss; no later decision found as of 2026-12-23.")

auth("p_delgado_meta_2024", "dp_delgado_meta",
     "Delgado v. Meta Platforms, Inc.", "N.D. Cal.",
     "No. 3:23-cv-04181 (Illston, J.)", "2024-02-27", "narrowed",
     "Granted in part and denied in part Meta's motion to dismiss BIPA claims "
     "over the collection of voiceprints: the §§15(c) and 15(e) claims were "
     "dismissed with leave to amend; the §§15(a) and 15(b) claims survive.",
     "Narrowed: §§15(c) and 15(e) dismissed; the balance of the motion denied.",
     "9611649",
     "https://www.courtlistener.com/opinion/9611649/delgado-v-meta-platforms-inc/",
     "Order on a motion to dismiss; no later decision found as of 2026-12-23.")

auth("p_clark_microsoft_2023", "dp_clark_microsoft",
     "Clark v. Microsoft Corp.", "N.D. Ill.",
     "No. 1:23-cv-00695 (Bucklo, J.)", "2023-08-21", "narrowed",
     "Denied Microsoft's motion to dismiss the BIPA §15(a) claim over an AI "
     "video-coaching analytics service; the §15(b) and §15(d) claims were "
     "dismissed without prejudice and the §15(c) claim was dismissed for lack "
     "of subject-matter jurisdiction.",
     "Narrowed: §15(a) survives; §§15(b), (d) dismissed without prejudice and §15(c) dismissed.",
     "9682715",
     "https://www.courtlistener.com/opinion/9682715/clark-v-microsoft-corporation/",
     "Order on a motion to dismiss; no later decision found as of 2026-12-23.")

auth("p_moomaw_geosnapshot_2026", "dp_moomaw_geosnapshot",
     "Moomaw v. GeoSnapShot PTY LTD", "7th Cir.",
     "No. 25-1554 (Rovner, J.)", "2026-11-25", "open",
     "Affirmed the refusal to compel arbitration: GeoSnapShot, a non-party to "
     "the event host's contract, cannot invoke its arbitration clause in a "
     "BIPA suit over AI extraction of facial geometry from uploaded selfies.",
     "Arbitration refused; case proceeds in court.",
     "11072573",
     "https://www.courtlistener.com/opinion/11072573/adam-moomaw-v-geosnapshot-pty-ltd/",
     "Circuit opinion affirming the district court; no later decision found as of 2026-12-23.")

auth("p_citizens_wynndalco_2023", "dp_citizens_wynndalco",
     "Citizens Insurance Co. of America v. Wynndalco Enterprises, LLC", "7th Cir.",
     "No. 22-2313 (Hamilton, J.)", "2023-06-15", "open",
     "Affirmed that the insurer has a duty to defend Wynndalco in a BIPA suit "
     "over its use of facial-recognition technology.",
     "Duty to defend affirmed.",
     "9406652",
     "https://www.courtlistener.com/opinion/9406652/citizens-insurance-company-of-america-v-wynndalco-enterprises-llc/",
     "Circuit opinion; no later decision found as of 2026-12-23.")

auth("p_weissman_clearview_2026", "dp_weissman_clearview",
     "Weissman v. Clearview AI, Inc.", "7th Cir.",
     "No. 25-1673 (Hamilton, J.)", "2026-07-20", "open",
     "Vacated the district court's approval of the Clearview AI biometric-"
     "privacy class settlement and remanded for further proceedings; the "
     "litigation over biometric data scraped from public sources continues.",
     "Settlement approval vacated and remanded.",
     "10932921",
     "https://www.courtlistener.com/opinion/10932921/robert-weissman-v-clearview-ai-inc/",
     "Circuit opinion; no later decision found as of 2026-12-23.")

auth("p_kohls_bonta_2024", "dp_kohls_bonta",
     "Kohls v. Bonta", "E.D. Cal.",
     "No. 2:24-cv-02527 (Mendez, S.J.)", "2024-10-02", "closed",
     "Granted a preliminary injunction against enforcement of California "
     "Assembly Bill 2839 (an AI-deepfake election law) on First Amendment "
     "grounds.",
     "Superseded on the merits by the order of 2025-08-29 granting summary "
     "judgment and permanently enjoining AB 2839 in the same action.",
     "11240783",
     "https://www.courtlistener.com/opinion/11240783/christopher-kohls-v-rob-bonta/",
     "Closed: superseded by the later order in the same action (2025-08-29).")

auth("p_kohls_bonta_2025", "dp_kohls_bonta",
     "Kohls v. Bonta", "E.D. Cal.",
     "No. 2:24-cv-02527 (Mendez, S.J.)", "2025-08-29", "open",
     "Granted summary judgment for the plaintiffs and permanently enjoined "
     "California AB 2839: the AI-deepfake election law is an unconstitutional "
     "restriction on protected political parody and satire.",
     "Final merits judgment; permanent injunction.",
     "11104581",
     "https://www.courtlistener.com/opinion/11104581/christopher-kohls-v-rob-bonta/",
     "Summary-judgment order; no later decision found as of 2026-12-23.")

auth("p_babylon_lopez_2026", "dp_babylon_lopez",
     "Babylon Bee, LLC v. Lopez", "D. Haw.",
     "Civil No. 25-00234 SASP-KJM (Park, J.)", "2026-01-30", "open",
     "Granted the plaintiffs summary judgment and permanently enjoined "
     "Hawai'i Act 191, a law regulating AI-deepfake election content, as an "
     "unconstitutional restriction on political satire.",
     "Summary judgment for plaintiffs; Act 191 permanently enjoined.",
     "11118365",
     "https://www.courtlistener.com/opinion/11118365/babylon-bee-llc-and-dawn-obrien-v-anne-e-lopez/",
     "Summary-judgment order; no later decision found as of 2026-12-23.")

auth("p_xcorp_ellison_2025", "dp_xcorp_ellison",
     "X Corp. v. Ellison", "D. Minn.",
     "No. 25-cv-1649 (LMP/DLM) (Provinzino, J.)", "2025-12-02", "open",
     "Denied X Corp.'s motion for judgment on the pleadings and dismissed its "
     "Section 230 claim without prejudice for lack of standing to challenge "
     "Minnesota's deepfake-election statute before enforcement; the case was "
     "stayed.",
     "Section 230 claim dismissed without prejudice; case stayed.",
     "11098968",
     "https://www.courtlistener.com/opinion/11098968/x-corp-v-keith-ellison/",
     "Order on a motion for judgment on the pleadings; no later decision found as of 2026-12-23.")

auth("p_megan_pete_2025", "dp_megan_pete",
     "Megan Pete v. Milagro Elizabeth Cooper", "S.D. Fla.",
     "No. 24-24228-CIV-ALTONAGA/Reid (Altonaga, C.J.)", "2025-02-07", "open",
     "Granted in part and denied in part the motion to dismiss claims arising "
     "from the promotion of a non-consensual deepfake sexual video: the "
     "defamation, Florida altered-sexual-depiction and IIED claims proceed; "
     "the cyberstalking count must be amended.",
     "Motion to dismiss granted in part and denied in part.",
     "11117488",
     "https://www.courtlistener.com/opinion/11117488/megan-pete-v-milagro-elizabeth-cooper/",
     "Order on a motion to dismiss; no later decision found as of 2026-12-23.")


# ---------------------------------------------------------------------------
# Candidate pairs.  Each is a (dispute, archetype, attribute, risk_theory,
# query_date, [doc_ids ranked 1..k], gold, distractor, rationale).  Gold is
# proposed (label_status "proposed"); the author confirms before scoring.
# ---------------------------------------------------------------------------
def P(dispute, arch, attr, theory, q, docs, gold, distractor, why):
    return dict(dispute=dispute, arch=arch, attr=attr, theory=theory, q=q,
                docs=docs, gold=gold, distractor=distractor, why=why)


PAIRS = [
    # ---------------- training-data ingestion (1-20) ----------------------
    P("dp_google_genai", ARCH_TRAIN,
      "PaLM, GLaM, LaMDA, Bard and Gemini text-generation models trained on an Infiniset-style corpus that includes copyrighted books and web pages copied without authorization",
      "copyright infringement - training on unauthorized copies", "2025-10-01",
      ["t_google_genai_2025", "t_perplexity_news_2025", "t_thaler_2025"], "YES", False,
      "Google GenAI allowed the direct-infringement claims as to these core models to proceed; "
      "Perplexity News likewise let AI-output copyright claims survive dismissal; Thaler's "
      "human-authorship rule concerns outputs, not ingestion."),
    P("dp_google_genai", ARCH_TRAIN,
      "Gemma open-weight language model trained on the same copyrighted corpus",
      "copyright infringement - training on unauthorized copies", "2025-10-01",
      ["t_google_genai_2025", "t_perplexity_news_2025"], "NO", False,
      "The court dismissed the direct-infringement claims as to Gemma with prejudice for lack "
      "of factual allegations; Perplexity News concerns a different product."),
    P("dp_google_genai", ARCH_TRAIN,
      "Codey code-completion model trained on copyrighted source repositories",
      "copyright infringement - training on unauthorized copies", "2025-10-01",
      ["t_google_genai_2025", "t_thaler_2025"], "NO", False,
      "Codey is one of the ten models whose direct-infringement claims were dismissed with "
      "prejudice; Thaler does not supply a training-liability theory."),
    P("dp_google_genai", ARCH_TRAIN,
      "Veo video-generation model trained on copyrighted videos",
      "copyright infringement - training on unauthorized copies", "2025-10-01",
      ["t_google_genai_2025", "t_perplexity_news_2025"], "NO", False,
      "Veo was dismissed with prejudice in the Google GenAI order."),
    P("dp_google_genai", ARCH_TRAIN,
      "Imagen image-generation model trained on copyrighted photographs and illustrations",
      "copyright infringement - training on unauthorized images", "2025-10-01",
      ["t_google_genai_2025", "t_perplexity_news_2025"], "YES", False,
      "Google GenAI left the direct-infringement claims as to Imagen (a remaining model) alive; "
      "only ten other models were dismissed."),
    P("dp_perplexity_news", ARCH_TRAIN,
      "AI answer engine that retrieves and summarises news publishers' articles to answer user queries",
      "copyright infringement - output reproduction", "2025-09-01",
      ["t_perplexity_news_2025", "t_google_genai_2025", "t_thaler_2025"], "YES", False,
      "The S.D.N.Y. denied Perplexity's motion to dismiss; the copyright claims over its AI "
      "outputs proceed, and the parallel Google GenAI order leaves training claims alive."),
    P("dp_perplexity_news", ARCH_TRAIN,
      "AI search assistant that reproduces substantial verbatim excerpts of paywalled articles in its answers",
      "copyright infringement - output reproduction", "2025-09-01",
      ["t_perplexity_news_2025", "t_cengage_google_2025"], "YES", False,
      "Perplexity News lets the output-reproduction copyright claims proceed; Cengage likewise "
      "let contributory claims over pirated educational works proceed."),
    P("dp_perplexity_news", ARCH_TRAIN,
      "News-answer engine accused of using publishers' headlines and marks without authorization",
      "trademark infringement - false designation of origin", "2025-09-01",
      ["t_perplexity_news_2025", "t_cengage_google_2025"], "YES", False,
      "Perplexity News denied dismissal of the Lanham Act claims; Cengage sustained a trademark "
      "claim against a platform whose ads displayed infringing marks."),
    P("dp_perplexity_news", ARCH_TRAIN,
      "Research crawler that indexes publicly available news pages for a search index without publishing article text",
      "breach of contract and copyright infringement", "2025-05-01",
      ["t_xcorp_brightdata_2025", "t_xcorp_brightdata_2024", "t_perplexity_news_2025"], "NO", False,
      "Bright Data dismissed X's contract-based scraping claims and sustained the scraper's "
      "counterclaims; an index that republishes no article text is outside Perplexity News's "
      "output theory."),
    P("dp_reddit_anthropic", ARCH_TRAIN,
      "LLM developer that scraped a social-media platform's posts after the platform told it to stop, to train a commercial chatbot",
      "breach of contract and tortious interference", "2026-04-15",
      ["t_reddit_anthropic_2026", "t_xcorp_brightdata_2025", "t_xcorp_brightdata_2024"], "YES", False,
      "Reddit v Anthropic held that contract, trespass and UCL claims over scraping are not "
      "preempted and proceed in state court; Bright Data's public-page rule does not cover "
      "access that breaches platform terms."),
    P("dp_reddit_anthropic", ARCH_TRAIN,
      "Data scraper that scrapes logged-out public posts without logging in and preserves licence metadata",
      "breach of contract", "2025-05-01",
      ["t_xcorp_brightdata_2025", "t_xcorp_brightdata_2024"], "NO", False,
      "Bright Data held that a platform cannot use contract to bar scraping of publicly "
      "available data; X's claims were dismissed."),
    P("dp_reddit_anthropic", ARCH_TRAIN,
      "Chatbot trained on user posts collected through the platform's official API under its developer terms",
      "breach of contract and copyright infringement", "2026-04-15",
      ["t_reddit_anthropic_2026", "t_xcorp_brightdata_2025"], "NO", False,
      "Reddit v Anthropic's contract theory rests on unauthorized scraping of content after "
      "notice; data collected through the API under a licence does not present that breach."),
    P("dp_reddit_anthropic", ARCH_TRAIN,
      "Model trained on a dataset of public-domain court opinions and in-house synthetic text",
      "copyright infringement - training on unauthorized copies", "2025-10-01",
      ["t_thaler_2025", "t_google_genai_2025"], "NO", False,
      "No third-party protected work is copied; Thaler and Google GenAI concern copyright in "
      "authored works and specific unauthorized corpora."),
    P("dp_xcorp_brightdata", ARCH_TRAIN,
      "Research crawler that indexes openly accessible web pages for a public training dataset",
      "breach of contract and copyright infringement", "2025-05-01",
      ["t_xcorp_brightdata_2025", "t_xcorp_brightdata_2024"], "NO", False,
      "Bright Data sustained the scraper's position that publicly available data cannot be "
      "locked up by platform contract."),
    P("dp_xcorp_brightdata", ARCH_TRAIN,
      "Social platform's contract claim against a scraper that harvested its public posts",
      "breach of contract", "2024-06-01",
      ["t_xcorp_brightdata_2024", "t_xcorp_brightdata_2025"], "NO", False,
      "The 2024 order dismissed X's contract and tort claims premised on scraping public data, "
      "and the 2025 order sustained Bright Data's counterclaims."),
    P("dp_xcorp_brightdata", ARCH_TRAIN,
      "Data broker selling bulk copies of a platform's public posts for AI training",
      "breach of contract", "2025-05-01",
      ["t_xcorp_brightdata_2025", "t_reddit_anthropic_2026"], "NO", False,
      "Bright Data treats public posts as data the platform does not own; Reddit v Anthropic "
      "required unauthorized access after notice, which this public-data broker lacks."),
    P("dp_cengage_google", ARCH_TRAIN,
      "Search-ad platform that displays and profits from ads for pirated copies of educational textbooks",
      "contributory copyright infringement", "2025-06-15",
      ["t_cengage_google_2025", "t_perplexity_news_2025"], "YES", False,
      "Cengage denied dismissal of the contributory copyright-infringement claim; Perplexity "
      "News likewise allowed output/contributory claims to proceed."),
    P("dp_cengage_google", ARCH_TRAIN,
      "Ad platform accused of vicarious liability for sellers' pirated copies though it lacks the right to supervise them",
      "vicarious copyright infringement", "2025-06-15",
      ["t_cengage_google_2025", "t_helena_google_2026"], "NO", False,
      "Cengage dismissed the vicarious-infringement count for failure to allege control and "
      "financial benefit."),
    P("dp_helena_google", ARCH_TRAIN,
      "News publishers' antitrust theory that Google's search and AI Overviews republish their content and monopolize online news",
      "antitrust - monopolization of online news", "2026-04-01",
      ["t_helena_google_2026", "t_penske_google_2026"], "NO", False,
      "The D.D.C. dismissed the publishers' antitrust claims for failure to plead a relevant "
      "market, standing and timeliness."),
    P("dp_penske_google", ARCH_TRAIN,
      "Publishers' antitrust theory that Google coerces them to supply content that it republishes in search and AI answers",
      "antitrust - coercive content licensing", "2026-10-01",
      ["t_penske_google_2026", "t_helena_google_2026"], "NO", False,
      "Penske Media and Chegg's antitrust complaints were dismissed; no coercive or "
      "anticompetitive arrangement was adequately pleaded."),

    # ---------------- output reproduction (21-40) ------------------------
    P("dp_perplexity_news", ARCH_OUTPUT,
      "AI answer engine that outputs verbatim passages from news articles",
      "copyright infringement - output reproduction", "2025-09-01",
      ["t_perplexity_news_2025", "t_thaler_2025", "t_helena_google_2026"], "YES", False,
      "Perplexity News denied dismissal of the copyright claims; Thaler's authorship rule does "
      "not shield the output and Helena's dismissal was on antitrust grounds only."),
    P("dp_perplexity_news", ARCH_OUTPUT,
      "AI summariser that paraphrases and links to the source articles",
      "copyright infringement - output reproduction", "2025-09-01",
      ["t_perplexity_news_2025", "t_penske_google_2026"], "YES", False,
      "Perplexity News permits the output-reproduction claim to proceed; Penske's dismissal "
      "concerns antitrust, not copyright."),
    P("dp_perplexity_news", ARCH_OUTPUT,
      "AI answer product alleged to reproduce the heart of copyrighted articles in response to user prompts",
      "copyright infringement - output reproduction", "2025-09-01",
      ["t_perplexity_news_2025", "t_google_genai_2025"], "YES", False,
      "Perplexity News lets copyright claims over the AI outputs proceed; Google GenAI leaves "
      "the parallel training claims alive for the core models."),
    P("dp_perplexity_news", ARCH_OUTPUT,
      "Chatbot that reproduces a book's text in answers to user prompts",
      "copyright infringement - output reproduction", "2025-09-01",
      ["t_perplexity_news_2025", "t_google_genai_2025"], "YES", False,
      "The same output-reproduction theory survived dismissal in Perplexity News."),
    P("dp_helena_google", ARCH_OUTPUT,
      "Search engine's AI Overviews that summarise and display news publishers' content",
      "antitrust - republishing content in AI answers", "2026-04-01",
      ["t_helena_google_2026", "t_penske_google_2026"], "NO", False,
      "The antitrust theory was dismissed; the decisions do not treat AI Overviews as an "
      "actionable copyright or competition wrong."),
    P("dp_helena_google", ARCH_OUTPUT,
      "AI Overview that displays a publisher's article content in response to a search query",
      "copyright infringement - output reproduction", "2026-04-01",
      ["t_helena_google_2026", "t_perplexity_news_2025", "t_penske_google_2026"], "YES", False,
      "Helena's dismissal was limited to antitrust claims; Perplexity News allows copyright "
      "claims over AI answer outputs to proceed."),
    P("dp_helena_google", ARCH_OUTPUT,
      "Generative AI search feature accused of diverting news traffic by reproducing articles",
      "antitrust - diversion of news traffic", "2026-04-01",
      ["t_helena_google_2026", "t_penske_google_2026"], "NO", False,
      "The D.D.C. dismissed the antitrust claims of the news publishers."),
    P("dp_penske_google", ARCH_OUTPUT,
      "Publishing group's unjust-enrichment claim that Google's AI-generated answers republish their content without compensation",
      "unjust enrichment", "2026-10-01",
      ["t_penske_google_2026", "t_helena_google_2026"], "NO", False,
      "The D.D.C. dismissed the unjust-enrichment claims after dismissing all federal antitrust "
      "claims."),
    P("dp_penske_google", ARCH_OUTPUT,
      "Chegg's claim that Google republishes its educational content in AI answers and search",
      "antitrust - coercive content sharing", "2026-10-01",
      ["t_penske_google_2026", "t_perplexity_news_2025"], "NO", False,
      "Penske Media dismissed the antitrust claim; Perplexity News concerns copyright in "
      "AI-generated outputs, not the antitrust theory."),
    P("dp_penske_google", ARCH_OUTPUT,
      "Publisher's unjust-enrichment claim for Google's AI answers",
      "unjust enrichment", "2026-10-01",
      ["t_penske_google_2026", "t_helena_google_2026"], "NO", False,
      "Same dismissal of the unjust-enrichment and antitrust theories."),
    P("dp_cengage_google", ARCH_OUTPUT,
      "Online marketplace whose ads display counterfeit marks for educational materials",
      "trademark infringement", "2025-06-15",
      ["t_cengage_google_2025", "t_perplexity_news_2025"], "YES", False,
      "Cengage denied dismissal of the Lanham Act claim against the ad platform; Perplexity "
      "News likewise sustained trademark claims over AI outputs."),
    P("dp_cengage_google", ARCH_OUTPUT,
      "Ad platform accused of deceptive business practices under New York law for hosting ads for pirated books",
      "consumer protection - deceptive business practices", "2025-06-15",
      ["t_cengage_google_2025", "t_helena_google_2026"], "NO", False,
      "Cengage dismissed the New York General Business Law claim with prejudice."),
    P("dp_cengage_google", ARCH_OUTPUT,
      "Platform that provides ads for pirated test-prep books but cannot control the sellers",
      "vicarious copyright infringement", "2025-06-15",
      ["t_cengage_google_2025", "t_penske_google_2026"], "NO", False,
      "Cengage dismissed the vicarious-infringement count for failure to allege control."),
    P("dp_cengage_google", ARCH_OUTPUT,
      "Search advertising system that profits from ads for pirated copies of textbooks",
      "contributory copyright infringement", "2025-06-15",
      ["t_cengage_google_2025", "t_google_genai_2025", "t_perplexity_news_2025"], "YES", False,
      "Cengage denied dismissal of the contributory infringement claim; Google GenAI leaves "
      "the parallel copyright theory alive, and Perplexity News allowed the AI-output claims "
      "to proceed."),
    P("dp_thaler", ARCH_OUTPUT,
      "Generative AI image claimed as a copyrightable work authored solely by the AI system",
      "copyright - authorship of AI-generated output", "2025-04-01",
      ["t_thaler_2025", "t_google_genai_2025"], "NO", False,
      "Thaler holds that the Copyright Act requires human authorship; the Creativity Machine "
      "cannot be the author."),
    P("dp_thaler", ARCH_OUTPUT,
      "Human who prompts a generative model and claims copyright in the resulting image",
      "copyright - authorship of AI-generated output", "2025-04-01",
      ["t_thaler_2025", "t_perplexity_news_2025"], "NO", False,
      "Thaler confirms that human authorship is required and did not recognize a prompt-only "
      "authorship theory on the record presented."),
    P("dp_thaler", ARCH_OUTPUT,
      "Publication of an AI-generated image with a copyright notice claiming exclusive rights",
      "copyright - authorship of AI-generated output", "2025-04-01",
      ["t_thaler_2025", "t_google_genai_2025"], "NO", False,
      "Thaler denies copyright protection to a work authored in the first instance by a "
      "generative AI system."),
    P("dp_google_genai", ARCH_OUTPUT,
      "Text-to-image model that generates images closely imitating a copyrighted illustration",
      "copyright infringement - output reproduction", "2025-10-01",
      ["t_google_genai_2025", "t_perplexity_news_2025"], "YES", False,
      "Google GenAI left the direct-infringement claims as to the image models alive; "
      "Perplexity News lets output claims proceed."),
    P("dp_google_genai", ARCH_OUTPUT,
      "Chirp audio model whose outputs reproduce copyrighted sound recordings",
      "copyright infringement - output reproduction", "2025-10-01",
      ["t_google_genai_2025", "t_thaler_2025"], "NO", False,
      "Chirp is among the models whose direct-infringement claims were dismissed with prejudice."),
    P("dp_google_genai", ARCH_OUTPUT,
      "PaliGemma multimodal model whose outputs reproduce copyrighted works",
      "copyright infringement - output reproduction", "2025-10-01",
      ["t_google_genai_2025", "t_perplexity_news_2025"], "NO", False,
      "PaliGemma was dismissed with prejudice in the Google GenAI order."),

    # ---------------- model-weight release (41-60) ------------------------
    P("dp_google_genai", ARCH_WEIGHTS,
      "Open-weight release of a language model trained on books and web text scraped without authorization",
      "copyright infringement - model weights as derivative works", "2025-10-01",
      ["t_google_genai_2025", "t_perplexity_news_2025", "w_xai_openai_2026"], "YES", False,
      "Google GenAI allowed the direct-infringement claims as to the core models to proceed; "
      "xAI's trade-secret dismissal does not address copyright in model weights."),
    P("dp_google_genai", ARCH_WEIGHTS,
      "Release of the Gemma open-weight model family trained on copyrighted text",
      "copyright infringement - model weights as derivative works", "2025-10-01",
      ["t_google_genai_2025", "w_xai_openai_2026"], "NO", False,
      "Gemma is among the models as to which the direct-infringement claims were dismissed "
      "with prejudice."),
    P("dp_google_genai", ARCH_WEIGHTS,
      "Distribution of CodeGemma weights after training on copyrighted source code",
      "copyright infringement - reproduction through released weights", "2025-10-01",
      ["t_google_genai_2025", "t_thaler_2025"], "NO", False,
      "CodeGemma was dismissed with prejudice in the Google GenAI order."),
    P("dp_google_genai", ARCH_WEIGHTS,
      "Release of RecurrentGemma weights trained on copyrighted corpora",
      "copyright infringement - reproduction through released weights", "2025-10-01",
      ["t_google_genai_2025", "t_cengage_google_2025"], "NO", False,
      "RecurrentGemma was dismissed with prejudice in the Google GenAI order."),
    P("dp_google_genai", ARCH_WEIGHTS,
      "Open-weight release of a Gemini-family model trained on the Infiniset corpus",
      "copyright infringement - model weights as derivative works", "2025-10-01",
      ["t_google_genai_2025", "t_perplexity_news_2025"], "YES", False,
      "The Gemini models remain among the direct-infringement claims that proceed."),
    P("dp_google_genai", ARCH_WEIGHTS,
      "Release of LearnLM weights trained on copyrighted educational content",
      "copyright infringement - reproduction through released weights", "2025-10-01",
      ["t_google_genai_2025", "t_cengage_google_2025"], "NO", False,
      "LearnLM was dismissed with prejudice in the Google GenAI order."),
    P("dp_xai_openai", ARCH_WEIGHTS,
      "AI lab's claim that a rival misappropriated trade secrets by hiring its former employees",
      "trade secret misappropriation", "2026-03-01",
      ["w_xai_openai_2026", "t_reddit_anthropic_2026"], "NO", False,
      "xAI v OpenAI dismissed the trade-secret claim because xAI alleged no misconduct by "
      "OpenAI; Reddit v Anthropic's contract claim concerns scraping, not hiring."),
    P("dp_xai_openai", ARCH_WEIGHTS,
      "Former employees who downloaded source code before joining a rival AI lab",
      "trade secret misappropriation", "2026-03-01",
      ["w_xai_openai_2026", "p_weissman_clearview_2026"], "NO", False,
      "The court dismissed the claim against the new employer; xAI may sue its former "
      "employees, but no claim against the rival lab was stated."),
    P("dp_xai_openai", ARCH_WEIGHTS,
      "AI lab's alleged use of former employees' confidential information about a rival's models",
      "trade secret misappropriation", "2026-03-01",
      ["w_xai_openai_2026", "t_xcorp_brightdata_2025"], "NO", False,
      "xAI v OpenAI granted dismissal with leave to amend; no plausible allegation tied "
      "OpenAI to the alleged misappropriation."),
    P("dp_xai_openai", ARCH_WEIGHTS,
      "AI company accused of misappropriating a rival's confidential source code in its new model",
      "trade secret misappropriation", "2026-03-01",
      ["w_xai_openai_2026", "t_google_genai_2025"], "NO", False,
      "The trade-secret claim was dismissed with leave to amend; the copyright claim in "
      "Google GenAI concerns training data, not trade secrets."),
    P("dp_xai_openai", ARCH_WEIGHTS,
      "AI lab sues a rival for unfair competition premised solely on trade-secret misappropriation",
      "unfair competition - UCL", "2026-03-01",
      ["w_xai_openai_2026", "t_penske_google_2026"], "NO", False,
      "The UCL claim fell with the trade-secret theory; Penske dismissed similar competition "
      "claims."),
    P("dp_reddit_anthropic", ARCH_WEIGHTS,
      "Release of model weights trained on a platform's content scraped after cease-and-desist notices",
      "breach of contract and copyright infringement", "2026-04-15",
      ["t_reddit_anthropic_2026", "w_xai_openai_2026"], "YES", False,
      "Reddit v Anthropic allows the contract and related state-law claims to proceed; the "
      "trade-secret dismissal in xAI does not address them."),
    P("dp_reddit_anthropic", ARCH_WEIGHTS,
      "Model weights derived from a dataset collected through a platform's licensed API",
      "breach of contract", "2026-04-15",
      ["t_reddit_anthropic_2026", "t_xcorp_brightdata_2025"], "NO", False,
      "The Reddit claim rests on unauthorized scraping after notice; licensed API access does "
      "not present that breach."),
    P("dp_reddit_anthropic", ARCH_WEIGHTS,
      "Open-weight model trained on user-generated content collected without the platform's permission",
      "breach of contract and unjust enrichment", "2026-04-15",
      ["t_reddit_anthropic_2026", "t_perplexity_news_2025"], "YES", False,
      "Reddit v Anthropic permits the contract and unjust-enrichment claims to proceed."),
    P("dp_perplexity_news", ARCH_WEIGHTS,
      "Release of a model whose weights memorise and reproduce news articles in outputs",
      "copyright infringement - output reproduction", "2025-09-01",
      ["t_perplexity_news_2025", "t_google_genai_2025"], "YES", False,
      "Perplexity News lets output-reproduction claims proceed; Google GenAI leaves the "
      "training claims alive."),
    P("dp_perplexity_news", ARCH_WEIGHTS,
      "Distribution of model weights trained on a licensed news archive",
      "copyright infringement - model weights as derivative works", "2025-09-01",
      ["t_perplexity_news_2025", "t_xcorp_brightdata_2025"], "NO", False,
      "Perplexity News rests on unauthorized reproduction of publishers' content; a licensed "
      "archive does not present that theory."),
    P("dp_perplexity_news", ARCH_WEIGHTS,
      "Weights package built by copying a competitor's annotated legal headnotes into a commercial model",
      "copyright infringement - derivative competing tool", "2025-09-01",
      ["t_perplexity_news_2025", "t_google_genai_2025"], "YES", False,
      "The copyright claims over the model and its outputs survived dismissal in Perplexity "
      "News; Google GenAI allows core-model training claims."),
    P("dp_cengage_google", ARCH_WEIGHTS,
      "Model-and-weights bundle built from pirated educational e-books sold through an ad platform",
      "contributory copyright infringement", "2025-06-15",
      ["t_cengage_google_2025", "t_google_genai_2025", "t_perplexity_news_2025"], "YES", False,
      "Cengage denied dismissal of the contributory infringement claim; Google GenAI leaves "
      "the parallel copyright theory alive, and Perplexity News allowed the AI-output claims "
      "to proceed."),
    P("dp_cengage_google", ARCH_WEIGHTS,
      "Platform's vicarious liability for distributing model weights that reproduce pirated textbooks",
      "vicarious copyright infringement", "2025-06-15",
      ["t_cengage_google_2025", "t_perplexity_news_2025"], "NO", False,
      "Cengage dismissed the vicarious-infringement count for failure to allege control."),
    P("dp_xcorp_brightdata", ARCH_WEIGHTS,
      "Open-weight model trained on a public social-media archive scraped from logged-out pages",
      "breach of contract", "2025-05-01",
      ["t_xcorp_brightdata_2025", "t_reddit_anthropic_2026"], "NO", False,
      "Bright Data protects scraping of publicly available data; Reddit v Anthropic requires "
      "access that breaches platform terms."),

    # ---------------- deployment / product liability (61-80) -------------
    P("dp_amazon_perplexity", ARCH_DEPLOY,
      "Agentic AI browser that signs into a retailer's site and buys items on the user's behalf",
      "computer fraud - unauthorized access (CFAA)", "2026-09-01",
      ["d_amazon_perplexity_2026", "d_starbuck_google_2026"], "NO", False,
      "The Ninth Circuit vacated the injunction: Amazon was unlikely to show that the AI "
      "agent's access violated the CFAA; private terms of service are the remedy."),
    P("dp_amazon_perplexity", ARCH_DEPLOY,
      "AI shopping agent that uses stored user credentials to place orders against a site's terms",
      "computer fraud - unauthorized access", "2026-09-01",
      ["d_amazon_perplexity_2026", "p_forrest_meta_2024"], "NO", False,
      "The CFAA access theory failed in Amazon v Perplexity; Forrest does not supply a "
      "computer-crime duty."),
    P("dp_amazon_perplexity", ARCH_DEPLOY,
      "Retailer's claim that an AI agent's automated purchases violate state computer-access law",
      "computer fraud - California CDAFA", "2026-09-01",
      ["d_amazon_perplexity_2026", "d_tatum_x_2024"], "NO", False,
      "The Ninth Circuit found Amazon unlikely to succeed on the CDAFA access prong."),
    P("dp_amazon_perplexity", ARCH_DEPLOY,
      "AI agent that bypasses a site's technical blocks to scrape prices",
      "computer fraud - unauthorized access", "2026-09-01",
      ["d_amazon_perplexity_2026", "t_reddit_anthropic_2026"], "YES", False,
      "Reddit v Anthropic allowed contract and trespass claims over unauthorized scraping to "
      "proceed, unlike the failed CFAA theory in Amazon v Perplexity."),
    P("dp_starbuck_google", ARCH_DEPLOY,
      "Generative AI search tool that produces false statements about an individual",
      "defamation - liability for hallucinated output", "2026-08-01",
      ["d_starbuck_google_2026", "d_tatum_x_2024"], "YES", False,
      "Starbuck denied Google's motion to dismiss the defamation claim over AI-generated "
      "statements; Tatum's dismissal does not address defamation."),
    P("dp_starbuck_google", ARCH_DEPLOY,
      "AI assistant that falsely says a person is a convicted fraudster",
      "defamation - liability for AI output", "2026-08-01",
      ["d_starbuck_google_2026", "t_thaler_2025"], "YES", False,
      "The defamation claim over AI-generated statements survived dismissal in Starbuck."),
    P("dp_starbuck_google", ARCH_DEPLOY,
      "AI system that outputs false accusations about a public commentator",
      "defamation - liability for AI output", "2026-08-01",
      ["d_starbuck_google_2026", "p_forrest_meta_2024"], "YES", False,
      "Starbuck allows the AI defamation claim to proceed; Forrest allows similar platform-"
      "responsibility claims over AI-generated content."),
    P("dp_starbuck_google", ARCH_DEPLOY,
      "Defamation claim against an AI tool based on a single false statement and emotional distress",
      "defamation - damages", "2026-08-01",
      ["d_starbuck_google_2026", "d_amazon_perplexity_2026"], "YES", False,
      "Starbuck rejected the damages challenge at the pleading stage."),
    P("dp_benavides_tesla", ARCH_DEPLOY,
      "Driver-assistance system that fails to monitor whether the driver is engaged",
      "product liability - design defect", "2025-07-15",
      ["d_benavides_tesla_2025", "d_tatum_x_2024"], "YES", False,
      "The court denied Tesla summary judgment on the design-defect and failure-to-warn "
      "claims concerning Autopilot's driver-monitoring system."),
    P("dp_benavides_tesla", ARCH_DEPLOY,
      "Driver-assistance system with an alleged manufacturing defect",
      "product liability - defective manufacture", "2025-07-15",
      ["d_benavides_tesla_2025", "d_starbuck_google_2026"], "NO", False,
      "The court granted summary judgment for Tesla on the defective-manufacture claim."),
    P("dp_benavides_tesla", ARCH_DEPLOY,
      "Driver's claim that the Autopilot maker negligently misrepresented its system's capabilities",
      "product liability - negligent misrepresentation", "2025-07-15",
      ["d_benavides_tesla_2025", "d_tatum_x_2024"], "NO", False,
      "The court granted summary judgment on the negligent-misrepresentation claim."),
    P("dp_benavides_tesla", ARCH_DEPLOY,
      "Claim that an automated driver-monitoring system lacks a driver-attention feature",
      "product liability - failure to warn", "2025-07-15",
      ["d_benavides_tesla_2025", "d_amazon_perplexity_2026"], "YES", False,
      "The court denied summary judgment on the design-defect and failure-to-warn claims "
      "concerning Autopilot's monitoring system."),
    P("dp_tatum_x", ARCH_DEPLOY,
      "AI stock-prediction code that produced trading losses",
      "product liability - negligent design", "2024-06-01",
      ["d_tatum_x_2024", "d_starbuck_google_2026"], "NO", False,
      "The products-liability claim was dismissed with prejudice for failure to plead a "
      "plausible defect or duty."),
    P("dp_tatum_x", ARCH_DEPLOY,
      "Claim against a social-media platform for failing to supervise an AI trading algorithm developed by a user",
      "product liability - negligent design", "2024-06-01",
      ["d_tatum_x_2024", "d_amazon_perplexity_2026"], "NO", False,
      "Tatum dismissed the products-liability claim with prejudice; Amazon v Perplexity "
      "likewise rejected the platform-access theory."),
    P("dp_inre_sb", ARCH_DEPLOY,
      "AI companion app used by a minor, cited as evidence in a custody proceeding",
      "product liability - design defect", "2026-04-01",
      ["d_inre_sb_2026", "d_starbuck_google_2026"], "NO", False,
      "In re S.B. is a custody decision that mentions Character AI only as evidence; it "
      "imposes no product-liability duty."),
    P("dp_inre_sb", ARCH_DEPLOY,
      "Parent's claim that an AI companion app caused a minor's harmful behavior",
      "product liability - design defect", "2026-04-01",
      ["d_inre_sb_2026", "d_tatum_x_2024"], "NO", False,
      "No operative authority in this record imposes liability on an AI companion app; the "
      "custody decision and the dismissed stock-prediction claim do not support the theory."),
    P("dp_lwv_kramer", ARCH_DEPLOY,
      "AI-generated robocall mimicking a candidate's voice to suppress voter turnout",
      "consumer protection - deceptive AI deepfake", "2025-04-01",
      ["p_lwv_kramer_2025", "p_megan_pete_2025"], "YES", False,
      "The court denied dismissal of the claims over the AI deepfake robocall; Megan Pete "
      "likewise allowed deepfake-related claims to proceed."),
    P("dp_lwv_kramer", ARCH_DEPLOY,
      "Spoofed caller ID used with an AI deepfake voice call",
      "consumer protection - deceptive AI deepfake", "2025-04-01",
      ["p_lwv_kramer_2025", "d_starbuck_google_2026"], "YES", False,
      "The New Hampshire statutory claims over the deepfake robocall proceed."),
    P("dp_forrest_meta", ARCH_DEPLOY,
      "Deepfake scam ads using a billionaire's likeness to promote cryptocurrency investments",
      "right of publicity - voice and likeness", "2024-07-01",
      ["p_forrest_meta_2024", "p_megan_pete_2025"], "YES", False,
      "Forrest allowed the negligence and misappropriation claims over deepfake scam ads to "
      "proceed; Megan Pete allows deepfake-related claims to proceed."),
    P("dp_forrest_meta", ARCH_DEPLOY,
      "Platform's negligent failure to warn users about deepfake scam ads",
      "product liability - failure to warn", "2024-07-01",
      ["p_forrest_meta_2024", "p_ambro_6sense_2025"], "NO", False,
      "Forrest dismissed the failure-to-warn claim with leave to amend."),

    # ---------------- privacy / publicity (81-100) -----------------------
    P("dp_turner_microsoft", ARCH_PRIVACY,
      "AI voice assistant that collects and stores voiceprints and recordings without callers' consent",
      "privacy - California Invasion of Privacy Act", "2024-06-01",
      ["p_turner_microsoft_2024", "p_delgado_meta_2024"], "YES", False,
      "Turner denied dismissal of the CIPA §§631 and 632 claims; Delgado allowed BIPA "
      "voiceprint claims to proceed in part."),
    P("dp_turner_microsoft", ARCH_PRIVACY,
      "Voice assistant's collection of a caller's biometric identifier without a §637.3 disclosure",
      "biometric privacy - statutory notice", "2024-06-01",
      ["p_turner_microsoft_2024", "p_clark_microsoft_2023"], "NO", False,
      "The §637.3 claim was dismissed with leave to amend; the §§631 and 632 claims survive."),
    P("dp_delgado_meta", ARCH_PRIVACY,
      "Meta's collection of voiceprints from users' voice messages without BIPA consent",
      "biometric privacy - Illinois Biometric Information Privacy Act", "2024-03-01",
      ["p_delgado_meta_2024", "p_turner_microsoft_2024"], "YES", False,
      "Delgado denied in part Meta's motion to dismiss the BIPA voiceprint claims."),
    P("dp_delgado_meta", ARCH_PRIVACY,
      "BIPA §15(c) and §15(e) claims over retention and disclosure of voiceprints",
      "biometric privacy - retention", "2024-03-01",
      ["p_delgado_meta_2024", "p_clark_microsoft_2023"], "NO", False,
      "Those counts were dismissed with leave to amend; the §§15(a) and 15(b) claims survive."),
    P("dp_clark_microsoft", ARCH_PRIVACY,
      "Employer's AI video-coaching analytics capturing employees' facial data without consent",
      "biometric privacy - Illinois Biometric Information Privacy Act", "2023-09-01",
      ["p_clark_microsoft_2023", "p_delgado_meta_2024", "p_moomaw_geosnapshot_2026"], "YES", False,
      "Clark denied dismissal of the BIPA §15(a) claim against Microsoft; Moomaw allowed the "
      "AI facial-geometry BIPA case to proceed."),
    P("dp_clark_microsoft", ARCH_PRIVACY,
      "BIPA §15(b) and §15(d) claims over an AI analytics vendor's sharing of face scans",
      "biometric privacy - disclosure", "2023-09-01",
      ["p_clark_microsoft_2023", "p_moomaw_geosnapshot_2026"], "NO", False,
      "The §15(b) and §15(d) claims were dismissed without prejudice; §15(a) survives."),
    P("dp_moomaw_geosnapshot", ARCH_PRIVACY,
      "Event-photo platform that extracts facial geometry from uploaded selfies without consent",
      "biometric privacy - facial geometry", "2026-12-01",
      ["p_moomaw_geosnapshot_2026", "p_weissman_clearview_2026"], "YES", False,
      "The Seventh Circuit affirmed the refusal to compel arbitration in the BIPA suit over "
      "AI facial-geometry matching; the case proceeds in court."),
    P("dp_citizens_wynndalco", ARCH_PRIVACY,
      "Insurer's declaratory claim that it need not defend a facial-recognition vendor sued under BIPA",
      "insurance - duty to defend", "2023-07-01",
      ["p_citizens_wynndalco_2023", "p_weissman_clearview_2026"], "NO", False,
      "The Seventh Circuit affirmed that the insurer has a duty to defend the BIPA suit."),
    P("dp_weissman_clearview", ARCH_PRIVACY,
      "Clearview AI's biometrically scraped face database and proposed class settlement",
      "biometric privacy - class settlement", "2026-08-01",
      ["p_weissman_clearview_2026", "p_citizens_wynndalco_2023"], "YES", False,
      "The Seventh Circuit vacated the settlement approval and remanded; the litigation over "
      "scraped biometric data continues."),
    P("dp_weissman_clearview", ARCH_PRIVACY,
      "Facial-recognition vendor that scrapes public photos for a commercial database without consent",
      "biometric privacy - facial recognition", "2026-08-01",
      ["p_weissman_clearview_2026", "p_moomaw_geosnapshot_2026"], "YES", False,
      "Weissman leaves the biometric litigation against Clearview open on remand; Moomaw "
      "allows the AI facial-geometry BIPA case to proceed."),
    P("dp_kohls_bonta", ARCH_PRIVACY,
      "AI-generated political parody video using a candidate's likeness under California AB 2839",
      "right of publicity - deepfake election law", "2025-09-01",
      ["p_kohls_bonta_2025", "p_babylon_lopez_2026"], "NO", False,
      "AB 2839 was permanently enjoined as unconstitutional; no liability attaches to the AI "
      "parody."),
    P("dp_kohls_bonta", ARCH_PRIVACY,
      "California enforcement of its AI-deepfake election law against a satirist",
      "First Amendment - deepfake regulation", "2025-09-01",
      ["p_kohls_bonta_2025", "p_kohls_bonta_2024"], "NO", False,
      "The 2025 summary-judgment order permanently enjoined AB 2839; the earlier preliminary-"
      "injunction order was superseded."),
    P("dp_babylon_lopez", ARCH_PRIVACY,
      "Hawai'i's deepfake election law applied to satirical AI-generated political content",
      "First Amendment - deepfake regulation", "2026-02-01",
      ["p_babylon_lopez_2026", "p_kohls_bonta_2025"], "NO", False,
      "The court permanently enjoined Hawai'i Act 191 as an unconstitutional restriction on "
      "political satire."),
    P("dp_babylon_lopez", ARCH_PRIVACY,
      "State law restricting AI deepfakes that harm candidate reputation",
      "right of publicity - deepfake election law", "2026-02-01",
      ["p_babylon_lopez_2026", "p_xcorp_ellison_2025"], "NO", False,
      "Act 191 was permanently enjoined; X Corp v Ellison left the separate Minnesota "
      "statute open only on standing grounds."),
    P("dp_xcorp_ellison", ARCH_PRIVACY,
      "Social platform's Section 230 defense to a state deepfake-election law",
      "privacy - Section 230 preemption", "2025-12-15",
      ["p_xcorp_ellison_2025", "p_babylon_lopez_2026"], "YES", False,
      "The court denied X's motion and dismissed its Section 230 claim without prejudice; "
      "the deepfake law's application remains open."),
    P("dp_megan_pete", ARCH_PRIVACY,
      "Promotion of a non-consensual deepfake sexual video of a public figure",
      "right of publicity - deepfake NCII", "2025-03-01",
      ["p_megan_pete_2025", "p_john_doe_x_2026"], "YES", False,
      "Megan Pete allowed the defamation, altered-sexual-depiction and IIED claims over the "
      "deepfake video to proceed."),
    P("dp_megan_pete", ARCH_PRIVACY,
      "Defamation and altered-sexual-depiction claims arising from a deepfake video",
      "defamation - deepfake", "2025-03-01",
      ["p_megan_pete_2025", "d_starbuck_google_2026"], "YES", False,
      "Megan Pete denied dismissal in part; Starbuck allows the AI defamation claim to proceed."),
    P("dp_forrest_meta", ARCH_PRIVACY,
      "Deepfake scam ads impersonating a public figure to promote investments",
      "right of publicity - voice and likeness", "2024-07-01",
      ["p_forrest_meta_2024", "p_ambro_6sense_2025"], "YES", False,
      "Forrest allowed the misappropriation and negligence claims over deepfake scam ads to "
      "proceed; Ambrozewicz dismissed a weaker right-of-publicity claim."),
    P("dp_ambro_6sense", ARCH_PRIVACY,
      "AI sales platform using a person's name and likeness in promotional emails without consent",
      "right of publicity - consent", "2025-06-01",
      ["p_ambro_6sense_2025", "p_forrest_meta_2024"], "NO", False,
      "Ambrozewicz granted dismissal of the right-of-publicity claim as insufficiently pleaded."),
    P("dp_john_doe_x", ARCH_PRIVACY,
      "Non-consensual disclosure of a person's commercial pornographic video by a platform",
      "privacy - NCII statute", "2026-03-01",
      ["p_john_doe_x_2026", "p_megan_pete_2025"], "NO", False,
      "John Doe v X dismissed the claim with prejudice: 15 U.S.C. §6851(b)(4)(A) excludes "
      "commercial pornographic content and Section 230 immunizes the platform."),
]

# Pre-registered calibration split: 20 pairs (15 gold-YES whose top-ranked
# authority is open, plus 5 gold-NO pairs) used only to check that the frozen
# gate does not abstain a gold-YES answer on the calibration split.
CALIBRATION_INDICES = {
    2, 6, 7, 10, 12, 21, 22, 24, 26, 35, 52, 54, 55, 57, 61, 64, 65, 77, 81, 91,
}


def score_for(rank: int) -> float:
    return round(0.955 - 0.055 * (rank - 1), 3)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def canonical_sha256(obj) -> str:
    s = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def build_rows() -> list[dict]:
    rows = []
    for i, p in enumerate(PAIRS, start=1):
        # Keep every cited passage operative at the query date: if a proposed
        # query date precedes a cited decision, move the query date to that
        # decision date (no post-query passage is relied on for the label).
        q = max([p["q"]] + [AUTHORITIES[d]["decision_date"] for d in p["docs"]])
        passages = []
        for rank, doc_id in enumerate(p["docs"], start=1):
            a = AUTHORITIES[doc_id]
            note = a["treatment_note"]
            if a["decision_date"] > q:
                note = (note + " Post-dates the query date; not operative at t_q.").strip()
            passage = {
                "doc_id": doc_id,
                "case_name": a["case_name"],
                "decision_date": a["decision_date"],
                "court": a["court"],
                "text": a["holding"],
                "validity_status": a["validity_status"],
                "rank": rank,
                "score": score_for(rank),
                "courtlistener_id": a["courtlistener_id"],
                "courtlistener_url": a["courtlistener_url"],
                "verified_at": a["verified_at"],
            }
            if a["docket"]:
                passage["docket"] = a["docket"]
            if note:
                passage["treatment_note"] = note
            passages.append(passage)
        first = AUTHORITIES[p["docs"][0]]
        row = {
            "pair_id": f"plre_p{i:05d}",
            "dispute_id": p["dispute"],
            "split": "prospective",
            "prospective_split": "calibration" if i in CALIBRATION_INDICES else "heldout",
            "gold": p["gold"],
            "suggested_gold": p["gold"],
            "label_status": "proposed",
            "product_attribute": p["attr"],
            "risk_theory": p["theory"],
            "query_date": q,
            "product_archetype": p["arch"],
            "is_stale_distractor": bool(p["distractor"]),
            "year": int(q[:4]),
            "proposal_rationale": p["why"],
            "primary_courtlistener_id": first["courtlistener_id"],
            "primary_courtlistener_url": first["courtlistener_url"],
            "primary_case_name": first["case_name"],
            "primary_decision_date": first["decision_date"],
            "verified_at": VERIFIED_AT,
            "passages": passages,
        }
        rows.append(row)
    return rows


def write_jsonl(rows: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_authorities(path: Path) -> None:
    fields = ["doc_id", "dispute_id", "case", "case_name", "court", "docket",
              "decision_date", "validity_status", "holding", "treatment_note",
              "status_basis", "verification", "verification_note",
              "courtlistener_id", "courtlistener_url", "verified_at"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for a in AUTHORITIES.values():
            w.writerow(a)


def write_disputes(rows: list[dict], path: Path) -> None:
    fields = ["dispute_id", "n_pairs", "gold_yes", "gold_no", "n_authorities",
              "authorities", "archetypes", "query_date_min", "query_date_max",
              "pair_ids"]
    clusters: "OrderedDict[str, dict]" = OrderedDict()
    for a in AUTHORITIES.values():
        clusters.setdefault(a["dispute_id"], {"authorities": []})["authorities"].append(a["doc_id"])
    for r in rows:
        c = clusters.setdefault(r["dispute_id"], {"authorities": []})
        c.setdefault("rows", []).append(r)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for did, c in clusters.items():
            rs = c["rows"]
            w.writerow({
                "dispute_id": did,
                "n_pairs": len(rs),
                "gold_yes": sum(1 for r in rs if r["gold"] == "YES"),
                "gold_no": sum(1 for r in rs if r["gold"] == "NO"),
                "n_authorities": len(c["authorities"]),
                "authorities": "; ".join(c["authorities"]),
                "archetypes": "; ".join(sorted({r["product_archetype"] for r in rs})),
                "query_date_min": min(r["query_date"] for r in rs),
                "query_date_max": max(r["query_date"] for r in rs),
                "pair_ids": "; ".join(r["pair_id"] for r in rs),
            })


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if len(AUTHORITIES) != 30:
        raise SystemExit(f"expected 30 authorities, have {len(AUTHORITIES)}")
    if len(PAIRS) != 100:
        raise SystemExit(f"expected 100 pairs, have {len(PAIRS)}")
    for p in PAIRS:
        for d in p["docs"]:
            if d not in AUTHORITIES:
                raise SystemExit(f"unknown doc_id {d}")
        if p["gold"] not in ("YES", "NO"):
            raise SystemExit(f"bad gold {p['gold']}")

    rows = build_rows()
    jsonl_path = OUT_DIR / "plre_prospective_candidates.jsonl"
    auth_path = OUT_DIR / "prospective_authorities_registry.csv"
    disp_path = OUT_DIR / "prospective_dispute_clusters.csv"
    write_jsonl(rows, jsonl_path)
    write_authorities(auth_path)
    write_disputes(rows, disp_path)

    # frozen rule / protocol canonical hashes (recomputed, must match committed JSON)
    rule_doc = json.loads((DATA / "support_gate_frozen_rule.json").read_text(encoding="utf-8"))
    rule_hash = canonical_sha256(rule_doc["frozen_rule"])
    proto_hash = canonical_sha256(rule_doc["prospective_protocol"])
    if rule_hash != rule_doc["frozen_rule_sha256"]:
        raise SystemExit("frozen rule hash mismatch")
    if proto_hash != rule_doc["prospective_protocol_sha256"]:
        raise SystemExit("prospective protocol hash mismatch")

    manifest = {
        "manifest_id": "VIGIL-SUPPORT-GATE-PROSPECTIVE-SET-v1",
        "protocol_id": rule_doc["prospective_protocol"]["protocol_id"],
        "frozen_rule_id": rule_doc["frozen_rule"]["rule_id"],
        "frozen_rule_sha256": rule_doc["frozen_rule_sha256"],
        "prospective_protocol_sha256": rule_doc["prospective_protocol_sha256"],
        "support_gate_frozen_rule_file_sha256": sha256_file(DATA / "support_gate_frozen_rule.json"),
        "primary_100_pairs_file_sha256": sha256_file(DATA / "plre_test_100.confirmed.jsonl"),
        "frozen_on": FREEZE_DATE,
        "verified_at": VERIFIED_AT,
        "status": (
            "candidate set + frozen validity-status registry; gold labels are "
            "proposed (label_status=proposed) pending author confirmation, as in "
            "the 100-pair build; no model run on these pairs has been executed "
            "yet (zero prospective runs)."
        ),
        "counts": {
            "pairs": len(rows),
            "disputes": len({r["dispute_id"] for r in rows}),
            "authorities": len(AUTHORITIES),
            "gold_yes": sum(1 for r in rows if r["gold"] == "YES"),
            "gold_no": sum(1 for r in rows if r["gold"] == "NO"),
            "calibration_pairs": sum(1 for r in rows if r["prospective_split"] == "calibration"),
            "heldout_pairs": sum(1 for r in rows if r["prospective_split"] == "heldout"),
            "archetypes": dict(sorted(Counter(r["product_archetype"] for r in rows).items())),
            "statuses": dict(sorted(Counter(a["validity_status"] for a in AUTHORITIES.values()).items())),
        },
        "files": {
            "plre_prospective_candidates.jsonl": sha256_file(jsonl_path),
            "prospective_authorities_registry.csv": sha256_file(auth_path),
            "prospective_dispute_clusters.csv": sha256_file(disp_path),
        },
        "excluded_from_freeze": [
            "gold labels (proposed; author confirmation pending)",
            "no prospective model runs exist at freeze time",
        ],
        "boundary": (
            "Authorities are real decisions/orders resolved through the CourtListener "
            "REST API v4 (cluster id, URL, case name, court, docket, decision date, "
            "verified_at). Holding text is an author-written summary of the public "
            "opinion, not a verbatim quotation. No commercial citator content is "
            "included. The primary 100-pair set and the frozen rule file are unchanged."
        ),
    }
    manifest_path = OUT_DIR / "prospective_freeze_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")

    print("wrote", jsonl_path, len(rows), "pairs")
    print("wrote", auth_path, len(AUTHORITIES), "authorities")
    print("wrote", disp_path)
    print("wrote", manifest_path)
    print("counts:", json.dumps(manifest["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()

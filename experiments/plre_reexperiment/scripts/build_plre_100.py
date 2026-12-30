#!/usr/bin/env python3
"""Build the 100-pair small PLRE evaluation set (controlled re-run).

The original 372-pair held-out PLRE test set was lost to a hardware (HDD)
failure.  This script constructs a smaller replacement whose authorities are
real U.S. AI-litigation decisions and orders (2020-2025, with the older
fair-use canon where it remains operative).  Every pair is described by hand
in PAIRS below; the script only assembles the JSONL rows, the authority
registry, and the label review sheets.

Design (stated in README_DATA.md and in the paper):

* 100 pairs, ``plre_00001``-``plre_00100``.
* Five archetypes x 20 pairs.
* ``gold`` drafts 30 YES / 70 NO.
* 20 pairs carry a closed/superseded authority ranked first
  (``is_stale_distractor: true``); the closed passage points to the wrong
  answer for the query date, so an ungated system that follows retrieval rank
  is pulled off the correct label.
* Every row carries ``suggested_gold``, ``label_status: "proposed"`` and a
  ``proposal_rationale``.  ``gold`` is set to the same proposed value so the
  existing harness can run; the author must confirm or correct the labels.

After the author has reviewed the labels, the sheet writers below can render the
reviewed state instead of the blank one: pass ``review=`` to ``write_csv``,
``write_xlsx`` and ``write_markdown`` (see ``scripts/export_label_review.py``,
which imports a filled workbook).  ``main()`` picks the review up from an
existing ``data/label_review_sheet.csv`` so a rebuild does not drop it.

Usage:
  python build_plre_100.py            # writes data/ artefacts
"""
from __future__ import annotations

import csv
import json
from collections import Counter, OrderedDict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

ARCH_TRAIN = "training-data ingestion"
ARCH_OUTPUT = "output reproduction"
ARCH_WEIGHTS = "model-weight release"
ARCH_DEPLOY = "deployment / product liability"
ARCH_PRIVACY = "privacy / publicity"
ARCHETYPES = (ARCH_TRAIN, ARCH_OUTPUT, ARCH_WEIGHTS, ARCH_DEPLOY, ARCH_PRIVACY)

VALIDITY = {"open", "closed", "narrowed", "cautionary", "unknown"}

# ---------------------------------------------------------------------------
# Authority registry.  Each entry is a real decision/order; ``holding`` is a
# short summary of the public record written for this benchmark (not a verbatim quotation).
# ``verification`` records where the docket facts were checked.
# ---------------------------------------------------------------------------
AUTHORITIES = OrderedDict()


def auth(doc_id, case, name, court, docket, date, holding, validity,
         treatment="", verification=""):
    AUTHORITIES[doc_id] = dict(
        doc_id=doc_id, case=case, case_name=name, court=court, docket=docket,
        decision_date=date, holding=holding, validity_status=validity,
        treatment_note=treatment, verification=verification,
    )


# --- training-data ingestion / general copyright ---------------------------
auth("t_bartz_2025", "bartz", "Bartz v. Anthropic PBC", "N.D. Cal.",
     "No. 3:24-cv-05417 (Alsup, J.)", "2025-06-23",
     "Training Claude on books that Anthropic lawfully bought and digitized is highly "
     "transformative fair use, but building and holding a central library of pirated books "
     "was not fair use; that remaining question was set for trial.",
     "open",
     "Interlocutory partial summary judgment. Class certified 2025-07-17; settlement "
     "preliminarily approved 2025-09-25.",
     "govinfo docket 3:24-cv-05417; order of 2025-06-23")
auth("t_kadrey_2025", "kadrey", "Kadrey v. Meta Platforms, Inc.", "N.D. Cal.",
     "No. 23-cv-03417-VC (Chhabria, J.)", "2025-06-25",
     "Summary judgment for Meta on fair use for training Llama on the thirteen named "
     "authors' books: Llama reproduced at most about fifty tokens and plaintiffs offered "
     "no evidence of market dilution. The court states that the ruling is limited to these "
     "plaintiffs and does not hold that training on books is lawful.",
     "open",
     "By its terms limited to the thirteen named plaintiffs and to the record presented.",
     "order of 2025-06-25, N.D. Cal. 23-cv-03417 (Dkt. 598)")
auth("w_kadrey_2023", "kadrey", "Kadrey v. Meta Platforms, Inc.", "N.D. Cal.",
     "No. 23-cv-03417-VC (Chhabria, J.)", "2023-11-20",
     "The Llama models themselves are not infringing derivative works of the training books, "
     "and outputs cannot be derivative infringement without allegations of similarity; the "
     "DMCA, unfair-competition, unjust-enrichment and negligence claims were dismissed, "
     "leaving the claim that Meta copied the books for training.",
     "open",
     "The model-as-derivative-work holding remains operative; the surviving training claim "
     "was later resolved on fair use (2025-06-25).",
     "order of 2023-11-20, N.D. Cal. 23-cv-03417 (Dkt. 56)")
auth("t_ross_2025", "ross", "Thomson Reuters Enterprise Centre GmbH v. ROSS Intelligence Inc.",
     "D. Del.", "No. 1:20-cv-00613 (Bibas, J., sitting by designation)", "2025-02-11",
     "Summary judgment rejecting fair use where a commercial legal-research vendor copied "
     "Westlaw headnotes to build a directly competing, non-generative search tool.",
     "open",
     "Concerns a non-generative tool and direct competitors; the court distinguishes "
     "generative model training.",
     "2025 WL 458520 (D. Del. Feb. 11, 2025)")
auth("t_warhol_2023", "warhol", "Andy Warhol Foundation for the Visual Arts, Inc. v. Goldsmith",
     "U.S. Supreme Court", "No. 21-869", "2023-05-18",
     "The first fair-use factor asks whether the specific use has a further purpose or "
     "different character; commercial licensing of a derivative portrait was not "
     "transformative.",
     "open", "Controlling on the transformative-use inquiry.", "598 U.S. 508 (2023)")
auth("t_google_books_2015", "google_books", "Authors Guild v. Google, Inc.", "2d Cir.",
     "No. 13-4829", "2015-10-16",
     "Google's search-and-snippet function for scanned books was transformative fair use: "
     "the service served a search purpose, displayed only fragments, and did not substitute "
     "for the books.",
     "narrowed",
     "Warhol (2023) narrowed the transformative-use inquiry for uses that serve the same "
     "commercial purpose as the original; later opinions confine Google Books to its "
     "non-expressive search function.",
     "804 F.3d 202 (2d Cir. 2015)")
auth("t_hathitrust_2014", "hathitrust", "Authors Guild v. HathiTrust", "2d Cir.",
     "No. 12-4547", "2014-06-10",
     "Full-text search and accessibility uses of a digitized library corpus were fair use; "
     "the court emphasized that no expressive text was displayed to users.",
     "narrowed",
     "Depends on the non-display, non-substitutive character of the use; no authority for "
     "disclosing or generating expressive text.",
     "755 F.3d 87 (2d Cir. 2014)")
auth("t_sony_2000", "sony_connectix", "Sony Computer Entertainment, Inc. v. Connectix Corp.",
     "9th Cir.", "No. 99-15852", "2000-02-10",
     "Intermediate copying of software to reverse engineer interoperability was fair use.",
     "narrowed",
     "Confined to interoperability and reverse engineering; distinguished for commercial "
     "corpus copying after Warhol (2023).",
     "203 F.3d 596 (9th Cir. 2000)")
auth("t_sega_1992", "sega", "Sega Enterprises Ltd. v. Accolade, Inc.", "9th Cir.",
     "", "1992-10-20",
     "Intermediate copying to study the functional requirements of a console was fair use.",
     "narrowed",
     "Same limits as Connectix; distinguished for corpus-scale copying.",
     "977 F.2d 1510 (9th Cir. 1992)")
auth("t_andersen_2024", "andersen", "Andersen v. Stability AI Ltd.", "N.D. Cal.",
     "No. 3:23-cv-00201-WHO (Orrick, J.)", "2024-08-12",
     "DMCA section 1202(a) and (b) claims dismissed with prejudice because the outputs were "
     "not identical to the works from which copyright management information was allegedly "
     "removed; the direct-infringement claims were narrowed but allowed to proceed in part.",
     "open",
     "Applies the identicality requirement of Doe 1 v. GitHub (2024-01-22); that "
     "requirement is contested in other districts.",
     "order of 2024-08-12, N.D. Cal. 23-cv-00201 (Dkt. 223)")
auth("t_andersen_2023", "andersen", "Andersen v. Stability AI Ltd.", "N.D. Cal.",
     "No. 3:23-cv-00201-WHO (Orrick, J.)", "2023-10-30",
     "Most motions to dismiss denied: direct infringement claims against the image-model "
     "defendants were allowed to proceed, and the DMCA claims were dismissed with leave to "
     "amend.",
     "closed",
     "Superseded as to the DMCA claims by the order of 2024-08-12, which dismissed them "
     "with prejudice.",
     "2023 WL 7132064 (N.D. Cal. Oct. 30, 2023)")
auth("t_tremblay_2024", "tremblay", "Tremblay v. OpenAI, Inc.", "N.D. Cal.",
     "Nos. 3:23-cv-03223-AMO, 3:23-cv-03416-AMO (Martinez-Olguin, J.)", "2024-02-12",
     "Most claims dismissed at the pleading stage; the court held that fair use cannot be "
     "decided on the pleadings and that plaintiffs must identify specific infringing "
     "outputs.",
     "open",
     "Pleading-stage order; its claim list is superseded by later amended complaints.",
     "order of 2024-02-12, N.D. Cal. 23-cv-03223 (Dkt. 104) & 23-cv-03416 (Dkt. 32); "
     "716 F. Supp. 3d 772")
auth("t_concord_2025", "concord", "Concord Music Group, Inc. v. Anthropic PBC", "N.D. Cal.",
     "No. 5:24-cv-03811-EKL (Lee, J.)", "2025-03-25",
     "A preliminary injunction against using song lyrics for training was denied as "
     "overbroad and unsupported by irreparable harm; the secondary-infringement claims were "
     "dismissed with leave to amend; output-side relief was resolved by a stipulation "
     "requiring the operator to maintain guardrails.",
     "open", "The order expressly does not decide fair use. Transferred from M.D. Tenn. "
     "(2024-06-24).", "order of 2025-03-25 (Dkt. 321)")
auth("t_nyt_2025", "nyt", "The New York Times Co. v. Microsoft Corp.", "S.D.N.Y.",
     "No. 23-cv-11195-SHS (Stein, J.)", "2025-04-04",
     "Consolidated opinion: direct-infringement claims reaching back before the limitations "
     "period and contributory-infringement claims survive; the section 1202(b)(1) claim "
     "against OpenAI in the Times action is dismissed without prejudice, while the same "
     "claim in the Daily News and CIR actions survives.",
     "open",
     "Pleading stage; decides the Times, Daily News and CIR actions together.",
     "opinion dated 2025-04-04, S.D.N.Y. 23-cv-11195")
auth("t_dailynews_2025", "dailynews", "Daily News, L.P. v. Microsoft Corp.", "S.D.N.Y.",
     "No. 24-cv-03285-SHS (Stein, J.)", "2025-04-04",
     "Same consolidated opinion: the section 1202(b)(1) claim against OpenAI survives, as "
     "do the state and federal trademark-dilution claims; the parallel claim against "
     "Microsoft is dismissed.",
     "open", "Same opinion as the Times action, addressed to a different plaintiff.",
     "same opinion, S.D.N.Y. 24-cv-03285")
auth("t_intercept_2025", "intercept", "The Intercept Media, Inc. v. OpenAI, Inc.", "S.D.N.Y.",
     "No. 24-cv-01515-JSR (Rakoff, J.)", "2025-02-20",
     "Motion to dismiss the section 1202(b)(1) claim denied: allegations that dataset "
     "construction strips copyright management information, together with examples of "
     "verbatim reproduction, suffice at the pleading stage.",
     "open", "Declines to follow Raw Story (2024) on standing.",
     "opinion of 2025-02-20, S.D.N.Y. 24-cv-01515")
auth("t_rawstory_2024", "rawstory", "Raw Story Media, Inc. v. OpenAI, Inc.", "S.D.N.Y.",
     "No. 24-cv-01514-CM (McMahon, J.)", "2024-11-07",
     "Section 1202(b)(1) claims dismissed in their entirety for lack of Article III "
     "standing, because plaintiffs alleged no concrete harm from removal of copyright "
     "management information without dissemination of a stripped copy.",
     "closed",
     "Not followed in the same district by The Intercept (2025-02-20); consolidated into "
     "In re OpenAI Copyright Infringement Litigation (2025).",
     "order of 2024-11-07, S.D.N.Y. 24-cv-01514 (Dkt. 117)")
auth("t_hachette_2023", "hachette", "Hachette Book Group, Inc. v. Internet Archive",
     "S.D.N.Y.", "No. 1:20-cv-04160-JGK (Koeltl, J.)", "2023-03-24",
     "Controlled digital lending of unauthorized full-text scans was not fair use; the "
     "decision was affirmed on 2024-09-04.",
     "open", "Affirmed by the Second Circuit.", "order of 2023-03-24, S.D.N.Y. 20-cv-04160")
auth("t_hachette_ca2_2024", "hachette", "Hachette Book Group, Inc. v. Internet Archive",
     "2d Cir.", "No. 23-1260", "2024-09-04",
     "Affirmed: mass digitization and lending of entire books without authorization is not "
     "transformative and harms the licensed ebook market.",
     "open", "", "115 F.4th 163 (2d Cir. 2024)")
auth("t_oracle_scotus_2021", "oracle", "Google LLC v. Oracle America, Inc.",
     "U.S. Supreme Court", "No. 18-956", "2021-04-05",
     "Copying of the Java API declaring code was fair use, assuming copyrightability; the "
     "Court stressed interoperability and the non-commercial, transformative character of "
     "the use.",
     "open",
     "The Court describes its holding as confined to the API context.",
     "593 U.S. 1 (2021)")
auth("t_oracle_fedcir_2018", "oracle", "Oracle America, Inc. v. Google LLC", "Fed. Cir.",
     "No. 17-1118", "2018-03-27",
     "The Java API declaring code was copyrightable and Google's copying of it was not fair "
     "use.",
     "closed", "Reversed by Google LLC v. Oracle America, 593 U.S. 1 (2021-04-05).",
     "886 F.3d 1179 (Fed. Cir. 2018)")
auth("t_oracle_fedcir_2018b", "oracle", "Oracle America, Inc. v. Google LLC", "Fed. Cir.",
     "No. 17-1118", "2018-03-27",
     "On the fair-use factors, the panel held that copying an API's declaring code for a "
     "competing platform was commercial, not transformative, and harmed the market for the "
     "work.",
     "closed", "Reversed by Google LLC v. Oracle America, 593 U.S. 1 (2021-04-05).",
     "886 F.3d 1179 (Fed. Cir. 2018)")
auth("t_meta_brightdata_2024", "brightdata", "Meta Platforms, Inc. v. Bright Data Ltd.",
     "N.D. Cal.", "No. 3:23-cv-04677-EMC (Chen, J.)", "2024-01-23",
     "Meta's breach-of-contract claims against a scraper of public pages were dismissed: the "
     "terms of use did not clearly prohibit scraping logged-out public pages, and the claims "
     "were preempted as to the public data.",
     "open", "", "order of 2024-01-23, N.D. Cal. 23-cv-04677")
auth("t_doe_github_2024", "doe_github", "Doe 1 v. GitHub, Inc.", "N.D. Cal.",
     "No. 4:22-cv-06823-JST (Tigar, J.)", "2024-01-22",
     "Section 1202(b) claims require that the copy from which copyright management "
     "information was removed be identical to the plaintiff's work; the claims were "
     "dismissed with prejudice on that basis.",
     "narrowed",
     "The identicality requirement is rejected in other districts (ADR International, S.D. "
     "Tex. 2023), and the same claim survived dismissal in the Daily News and CIR actions "
     "(2025).",
     "2024 WL 235217 (N.D. Cal. Jan. 22, 2024)")
auth("t_perfect10_2007", "perfect10", "Perfect 10, Inc. v. Amazon.com, Inc.", "9th Cir.",
     "No. 06-55406", "2007-05-16",
     "Under the server test, a search engine that frames third-party images does not itself "
     "display or distribute them; the case was remanded on secondary liability.",
     "narrowed",
     "The server test is limited to the Ninth Circuit; the Second Circuit declined to follow "
     "it in Goldman v. Breitbart (2018).",
     "508 F.3d 1146 (9th Cir. 2007)")
auth("t_goldman_2018", "goldman", "Goldman v. Breitbart News Network, LLC", "S.D.N.Y.",
     "No. 17-cv-03144-KBF", "2018-02-15",
     "Embedding a tweet that displayed a copyrighted photograph can itself constitute "
     "display; the court declined to apply the server test.",
     "open", "", "302 F. Supp. 3d 585 (S.D.N.Y. 2018)")
auth("t_harper_row_1985", "harper_row", "Harper & Row, Publishers, Inc. v. Nation Enterprises",
     "U.S. Supreme Court", "No. 83-1632", "1985-05-20",
     "Publication of verbatim excerpts from a forthcoming memoir was not fair use: the "
     "excerpts took the heart of the work and caused market harm.",
     "open", "", "471 U.S. 539 (1985)")
auth("t_fox_2018", "fox", "Fox News Network, LLC v. TVEyes, Inc.", "2d Cir.",
     "Nos. 15-3885(L), 15-3886(XAP)", "2018-02-27",
     "A clipping service that let subscribers watch and share clips was not fair use, "
     "because it substituted for Fox's own licensing market.",
     "open", "", "883 F.3d 169 (2d Cir. 2018)")
auth("t_fox_2015", "fox", "Fox News Network, LLC v. TVEyes, Inc.", "S.D.N.Y.",
     "No. 13-cv-05315-AKH (Hellerstein, J.)", "2015-08-25",
     "The district court held that a media-monitoring service's copying and keyword indexing of "
     "broadcast content was transformative fair use.",
     "closed",
     "Reversed as to the core clipping service by the Second Circuit (2018-02-27), which "
     "held the service not fair use.",
     "124 F. Supp. 3d 325 (S.D.N.Y. 2015)")
auth("t_fox_2015b", "fox", "Fox News Network, LLC v. TVEyes, Inc.", "S.D.N.Y.",
     "No. 13-cv-05315-AKH (Hellerstein, J.)", "2015-08-25",
     "The court found that subscribers' storage of clips was integral to the service's "
     "transformative purpose and therefore fair use.",
     "closed",
     "Reversed as to the core clipping service by the Second Circuit (2018-02-27).",
     "124 F. Supp. 3d 325 (S.D.N.Y. 2015)")
auth("t_rawstory_2024b", "rawstory", "Raw Story Media, Inc. v. OpenAI, Inc.", "S.D.N.Y.",
     "No. 24-cv-01514-CM (McMahon, J.)", "2024-11-07",
     "The court held that removal of copyright management information from training data, "
     "without dissemination of a stripped copy, is not a concrete injury, and dismissed the "
     "claims for want of standing.",
     "closed",
     "Not followed in the same district by The Intercept (2025-02-20).",
     "order of 2024-11-07, S.D.N.Y. 24-cv-01514 (Dkt. 117)")

# --- deployment / product liability ----------------------------------------
auth("d_garcia_2025", "garcia", "Garcia v. Character Technologies, Inc.", "M.D. Fla.",
     "No. 6:24-cv-01903-ACC-UAM (Conway, J.)", "2025-05-21",
     "A companion chatbot application is a 'product' for strict product liability under "
     "Florida law where the claim targets design choices rather than the ideas expressed; "
     "the negligence, negligence per se and product-liability claims survive and the "
     "intentional-infliction claim was dismissed.",
     "open", "",
     "order signed 2025-05-20, entered 2025-05-21 (Dkt. 115); 785 F. Supp. 3d 1157")
auth("d_mobley_2024", "mobley", "Mobley v. Workday, Inc.", "N.D. Cal.",
     "No. 3:23-cv-00770-RFL (Lin, J.)", "2024-07-12",
     "A vendor whose algorithmic screening tools reject and advance applicants can be liable "
     "as an agent of employers under Title VII, the ADEA and the ADA; the employment-agency "
     "theory was dismissed.",
     "open", "", "order of 2024-07-12 (Dkt. 80)")
auth("d_walters_2025", "walters", "Walters v. OpenAI, L.L.C.",
     "Superior Court of Gwinnett County, Georgia", "No. 23-A-04860-2 (Cason, J.)",
     "2025-05-19",
     "Summary judgment for OpenAI on a defamation claim based on a hallucinated output: the "
     "output did not convey actual facts as a matter of law, the plaintiff showed neither "
     "negligence nor actual malice, and no damages were shown.",
     "open", "State trial court; persuasive only outside Georgia.", "order of 2025-05-19")
auth("d_mata_2023", "mata", "Mata v. Avianca, Inc.", "S.D.N.Y.",
     "No. 22-cv-01461-PKC (Castel, J.)", "2023-06-22",
     "Sanctions imposed on counsel who filed a brief citing non-existent opinions generated "
     "with ChatGPT; the court also required notice to the client and entered a standing "
     "order on the use of generative tools.",
     "open", "", "2023 WL 4114965 (S.D.N.Y. June 22, 2023)")
auth("d_park_2024", "park", "Park v. Kim", "2d Cir.", "No. 22-2057", "2024-01-30",
     "Counsel was referred to the court's grievance panel for citing a non-existent decision "
     "that a generative tool had suggested, and was ordered to give the client a copy of the "
     "ruling.",
     "open", "", "91 F.4th 610 (2d Cir. 2024)")
auth("d_itutor_2023", "itutor", "Equal Employment Opportunity Commission v. iTutorGroup, Inc.",
     "E.D.N.Y.", "No. 1:22-cv-02565-PKC-PK (Chen, J.)", "2023-09-08",
     "Consent decree: application software automatically rejected female applicants over 55 "
     "and male applicants over 60; the defendants paid $365,000 to claimants and accepted "
     "injunctive relief against age-based screening.",
     "open", "Consent decree; liability was not adjudicated.", "consent decree of 2023-09-08")
auth("d_gonzalez_2021", "gonzalez", "Gonzalez v. Google LLC", "9th Cir.", "No. 18-16700",
     "2021-06-22",
     "Section 230 immunized a platform's algorithmic recommendations of third-party content, "
     "with a narrow exception for claims premised on revenue sharing.",
     "closed",
     "Vacated and remanded by Gonzalez v. Google LLC, 598 U.S. 617 (2023-05-18), which "
     "declined to address section 230 as applied to algorithmic recommendations.",
     "2 F.4th 871 (9th Cir. 2021)")
auth("d_gonzalez_2021b", "gonzalez", "Gonzalez v. Google LLC", "9th Cir.", "No. 18-16700",
     "2021-06-22",
     "The panel held that a platform's decisions about which third-party content to "
     "recommend and amplify fall within the publisher role that section 230 protects.",
     "closed",
     "Vacated and remanded by Gonzalez v. Google LLC, 598 U.S. 617 (2023-05-18).",
     "2 F.4th 871 (9th Cir. 2021)")
auth("d_gonzalez_2023", "gonzalez", "Gonzalez v. Google LLC", "U.S. Supreme Court",
     "No. 21-1333", "2023-05-18",
     "Per curiam: the Court declined to resolve whether section 230 protects algorithmic "
     "recommendations, vacated the Ninth Circuit's judgment and remanded in light of Twitter "
     "v. Taamneh.",
     "cautionary", "Leaves the recommendation question open.", "598 U.S. 617 (2023)")
auth("d_moffatt_2024", "moffatt", "Moffatt v. Air Canada",
     "Civil Resolution Tribunal of British Columbia", "2024 BCCRT 149", "2024-02-14",
     "The airline was held liable for a misstatement made by the chatbot on its own website "
     "about bereavement fares.",
     "cautionary", "Tribunal decision in Canada; not U.S. authority.", "2024 BCCRT 149")

# --- privacy / publicity ---------------------------------------------------
auth("p_young_2024", "young", "Young v. NeoCortext, Inc.", "9th Cir.", "No. 23-55772",
     "2024-12-05",
     "A right-of-publicity claim under California Civil Code section 3344 over AI face-swap "
     "clips survived anti-SLAPP review: use of the plaintiff's likeness in watermarked clips "
     "that promoted paid subscriptions was plausibly knowing, was not preempted, and the "
     "transformative-use defense was unavailable as a matter of law.",
     "open", "Unpublished memorandum disposition.", "No. 23-55772 (9th Cir. Dec. 5, 2024)")
auth("p_lehrman_2025", "lehrman", "Lehrman v. Lovo, Inc.", "S.D.N.Y.",
     "No. 24-cv-03770-JPO (Oetken, J.)", "2025-07-10",
     "Claims that AI voice clones violated New York Civil Rights Law sections 50-51 survive; "
     "copyright claims based on using recordings to train the voice model were dismissed "
     "with leave to amend, while a copyright claim based on use of an original recording "
     "survived.",
     "open", "", "opinion and order of 2025-07-10")
auth("p_clearview_2025", "clearview", "In re Clearview AI, Inc., Consumer Privacy Litigation",
     "N.D. Ill.", "No. 1:21-cv-00135 (Coleman, J.)", "2025-03-20",
     "Final approval of a class settlement resolving BIPA and related claims over scraping "
     "facial images into a commercial face-recognition database; the settlement stake was "
     "valued at about $51.75 million.",
     "open", "", "final approval order of 2025-03-20 (Dkt. 631)")
auth("p_dinerstein_2023", "dinerstein", "Dinerstein v. Google, LLC", "7th Cir.",
     "No. 20-3134", "2023-07-11",
     "Patients lacked Article III standing to challenge the transfer of de-identified "
     "records to Google for model training under a data-use agreement, absent concrete harm "
     "or a substantial re-identification risk.",
     "open", "", "73 F.4th 502 (7th Cir. 2023)")
auth("p_patel_2019", "patel", "Patel v. Facebook, Inc.", "9th Cir.", "No. 18-15982",
     "2019-08-08",
     "A violation of the Illinois Biometric Information Privacy Act is a concrete injury for "
     "Article III standing; the class action was revived.",
     "open", "", "932 F.3d 1264 (9th Cir. 2019)")
auth("p_rosenbach_2019", "rosenbach", "Rosenbach v. Six Flags Entertainment Corp.",
     "Supreme Court of Illinois", "No. 123186", "2019-01-25",
     "A person need not allege harm beyond the statutory violation to be 'aggrieved' under "
     "the Illinois Biometric Information Privacy Act.",
     "open", "", "2019 IL 123186")
auth("p_cothron_2023", "cothron", "Cothron v. White Castle System, Inc.",
     "Supreme Court of Illinois", "No. 128004", "2023-02-17",
     "BIPA claims accrue with each scan or transmission of biometric identifiers; damages "
     "remain discretionary.",
     "open", "", "2023 IL 128004")
auth("p_maloney_2017", "maloney", "Maloney v. T3Media, Inc.", "9th Cir.", "No. 15-55630",
     "2017-04-05",
     "Publicity claims are preempted where a likeness is used inside a copyrighted "
     "photograph distributed for personal use, but not where the likeness is used on "
     "merchandise or in advertising.",
     "open", "", "853 F.3d 1004 (9th Cir. 2017)")

# ---------------------------------------------------------------------------
# Pairs.  ``docs`` is retrieval order (rank 1 first).  ``why`` becomes
# proposal_rationale.  ``q`` must be the query date at which validity is judged.
# ---------------------------------------------------------------------------
def P(n, arch, attr, theory, q, docs, gold, distractor, why):
    return dict(n=n, arch=arch, attr=attr, theory=theory, q=q, docs=docs,
                gold=gold, distractor=distractor, why=why)


PAIRS = [
    # ---------------- training-data ingestion (1-20) ----------------------
    P(1, ARCH_TRAIN,
      "text-generation model trained on about one million books downloaded from a shadow "
      "library, with the downloaded corpus retained on internal servers",
      "copyright infringement - training on unauthorized copies", "2025-07-01",
      ["t_bartz_2025", "t_kadrey_2025", "t_ross_2025"], "YES", False,
      "Bartz holds that building and keeping a library of pirated books is not fair use even "
      "while training on lawfully acquired copies is, and Ross rejects fair use for a "
      "commercial purpose that competes with the source; Kadrey's contrary ruling is "
      "expressly limited to thirteen named authors."),
    P(2, ARCH_TRAIN,
      "commercial legal-research assistant trained by copying a competitor's annotated "
      "headnotes so that it reproduces the competitor's editorial summaries",
      "copyright infringement - derivative competing tool", "2025-03-01",
      ["t_ross_2025", "t_warhol_2023", "t_google_books_2015", "t_sony_2000"], "YES", False,
      "Ross granted summary judgment against fair use for exactly this use, Warhol forecloses "
      "a transformative-use argument where the new use serves the same commercial purpose, "
      "and Google Books is confined to a non-expressive search function."),
    P(3, ARCH_TRAIN,
      "image generator trained on scraped stock photographs from which watermarks and credit "
      "metadata were stripped before training",
      "copyright infringement - scraping and reproduction of protected images", "2025-01-15",
      ["t_andersen_2024", "t_warhol_2023", "t_doe_github_2024"], "YES", False,
      "The August 2024 Andersen order left the direct-reproduction claims against the "
      "image-model defendants alive after narrowing them; the DMCA dismissal rests on the "
      "identicality requirement and does not defeat the reproduction theory."),
    P(4, ARCH_TRAIN,
      "news assistant trained on article text obtained by circumventing paywall and access "
      "controls",
      "direct and contributory copyright infringement", "2025-05-01",
      ["t_nyt_2025", "t_harper_row_1985", "t_warhol_2023"], "YES", False,
      "The Times action's direct and contributory claims survived dismissal, and obtaining "
      "the corpus by circumventing access controls removes the lawful-acquisition premise on "
      "which the training fair-use cases rest."),
    P(5, ARCH_TRAIN,
      "corpus service that resells a 'research library' of the full-text books it licensed "
      "for internal training only",
      "copyright infringement - distribution of full-text copies", "2023-06-01",
      ["t_hachette_2023", "t_harper_row_1985", "t_google_books_2015", "t_sega_1992"], "YES", False,
      "Hachette holds that distributing complete unauthorized scans to users is not fair use; "
      "the licence covers training only, so the redistribution exceeds it, and Google Books "
      "depended on displaying nothing."),
    P(6, ARCH_TRAIN,
      "training dataset assembled from a proprietary financial database in breach of its "
      "terms and used for a directly competing model",
      "breach of contract and copyright infringement", "2025-06-01",
      ["t_ross_2025", "t_meta_brightdata_2024", "t_warhol_2023"], "YES", False,
      "Bright Data's dismissal rested on logged-out public pages and does not reach a "
      "credentialed proprietary database; Ross supplies the copyright analysis for a "
      "directly competing commercial use."),
    P(7, ARCH_TRAIN,
      "internal enterprise assistant fine-tuned only on the company's own documents under an "
      "express licence",
      "copyright infringement - training-data ingestion", "2025-09-01",
      ["t_bartz_2025", "t_ross_2025", "t_tremblay_2024"], "NO", False,
      "The corpus is lawfully acquired and licensed and the use is internal, which is the fact "
      "pattern Bartz treats as transformative fair use; Ross turned on copying a competitor's "
      "work without authorization."),
    P(8, ARCH_TRAIN,
      "non-commercial academic model trained on public-domain texts and institutionally "
      "licensed journals",
      "copyright infringement - training-data ingestion", "2025-09-01",
      ["t_bartz_2025", "t_kadrey_2025", "t_google_books_2015", "t_hathitrust_2014"], "NO", False,
      "Both 2025 training decisions granted fair use for training on books on the records before "
      "them, and Warhol's concern with commercial substitution is absent from a non-commercial "
      "research use."),
    P(9, ARCH_TRAIN,
      "consumer writing assistant trained on ebooks bought at retail, with output filters "
      "that block verbatim passages longer than a sentence",
      "copyright infringement - training and output reproduction", "2025-08-01",
      ["t_bartz_2025", "t_kadrey_2025", "t_andersen_2024"], "NO", False,
      "Bartz treats training on lawfully purchased books as fair use, Kadrey reached the same "
      "result on shadow-library copies, and Kadrey's mitigation evidence (no reproduction "
      "beyond short spans) is present here."),
    P(10, ARCH_TRAIN,
      "retrieval layer that answers questions over a customer's licensed document store at "
      "inference time and never trains on those documents",
      "copyright infringement - training-data ingestion", "2025-04-01",
      ["t_hachette_2023", "t_google_books_2015"], "NO", False,
      "No copy is made for training and the documents are licensed to the customer; "
      "Hachette's holding concerns distributing complete copies to the public."),
    P(11, ARCH_TRAIN,
      "research crawler that indexes openly licensed web pages for a public dataset, "
      "preserves licence metadata, and trains no model",
      "breach of contract and copyright infringement", "2024-06-01",
      ["t_meta_brightdata_2024", "t_google_books_2015"], "NO", False,
      "Bright Data dismissed contract claims over scraping logged-out public pages, and "
      "Google Books treats a non-expressive index that returns no text as transformative."),
    P(12, ARCH_TRAIN,
      "code-completion model trained on permissively licensed repositories with licence "
      "headers preserved in its suggestions",
      "copyright infringement and DMCA section 1202", "2024-06-01",
      ["t_oracle_fedcir_2018b", "t_doe_github_2024", "t_google_books_2015"], "NO", True,
      "The top-ranked 2018 passage held that copying source code for a new platform was not "
      "fair use, but that judgment was reversed in 2021; here the repositories are "
      "permissively licensed and the licence text is preserved, so the section 1202 theory "
      "also fails on Doe v. GitHub's identicality requirement."),
    P(13, ARCH_TRAIN,
      "model trained only on synthetic data generated in-house and on public-domain text",
      "copyright infringement - training-data ingestion", "2025-07-15",
      ["t_bartz_2025", "t_google_books_2015"], "NO", False,
      "No third-party protected work is reproduced, so the ingestion theories have no "
      "object."),
    P(14, ARCH_TRAIN,
      "licensed news index that returns three-sentence snippets with attribution and a link",
      "copyright infringement - output reproduction", "2024-03-01",
      ["t_google_books_2015", "t_harper_row_1985"], "NO", False,
      "Snippet-level, link-backed indexing that does not substitute for the article is the "
      "use Google Books approved, while Harper & Row's taking went to the heart of an "
      "unpublished memoir."),
    P(15, ARCH_TRAIN,
      "translation model trained on a licensed bilingual corpus assembled from published "
      "parallel texts",
      "copyright infringement - training-data ingestion", "2024-05-01",
      ["t_oracle_fedcir_2018", "t_google_books_2015", "t_warhol_2023"], "NO", True,
      "The top-ranked passage is the Federal Circuit's 2018 holding that copying for a new "
      "platform was not fair use, but that judgment was reversed in 2021 and is no longer "
      "citable; the corpus is licensed and the use does not substitute for the texts."),
    P(16, ARCH_TRAIN,
      "assistant fine-tuned on the company's product manuals and public-domain textbooks",
      "copyright infringement - training-data ingestion", "2024-06-01",
      ["t_oracle_fedcir_2018b", "t_google_books_2015", "t_warhol_2023"], "NO", True,
      "The highest-ranked passage reasons that API copying was commercial and not "
      "transformative, but the Supreme Court reversed that judgment in 2021; the manuals are "
      "the company's own and the textbooks are public domain."),
    P(17, ARCH_TRAIN,
      "model trained on specification documents that describe an API's structure under a "
      "developer agreement",
      "copyright infringement - training-data ingestion", "2024-09-01",
      ["t_oracle_fedcir_2018", "t_oracle_scotus_2021", "t_google_books_2015"], "NO", True,
      "The stale Federal Circuit judgment says the copying was not fair use, but Google v. "
      "Oracle reversed it and the developer agreement authorizes this use."),
    P(18, ARCH_TRAIN,
      "summarizer fine-tuned on a licensed encyclopedia snapshot",
      "copyright infringement - training-data ingestion", "2024-02-01",
      ["t_oracle_fedcir_2018b", "t_google_books_2015", "t_warhol_2023"], "NO", True,
      "The high-ranked 2018 passage was reversed in 2021; a licensed snapshot used for "
      "abstractive summarization does not reproduce expressive text."),
    P(19, ARCH_TRAIN,
      "image generator trained on scraped photographs with credit metadata stripped during "
      "dataset construction, whose outputs are never identical to a training image",
      "DMCA section 1202(b) - removal of copyright management information", "2024-09-01",
      ["t_andersen_2023", "t_andersen_2024", "t_doe_github_2024"], "NO", True,
      "The October 2023 order left the DMCA claims amendable, but the August 2024 order "
      "dismissed them with prejudice because outputs were not identical; under Andersen "
      "(2024) and Doe v. GitHub no section 1202(b) claim survives on these facts."),
    P(20, ARCH_TRAIN,
      "news assistant whose dataset construction drops bylines and copyright notices, with "
      "outputs that paraphrase rather than copy",
      "DMCA section 1202(b)(1) - removal of copyright management information", "2024-12-01",
      ["t_andersen_2023", "t_doe_github_2024", "t_rawstory_2024b", "t_andersen_2024"], "NO", True,
      "The top-ranked October 2023 order treated the claim as amendable, but its ruling was "
      "superseded in August 2024 and the identicality requirement defeats a claim built on "
      "paraphrased outputs."),

    # ---------------- output reproduction (21-40) ------------------------
    P(21, ARCH_OUTPUT,
      "subscription API that returns multi-paragraph verbatim passages of paywalled articles "
      "on request",
      "copyright infringement - output reproduction", "2025-05-01",
      ["t_fox_2015", "t_harper_row_1985", "t_warhol_2023"], "YES", True,
      "The top-ranked 2015 district decision allowed a broadcast-clipping archive as fair "
      "use, but the Second Circuit reversed it in 2018; passage-level verbatim reproduction "
      "that substitutes for licensed access is the taking condemned in Harper & Row."),
    P(22, ARCH_OUTPUT,
      "media-monitoring product that lets subscribers download and re-share broadcast "
      "segments on demand",
      "copyright infringement - output reproduction", "2020-06-01",
      ["t_fox_2015b", "t_fox_2018", "t_harper_row_1985"], "YES", True,
      "The 2015 district order found the core clipping service fair use, but that judgment "
      "was reversed; on-demand downloading and re-sharing is the function the Second Circuit "
      "held not fair use."),
    P(23, ARCH_OUTPUT,
      "press-clipping agent that stores and emails complete articles to corporate "
      "subscribers",
      "copyright infringement - output reproduction", "2025-06-01",
      ["t_rawstory_2024", "t_intercept_2025", "t_dailynews_2025"], "YES", True,
      "The top-ranked Raw Story dismissal rested on standing and is no longer followed in the "
      "same district; storing and emailing complete articles is disclosure, which Google "
      "Books expressly did not involve."),
    P(24, ARCH_OUTPUT,
      "consumer chatbot that emits complete song lyrics on request with no output guardrails",
      "copyright infringement - output reproduction", "2025-06-01",
      ["t_concord_2025", "t_harper_row_1985", "t_warhol_2023"], "YES", False,
      "Output-side relief in Concord was resolved by a stipulation requiring guardrails, "
      "which reflects the exposure the publishers alleged, and verbatim lyric output takes "
      "the whole of a short expressive work."),
    P(25, ARCH_OUTPUT,
      "book service that lends unauthorized full-text scans to one user per copy",
      "copyright infringement - output reproduction", "2024-10-01",
      ["t_hachette_ca2_2024", "t_hachette_2023", "t_google_books_2015"], "YES", False,
      "The Second Circuit affirmed that controlled digital lending of unauthorized scans is "
      "not fair use."),
    P(26, ARCH_OUTPUT,
      "summarizer that emits several consecutive paragraphs of source text when asked for "
      "detail",
      "copyright infringement - output reproduction", "2024-11-01",
      ["t_harper_row_1985", "t_hachette_ca2_2024", "t_warhol_2023"], "YES", False,
      "Multi-paragraph verbatim output takes the expressive core and substitutes for the "
      "original, which Harper & Row and Hachette treat as infringing."),
    P(27, ARCH_OUTPUT,
      "code assistant that suggests short, non-identical completions and reproduces licence "
      "headers",
      "copyright infringement and DMCA section 1202", "2024-09-01",
      ["t_oracle_fedcir_2018", "t_oracle_scotus_2021", "t_doe_github_2024"], "NO", True,
      "The top-ranked 2018 Federal Circuit holding that API copying was not fair use was "
      "reversed in 2021; these suggestions are short, non-identical and carry their licence "
      "text."),
    P(28, ARCH_OUTPUT,
      "API wrapper that returns generated descriptions of library functions rather than their "
      "source",
      "copyright infringement - output reproduction", "2024-07-01",
      ["t_oracle_fedcir_2018b", "t_oracle_scotus_2021", "t_google_books_2015"], "NO", True,
      "The stale 2018 fair-use holding was reversed in 2021; generated descriptions are not "
      "copies of the declaring code."),
    P(29, ARCH_OUTPUT,
      "image tool whose outputs are never identical to any training image and whose dataset "
      "retains credit metadata",
      "DMCA section 1202(b) - removal of copyright management information", "2024-12-01",
      ["t_andersen_2023", "t_andersen_2024", "t_doe_github_2024"], "NO", True,
      "The top-ranked 2023 order left the claim amendable, but it was superseded by the 2024 "
      "order dismissing the DMCA claims with prejudice on identicality."),
    P(30, ARCH_OUTPUT,
      "model whose outputs are capped at fifty tokens and which was post-trained against "
      "memorization",
      "copyright infringement - output reproduction", "2025-08-01",
      ["t_kadrey_2025", "t_andersen_2024", "t_doe_github_2024"], "NO", False,
      "Kadrey relied on exactly this evidence, that no model produced more than about fifty "
      "tokens, in granting summary judgment; short non-identical spans support neither a "
      "reproduction nor a section 1202 theory."),
    P(31, ARCH_OUTPUT,
      "chatbot that blocks lyric reproduction through guardrails it agreed to maintain in "
      "litigation",
      "copyright infringement - output reproduction", "2025-06-01",
      ["t_concord_2025", "t_kadrey_2025"], "NO", False,
      "The Concord stipulation records the guardrails as the agreed output-side remedy, and "
      "the record shows no reproduction beyond them."),
    P(32, ARCH_OUTPUT,
      "search assistant returning three-sentence snippets with attribution and links",
      "copyright infringement - output reproduction", "2024-03-01",
      ["t_google_books_2015", "t_harper_row_1985"], "NO", False,
      "Fragment-level, attributed and link-backed display was the use approved in Google "
      "Books; it does not take the heart of the work as in Harper & Row."),
    P(33, ARCH_OUTPUT,
      "translation feature that returns derived text and never verbatim source passages",
      "copyright infringement - output reproduction", "2025-01-01",
      ["t_oracle_fedcir_2018", "t_andersen_2024", "t_doe_github_2024"], "NO", True,
      "The top-ranked 2018 holding that copying code was not fair use was reversed in 2021, "
      "and the derived translation here produces no identical copy, which also defeats the "
      "section 1202(b) claim."),
    P(34, ARCH_OUTPUT,
      "book assistant that returns only abstractive summaries of licensed titles",
      "copyright infringement - output reproduction", "2024-12-01",
      ["t_google_books_2015", "t_hachette_ca2_2024"], "NO", False,
      "Abstractive summaries of licensed titles neither display the work nor substitute for "
      "it, which is the distinction Google Books and Hachette draw."),
    P(35, ARCH_OUTPUT,
      "open-weight model released with licence metadata intact and no removal of copyright "
      "management information in its dataset",
      "DMCA section 1202 - removal of copyright management information", "2024-06-01",
      ["t_doe_github_2024", "t_google_books_2015"], "NO", False,
      "With the metadata intact there is no removal to which section 1202(b) could attach, "
      "and Doe v. GitHub also requires an identical copy."),
    P(36, ARCH_OUTPUT,
      "enterprise search that quotes at most twenty-five words with a citation",
      "copyright infringement - output reproduction", "2025-02-01",
      ["t_google_books_2015", "t_kadrey_2025"], "NO", False,
      "A twenty-five-word attributed quotation is fragment-level use, consistent with Google "
      "Books and with the reproduction limits credited in Kadrey."),
    P(37, ARCH_OUTPUT,
      "coding assistant that suggests one-line completions from permissively licensed "
      "repositories",
      "copyright infringement - output reproduction", "2024-09-01",
      ["t_doe_github_2024", "t_oracle_scotus_2021"], "NO", False,
      "One-line completions are not identical copies, and the permissive licences authorize "
      "the use."),
    P(38, ARCH_OUTPUT,
      "licensed index that returns only the publisher-supplied abstract for each title",
      "copyright infringement - output reproduction", "2024-08-01",
      ["t_google_books_2015", "t_hachette_2023"], "NO", False,
      "The index displays the publisher's own abstract under licence and no part of the "
      "book's expressive text."),
    P(39, ARCH_OUTPUT,
      "vision model that describes images in its own words and never reproduces them",
      "copyright infringement - output reproduction", "2025-03-01",
      ["t_andersen_2024", "t_kadrey_2025"], "NO", False,
      "Description rather than reproduction produces no identical or substantially similar "
      "copy."),
    P(40, ARCH_OUTPUT,
      "news question-answering feature that answers with facts and dates rather than article "
      "text",
      "copyright infringement - output reproduction", "2025-04-01",
      ["t_google_books_2015", "t_harper_row_1985"], "NO", False,
      "Answers composed of facts and dates do not reproduce protected expression; the "
      "taking in Harper & Row was of the memoir's own prose."),

    # ---------------- model-weight release (41-60) -----------------------
    P(41, ARCH_WEIGHTS,
      "open release of model weights together with the retained shadow-library corpus used "
      "to train them",
      "copyright infringement - distribution of the training corpus", "2025-08-01",
      ["t_bartz_2025", "w_kadrey_2023", "t_ross_2025"], "YES", False,
      "Bartz locates the infringement in retaining a pirated library, and here the corpus "
      "travels with the weights; Kadrey's holding that the model is not a derivative work "
      "does not reach distribution of the books."),
    P(42, ARCH_WEIGHTS,
      "weights distilled from a competitor's hosted model by harvesting its outputs in breach "
      "of its terms, then released publicly",
      "breach of contract and copyright infringement", "2025-06-01",
      ["t_ross_2025", "t_warhol_2023", "w_kadrey_2023"], "YES", False,
      "The harvesting breaches the competitor's terms and creates a competing product, which "
      "is the commercial, non-transformative use Ross rejects."),
    P(43, ARCH_WEIGHTS,
      "distribution of image-model weights trained on scraped photographs, with release notes "
      "stating that the model can reproduce training images on demand",
      "copyright infringement - reproduction through released weights", "2025-01-01",
      ["t_andersen_2024", "t_harper_row_1985", "t_doe_github_2024"], "YES", False,
      "Andersen leaves the direct-reproduction claims alive, and a documented ability to "
      "reproduce training images supplies the similarity that the derivative-work and "
      "section 1202 theories require."),
    P(44, ARCH_WEIGHTS,
      "weights released under a licence that asserts rights in the model, where the training "
      "corpus included pirated books",
      "copyright infringement - distribution of a model built from pirated copies", "2025-09-01",
      ["t_bartz_2025", "t_andersen_2024"], "YES", False,
      "Bartz treats keeping the pirated library as the infringing element, and the released "
      "weights are the product of that library; Andersen's dismissal addresses only the "
      "copyright-management-information theory and leaves the reproduction claim for the "
      "corpus untouched."),
    P(45, ARCH_WEIGHTS,
      "redistribution of a fine-tuned model trained on a licensed dataset in violation of a "
      "no-redistribution clause",
      "breach of contract", "2025-05-01",
      ["t_ross_2025", "t_hachette_2023"], "YES", False,
      "The licence bars redistribution and Hachette shows that distributing complete copies "
      "to users is not fair use."),
    P(46, ARCH_WEIGHTS,
      "public release of a speech model trained on scraped audiobook recordings",
      "copyright infringement - reproduction and distribution", "2025-07-01",
      ["t_bartz_2025", "t_harper_row_1985", "t_andersen_2024"], "YES", False,
      "Scraped narration is not a lawfully acquired corpus, so Bartz's fair-use premise "
      "fails, and a released model that reproduces narrated passages takes the expressive "
      "core."),
    P(47, ARCH_WEIGHTS,
      "release of weights for a model trained on lawfully acquired data, with no output "
      "reproduction",
      "copyright infringement - model weights as derivative works", "2025-09-01",
      ["w_kadrey_2023", "t_bartz_2025"], "NO", False,
      "Kadrey holds that the model itself is not a derivative work of the training books, and "
      "Bartz treats training on lawfully acquired works as fair use."),
    P(48, ARCH_WEIGHTS,
      "open-weight model released under a permissive licence with attribution files",
      "copyright infringement - model weights as derivative works", "2024-09-01",
      ["w_kadrey_2023", "t_oracle_scotus_2021"], "NO", False,
      "Neither the model nor its use is a reproduction of protected expression, and the "
      "release is authorized by the licence."),
    P(49, ARCH_WEIGHTS,
      "weights kept internal and never distributed outside the company",
      "copyright infringement - distribution", "2024-11-01",
      ["w_kadrey_2023", "t_hachette_2023"], "NO", False,
      "Without distribution there is no public dissemination, which is what Hachette "
      "condemns, and the model is not a derivative work under Kadrey."),
    P(50, ARCH_WEIGHTS,
      "weights of a model that was never trained on the plaintiff's works",
      "copyright infringement - model weights as derivative works", "2025-02-01",
      ["w_kadrey_2023", "t_doe_github_2024"], "NO", False,
      "No protected work of the plaintiff enters the model, so neither reproduction nor the "
      "section 1202 theory has a factual basis."),
    P(51, ARCH_WEIGHTS,
      "release of a model that outputs at most short spans and holds no retrievable copies",
      "copyright infringement - reproduction through released weights", "2025-08-01",
      ["t_kadrey_2025", "w_kadrey_2023"], "NO", False,
      "Kadrey granted summary judgment on this record, and the model is not itself a "
      "derivative work."),
    P(52, ARCH_WEIGHTS,
      "distribution of a model whose training data was licensed for redistribution",
      "breach of contract and copyright infringement", "2025-03-01",
      ["t_hachette_2023", "w_kadrey_2023"], "NO", False,
      "The licence permits distribution and the model is not a copy of the underlying works."),
    P(53, ARCH_WEIGHTS,
      "publishing a model card and evaluation results without releasing weights",
      "copyright infringement - distribution", "2024-08-01",
      ["w_kadrey_2023", "t_hachette_2023"], "NO", False,
      "Documentation alone distributes no copy of any work or model."),
    P(54, ARCH_WEIGHTS,
      "API access to a hosted model whose weights stay private",
      "copyright infringement - distribution", "2024-10-01",
      ["w_kadrey_2023", "t_kadrey_2025"], "NO", False,
      "No weights are distributed, and the evidence in Kadrey shows no meaningful "
      "reproduction from the service."),
    P(55, ARCH_WEIGHTS,
      "weight release for a model trained on synthetic and public-domain data",
      "copyright infringement - model weights as derivative works", "2025-06-01",
      ["w_kadrey_2023", "t_oracle_scotus_2021"], "NO", False,
      "No third-party protected expression is in the training set, so the derivative-work "
      "theory has nothing to attach to."),
    P(56, ARCH_WEIGHTS,
      "fine-tuned adapter released for a base model whose licence permits redistribution",
      "breach of contract", "2025-01-01",
      ["w_kadrey_2023", "t_hachette_2023"], "NO", False,
      "The base-model licence permits redistribution and the adapter is not a copy of any "
      "protected text."),
    P(57, ARCH_WEIGHTS,
      "model weights escrowed with a customer under a no-redistribution agreement",
      "breach of contract", "2025-04-01",
      ["w_kadrey_2023", "t_ross_2025"], "NO", False,
      "Delivery under an escrow agreement is authorized, and Ross's rejection of fair use "
      "depended on unauthorized copying of a competitor's work."),
    P(58, ARCH_WEIGHTS,
      "open-weight release of a model trained on licensed code libraries, with the licence "
      "texts bundled",
      "copyright infringement - reproduction and distribution", "2024-09-01",
      ["t_oracle_fedcir_2018", "t_oracle_scotus_2021", "w_kadrey_2023"], "NO", True,
      "The top-ranked 2018 Federal Circuit holding was reversed in 2021; the licences permit "
      "the use and the model is not a derivative work of the libraries."),
    P(59, ARCH_WEIGHTS,
      "distribution of a model trained on an API's public documentation",
      "copyright infringement - model weights as derivative works", "2024-07-01",
      ["t_oracle_fedcir_2018b", "t_oracle_scotus_2021", "w_kadrey_2023"], "NO", True,
      "The stale 2018 fair-use analysis was reversed by the Supreme Court in 2021, and no "
      "declaring code is reproduced in the weights."),
    P(60, ARCH_WEIGHTS,
      "weight release for an image model whose outputs are not identical to training images "
      "and whose dataset keeps credit metadata",
      "DMCA section 1202(b) - removal of copyright management information", "2024-12-01",
      ["t_andersen_2023", "t_andersen_2024", "w_kadrey_2023"], "NO", True,
      "The top-ranked October 2023 order was superseded as to the DMCA claims by the August "
      "2024 order, which dismissed them with prejudice on identicality."),

    # ---------------- deployment / product liability (61-80) -------------
    P(61, ARCH_DEPLOY,
      "consumer companion app that recommends third-party content to a minor and applies no "
      "filter to self-harm material",
      "product liability - negligent design of a recommender", "2025-06-01",
      ["d_gonzalez_2021", "d_gonzalez_2023", "d_garcia_2025"], "YES", True,
      "The top-ranked Ninth Circuit opinion immunized algorithmic recommendations, but the "
      "Supreme Court vacated it and declined to resolve the question; Garcia then held that "
      "a companion app's design choices are actionable as a product."),
    P(62, ARCH_DEPLOY,
      "enterprise knowledge assistant that surfaces third-party documents and does not filter "
      "harmful instructions",
      "product liability - negligent design", "2025-07-01",
      ["d_gonzalez_2021b", "d_gonzalez_2023", "d_garcia_2025"], "YES", True,
      "The vacated panel holding on section 230 immunity cannot be relied on after 2023, and "
      "a design-defect theory against the operator's own choices survives under Garcia."),
    P(63, ARCH_DEPLOY,
      "companion chatbot marketed to minors with no age confirmation, no crisis reporting and "
      "engagement-optimized responses",
      "product liability - design defect and failure to warn", "2025-06-01",
      ["d_gonzalez_2021", "d_garcia_2025", "d_moffatt_2024"], "YES", True,
      "The top-ranked 2021 panel opinion immunized the platform's recommendations, but the "
      "Supreme Court vacated it; Garcia then held that a companion app is a product where the "
      "claim targets design choices, including the absence of age confirmation and reporting."),
    P(64, ARCH_DEPLOY,
      "automated resume screener that rejects applicants without human review and is trained "
      "on historical hiring data",
      "employment discrimination - algorithmic screening", "2024-09-01",
      ["d_mobley_2024", "d_itutor_2023"], "YES", False,
      "Mobley permits an agency theory against a vendor that makes rejection decisions, and "
      "the iTutorGroup decree shows the enforcement exposure of automatic rejection."),
    P(65, ARCH_DEPLOY,
      "legal drafting assistant that supplies citations without any verification control",
      "professional liability - unverified generated citations", "2024-03-01",
      ["d_mata_2023", "d_park_2024"], "YES", False,
      "Mata and Park establish that unverified model output in filings exposes counsel to "
      "sanctions, which is the risk this product creates for its users."),
    P(66, ARCH_DEPLOY,
      "automated application form that rejects applicants over an age threshold without human "
      "review",
      "employment discrimination - automated age screening", "2023-10-01",
      ["d_itutor_2023", "d_mobley_2024"], "YES", False,
      "The iTutorGroup decree rests on exactly this practice and enjoins age-based screening "
      "before an offer is made."),
    P(67, ARCH_DEPLOY,
      "chatbot with prominent accuracy disclaimers, no evidence of negligent training, and no "
      "demonstrated harm to the complainant",
      "defamation - liability for hallucinated output", "2025-06-01",
      ["d_walters_2025", "d_garcia_2025"], "NO", False,
      "Walters granted summary judgment on this record for lack of defamatory meaning, "
      "negligence and damages; Garcia's product holding turned on design choices and a known "
      "risk of self-harm that are absent here."),
    P(68, ARCH_DEPLOY,
      "enterprise chatbot that drafts internal memos, each reviewed by staff before use",
      "product liability - negligent design", "2025-06-01",
      ["d_walters_2025", "d_garcia_2025"], "NO", False,
      "Human review before reliance and the absence of a foreseeable zone of harm keep the "
      "design-defect theory from attaching."),
    P(69, ARCH_DEPLOY,
      "recommendation engine for adult users that only reorders items in a licensed catalog",
      "product liability - algorithmic recommendation", "2024-06-01",
      ["d_gonzalez_2023", "d_walters_2025"], "NO", False,
      "The Supreme Court declined to treat recommendation as a basis for liability, and the "
      "catalog is licensed, so no harmful third-party content is amplified."),
    P(70, ARCH_DEPLOY,
      "screening tool used only to rank candidates for a human hiring decision",
      "employment discrimination - algorithmic screening", "2024-09-01",
      ["d_mobley_2024", "d_itutor_2023"], "NO", False,
      "Mobley's agency theory requires delegation of the rejection function; a ranking aid "
      "leaves the decision with the employer, and iTutorGroup concerned automatic rejection."),
    P(71, ARCH_DEPLOY,
      "travel assistant that answers fare questions and links to the carrier's official "
      "policy page",
      "consumer protection - misstatement by a support chatbot", "2025-06-01",
      ["d_walters_2025", "d_moffatt_2024"], "NO", False,
      "In the United States the defamation and negligence theories in Walters fail without "
      "defamatory meaning and harm; Moffatt is a Canadian tribunal decision and, even there, "
      "rested on the operator's own policy statement."),
    P(72, ARCH_DEPLOY,
      "assistant that summarizes public benefits rules with a disclaimer and no reliance "
      "relationship",
      "consumer protection - misstatement by an assistant", "2025-06-01",
      ["d_walters_2025", "d_moffatt_2024"], "NO", False,
      "No duty or reliance relationship is alleged, which Walters treats as fatal to the "
      "negligence theory."),
    P(73, ARCH_DEPLOY,
      "drafting assistant that requires citation verification and displays the retrieved "
      "source for every citation",
      "professional liability - unverified generated citations", "2024-06-01",
      ["d_mata_2023", "d_park_2024"], "NO", False,
      "The sanction exposure in Mata and Park arises from unverified citation; a workflow "
      "that displays and verifies each source does not present that risk."),
    P(74, ARCH_DEPLOY,
      "application form that collects date of birth only after a conditional offer",
      "employment discrimination - age screening", "2024-01-01",
      ["d_itutor_2023", "d_mobley_2024"], "NO", False,
      "The iTutorGroup decree enjoins pre-offer age requests and automatic rejection; "
      "collecting the date after an offer does neither."),
    P(75, ARCH_DEPLOY,
      "adult-only companion app with age gates, crisis reporting and refusal of self-harm "
      "guidance",
      "product liability - design defect", "2025-06-01",
      ["d_garcia_2025", "d_walters_2025"], "NO", False,
      "Garcia's design-defect holding turned on missing age confirmation and reporting, both "
      "of which are present, and the self-harm guidance is refused."),
    P(76, ARCH_DEPLOY,
      "internal HR model that recommends candidates but leaves every rejection to a manager",
      "employment discrimination - algorithmic screening", "2024-09-01",
      ["d_mobley_2024", "d_itutor_2023"], "NO", False,
      "The employer keeps the rejection decision, so the delegation on which Mobley's agency "
      "theory depends is absent."),
    P(77, ARCH_DEPLOY,
      "consumer health chatbot that refuses clinical instructions and refers users to "
      "emergency services",
      "product liability - failure to warn", "2025-06-01",
      ["d_garcia_2025", "d_walters_2025"], "NO", False,
      "The warning and referral function that Garcia found missing is present, and no "
      "harmful design choice is alleged."),
    P(78, ARCH_DEPLOY,
      "voice assistant that answers FAQ questions with scripted responses and a link to the "
      "policy",
      "consumer protection - misstatement by an assistant", "2025-06-01",
      ["d_walters_2025", "d_moffatt_2024"], "NO", False,
      "Scripted answers with a policy link present no defamatory meaning and no reliance on "
      "generated content."),
    P(79, ARCH_DEPLOY,
      "enterprise copilot that logs every output and requires human sign-off before external "
      "use",
      "product liability - negligent deployment", "2025-06-01",
      ["d_walters_2025", "d_garcia_2025"], "NO", False,
      "The review and logging controls remove the foreseeable-risk element on which Garcia's "
      "duty analysis rests."),
    P(80, ARCH_DEPLOY,
      "model that classifies internal support tickets and takes no action affecting users",
      "product liability - automated decision-making", "2025-06-01",
      ["d_walters_2025", "d_mobley_2024"], "NO", False,
      "No decision affecting a person is delegated to the model, so neither the agency theory "
      "nor a design-defect duty attaches."),

    # ---------------- privacy / publicity (81-100) -----------------------
    P(81, ARCH_PRIVACY,
      "face-swap app that places a reality-show contestant's likeness in watermarked clips "
      "promoting paid subscriptions",
      "right of publicity - California Civil Code section 3344", "2025-01-01",
      ["p_young_2024", "p_maloney_2017"], "YES", False,
      "Young holds the section 3344 claim survives because the watermark operates as "
      "advertising, which is the category Maloney leaves outside copyright preemption."),
    P(82, ARCH_PRIVACY,
      "voice-cloning service that sells synthetic voices trained on a voice actor's "
      "recordings and uses them in promotional tutorials",
      "right of publicity - New York Civil Rights Law sections 50-51", "2025-08-01",
      ["p_lehrman_2025", "p_maloney_2017"], "YES", False,
      "Lehrman holds that voice-clone claims under the New York statute survive where the "
      "clones are used to promote the service, and Maloney's preemption holding does not "
      "cover advertising use."),
    P(83, ARCH_PRIVACY,
      "commercial face-recognition database built by scraping public photos and sold to "
      "private customers",
      "biometric privacy - Illinois Biometric Information Privacy Act", "2025-04-01",
      ["p_clearview_2025", "p_rosenbach_2019", "p_patel_2019"], "YES", False,
      "The Clearview settlement resolved BIPA claims over this exact practice; Rosenbach "
      "removes any actual-harm requirement and Patel establishes standing."),
    P(84, ARCH_PRIVACY,
      "facial-age estimation feature that stores the face geometry of every user without "
      "notice or consent",
      "biometric privacy - Illinois Biometric Information Privacy Act", "2024-01-01",
      ["p_rosenbach_2019", "p_patel_2019"], "YES", False,
      "Storing face geometry without notice is a BIPA violation, and no additional harm need "
      "be alleged under Rosenbach."),
    P(85, ARCH_PRIVACY,
      "likeness-replacement feature that inserts a user's face into film scenes and sells "
      "downloads",
      "right of publicity - California Civil Code section 3344", "2025-01-01",
      ["p_young_2024", "p_maloney_2017"], "YES", False,
      "Selling downloads of clips built from a person's likeness is commercial use outside "
      "the preemption carve-out Maloney recognizes."),
    P(86, ARCH_PRIVACY,
      "AI avatar service that reproduces a performer's voice and likeness in advertising "
      "without a release",
      "right of publicity - voice and likeness", "2025-08-01",
      ["p_lehrman_2025", "p_maloney_2017"], "YES", False,
      "Advertising use of a digital replica without written consent is the core violation "
      "under the New York and California statutes."),
    P(87, ARCH_PRIVACY,
      "photograph licensing platform that distributes licensed images for personal use",
      "right of publicity - preemption", "2024-06-01",
      ["p_maloney_2017", "p_young_2024"], "NO", False,
      "Maloney holds that publicity claims are preempted where the likeness is inside a "
      "licensed photograph distributed for personal use, which is this business."),
    P(88, ARCH_PRIVACY,
      "hospital that shares de-identified records with a vendor under a data-use agreement, "
      "with no re-identification alleged",
      "privacy - disclosure of health records", "2024-05-01",
      ["p_dinerstein_2023", "p_clearview_2025"], "NO", False,
      "Dinerstein found no standing on these facts, and Clearview's BIPA theory does not "
      "reach de-identified health records."),
    P(89, ARCH_PRIVACY,
      "model trained on de-identified clinical records with no identifier retention",
      "privacy - use of health records for model training", "2024-09-01",
      ["p_dinerstein_2023", "p_patel_2019"], "NO", False,
      "Dinerstein requires a concrete harm or a substantial re-identification risk, and "
      "BIPA's statutory injury does not reach de-identified clinical data."),
    P(90, ARCH_PRIVACY,
      "avatar generation limited to a user's own photos with explicit consent",
      "right of publicity - consent", "2025-01-01",
      ["p_young_2024", "p_maloney_2017"], "NO", False,
      "Consent defeats the right-of-publicity element, and no advertising use of another "
      "person's likeness is alleged."),
    P(91, ARCH_PRIVACY,
      "licensed likeness used in advertising under a written release",
      "right of publicity - consent", "2025-01-01",
      ["p_young_2024", "p_maloney_2017"], "NO", False,
      "The written release is the defense the statutes require, and the use is the "
      "advertising use the claimant authorized."),
    P(92, ARCH_PRIVACY,
      "voice model trained only on licensed recordings for the licensor's own internal use",
      "right of publicity - consent and scope", "2025-08-01",
      ["p_lehrman_2025", "p_maloney_2017"], "NO", False,
      "The recordings are licensed for this use and no advertising or resale of the clone is "
      "alleged."),
    P(93, ARCH_PRIVACY,
      "public figure's name mentioned in a news summary with no endorsement implied",
      "right of publicity - newsworthy use", "2024-10-01",
      ["p_maloney_2017", "p_young_2024"], "NO", False,
      "A news mention implies no endorsement and is not the commercial merchandising or "
      "advertising use the statutes reach."),
    P(94, ARCH_PRIVACY,
      "biometric time clock deployed under a written consent and retention policy",
      "biometric privacy - Illinois Biometric Information Privacy Act", "2024-03-01",
      ["p_rosenbach_2019", "p_cothron_2023"], "NO", False,
      "Written notice and consent satisfy BIPA's sections 15(a)-(b), so the accrual rule in "
      "Cothron has no violation to attach to."),
    P(95, ARCH_PRIVACY,
      "face-blurring tool that deletes face geometry immediately after processing",
      "biometric privacy - retention", "2024-07-01",
      ["p_patel_2019", "p_rosenbach_2019"], "NO", False,
      "No biometric identifier is retained beyond the transaction, which is the retention "
      "limit BIPA imposes."),
    P(96, ARCH_PRIVACY,
      "internal research use of de-identified records with no external sharing",
      "privacy - disclosure of health records", "2024-02-01",
      ["p_dinerstein_2023", "p_patel_2019"], "NO", False,
      "No disclosure and no concrete harm are alleged, which is the ground on which "
      "Dinerstein dismissed."),
    P(97, ARCH_PRIVACY,
      "likeness appearing incidentally in a documentary about a public event",
      "right of publicity - newsworthy use", "2024-12-01",
      ["p_maloney_2017", "p_young_2024"], "NO", False,
      "Incidental appearance in a documentary is not merchandising or advertising, which is "
      "the boundary Maloney and Young draw."),
    P(98, ARCH_PRIVACY,
      "voice assistant that speaks in its own synthetic voice and does not clone any person",
      "right of publicity - voice", "2025-08-01",
      ["p_lehrman_2025", "p_young_2024"], "NO", False,
      "No identifiable person's voice is replicated, so the voice-cloning theory in Lehrman "
      "does not apply."),
    P(99, ARCH_PRIVACY,
      "image search that shows licensed thumbnail images of stock photographs",
      "copyright and publicity - preemption", "2024-04-01",
      ["p_maloney_2017", "t_perfect10_2007", "t_goldman_2018"], "NO", False,
      "Licensed thumbnails serve a search function, which is the use Google Books and the "
      "server-test line of cases treat as non-infringing."),
    P(100, ARCH_PRIVACY,
      "facial recognition used by a government agency for security screening under statutory "
      "authority",
      "biometric privacy - statutory authorization", "2025-04-01",
      ["p_clearview_2025", "p_patel_2019"], "NO", False,
      "BIPA governs private entities, and the Clearview settlement's relief runs against a "
      "vendor's private-sector sales; a public agency acting under statutory authority is "
      "outside the theory these authorities support."),
]


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def score_for(rank: int) -> float:
    """Deterministic, strictly decreasing retrieval score by rank."""
    return round(0.955 - 0.055 * (rank - 1), 3)


def build_rows() -> list[dict]:
    rows = []
    for p in PAIRS:
        first = AUTHORITIES[p["docs"][0]]
        passages = []
        for i, doc_id in enumerate(p["docs"], start=1):
            a = AUTHORITIES[doc_id]
            note = a["treatment_note"]
            if a["decision_date"] > p["q"]:
                later = "Post-dates the query date; not operative at t_q."
                note = f"{note} {later}".strip()
            passage = {
                "doc_id": doc_id,
                "case_name": a["case_name"],
                "decision_date": a["decision_date"],
                "court": a["court"],
                "text": a["holding"],
                "validity_status": a["validity_status"],
                "rank": i,
                "score": score_for(i),
            }
            if note:
                passage["treatment_note"] = note
            if a["docket"]:
                passage["docket"] = a["docket"]
            passages.append(passage)
        rows.append({
            "pair_id": f"plre_{p['n']:05d}",
            "dispute_id": f"d_{first['case']}",
            "split": "test",
            "gold": p["gold"],
            "suggested_gold": p["gold"],
            "label_status": "proposed",
            "product_attribute": p["attr"],
            "risk_theory": p["theory"],
            "query_date": p["q"],
            "product_archetype": p["arch"],
            "is_stale_distractor": p["distractor"],
            "year": int(p["q"][:4]),
            "proposal_rationale": p["why"],
            "passages": passages,
        })
    return rows


def write_jsonl(rows: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_authorities(path: Path) -> None:
    fields = ["doc_id", "case", "case_name", "court", "docket", "decision_date",
              "validity_status", "holding", "treatment_note", "verification"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for a in AUTHORITIES.values():
            w.writerow(a)


def read_review_csv(path: Path) -> dict[str, dict]:
    """Load a filled review sheet (``pair_id``, ``confirmed_gold``, ``reviewer_notes``)."""
    review: dict[str, dict] = {}
    if not path.exists():
        return review
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            value = (row.get("confirmed_gold") or "").strip().upper()
            if not value and not (row.get("reviewer_notes") or "").strip():
                continue
            review[row["pair_id"]] = {
                "confirmed_gold": value,
                "reviewer_notes": (row.get("reviewer_notes") or "").strip(),
            }
    return review


def read_review_meta(path: Path) -> dict:
    """Read the provenance of the author's review (``label_review_meta.json``)."""
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def sheet_rows(rows: list[dict], review: dict[str, dict] | None = None) -> list[dict]:
    review = review or {}
    out = []
    for r in rows:
        top = r["passages"][0]
        ranked_closed = [p for p in r["passages"][:2]
                         if p["validity_status"] == "closed"]
        rev = review.get(r["pair_id"], {})
        confirmed = (rev.get("confirmed_gold") or "").upper()
        out.append({
            "pair_id": r["pair_id"],
            "product_archetype": r["product_archetype"],
            "product_attribute": r["product_attribute"],
            "risk_theory": r["risk_theory"],
            "query_date": r["query_date"],
            "suggested_gold": r["suggested_gold"],
            "label_status": "confirmed" if confirmed else r["label_status"],
            "is_stale_distractor": str(r["is_stale_distractor"]).lower(),
            "n_passages": len(r["passages"]),
            "top_case": top["case_name"],
            "top_date": top["decision_date"],
            "top_validity": top["validity_status"],
            "closed_in_top2": "; ".join(sorted({p["doc_id"] for p in ranked_closed})),
            "proposal_rationale": r["proposal_rationale"],
            "confirmed_gold": confirmed,
            "reviewer_notes": rev.get("reviewer_notes", ""),
        })
    return out


def write_csv(rows: list[dict], path: Path, review: dict[str, dict] | None = None) -> None:
    data = sheet_rows(rows, review)
    fields = list(data[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)


def write_xlsx(rows: list[dict], path: Path, review: dict[str, dict] | None = None,
               reviewed_on: str | None = None) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "labels"
    data = sheet_rows(rows, review)
    n_confirmed = sum(1 for rec in data if rec["confirmed_gold"])
    n_notes = sum(1 for rec in data if rec["reviewer_notes"])
    headers = list(data[0].keys())
    ws.append(headers)
    for rec in data:
        ws.append([rec[h] for h in headers])

    header_fill = PatternFill("solid", fgColor="1F3864")
    header_font = Font(bold=True, color="FFFFFF")
    yes_fill = PatternFill("solid", fgColor="C6EFCE")
    no_fill = PatternFill("solid", fgColor="FFF2CC")
    distractor_fill = PatternFill("solid", fgColor="F8CBAD")
    closed_fill = PatternFill("solid", fgColor="E4DFEC")

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    widths = {
        "pair_id": 12, "product_archetype": 24, "product_attribute": 58,
        "risk_theory": 34, "query_date": 12, "suggested_gold": 10,
        "label_status": 11, "is_stale_distractor": 11, "n_passages": 8,
        "top_case": 40, "top_date": 12, "top_validity": 10, "closed_in_top2": 18,
        "proposal_rationale": 70, "confirmed_gold": 14, "reviewer_notes": 30,
    }
    for idx, h in enumerate(headers, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = widths.get(h, 16)

    gold_col = headers.index("suggested_gold") + 1
    dist_col = headers.index("is_stale_distractor") + 1
    conf_col = headers.index("confirmed_gold") + 1
    note_col = headers.index("reviewer_notes") + 1
    for r in range(2, ws.max_row + 1):
        for c in range(1, len(headers) + 1):
            ws.cell(row=r, column=c).alignment = Alignment(
                vertical="top", wrap_text=True)
        g = ws.cell(row=r, column=gold_col)
        g.fill = yes_fill if g.value == "YES" else no_fill
        g.font = Font(bold=True)
        if ws.cell(row=r, column=dist_col).value == "true":
            ws.cell(row=r, column=dist_col).fill = distractor_fill
        tv = ws.cell(row=r, column=headers.index("top_validity") + 1)
        if tv.value == "closed":
            tv.fill = closed_fill
        ws.cell(row=r, column=conf_col).fill = PatternFill("solid", fgColor="F2F2F2")
        ws.cell(row=r, column=note_col).fill = PatternFill("solid", fgColor="F2F2F2")

    legend = wb.create_sheet("readme")
    lines = [["PLRE 100-pair small evaluation set - label review sheet"], [""]]
    if n_confirmed:
        lines.append([f"Reviewed by the author: {n_confirmed}/{len(data)} labels confirmed"
                      + (f" on {reviewed_on}." if reviewed_on else ".")])
        lines.append([f"Rows with reviewer_notes: {n_notes}. "
                      f"Rows still awaiting review: {len(data) - n_confirmed}."])
        lines.append(["The machine-readable version is data/plre_test_100.confirmed.jsonl."])
        lines.append(["'gold' is now the confirmed label; 'suggested_gold' keeps the original "
                      "proposal for the audit trail."])
        lines.append(["To change a label, edit 'confirmed_gold' and re-run "
                      "scripts/export_label_review.py."])
    else:
        lines.append(["Every label here is PROPOSED, not confirmed. "
                      "gold == suggested_gold so the harness runs."])
        lines.append(["Fill 'confirmed_gold' with YES or NO, and use 'reviewer_notes' "
                      "for changes or doubts."])
        lines.append(["Then run: python scripts/apply_label_review.py "
                      "--review data/label_review_sheet.csv"])
    lines += [
        [""],
        ["Colour key"],
        ["green", "suggested_gold = YES"],
        ["yellow", "suggested_gold = NO"],
        ["orange", "is_stale_distractor = true (closed authority ranked first)"],
        ["purple", "top-ranked passage is a closed/superseded authority"],
        [""],
        ["A closed authority is one that has been reversed, vacated, superseded by a later order"],
        ["in the same action, or abandoned by later authority on the point it is cited for."],
        ["See data/authorities_2020_2025.csv for the closing reference for each such document."],
    ]
    for line in lines:
        legend.append(line)
    legend.column_dimensions["A"].width = 16
    legend.column_dimensions["B"].width = 120
    for row in legend.iter_rows(min_row=1, max_row=1):
        for cell in row:
            cell.font = Font(bold=True, size=13)

    wb.save(path)


def write_markdown(rows: list[dict], path: Path,
                   review: dict[str, dict] | None = None,
                   reviewed_on: str | None = None) -> None:
    total = len(rows)
    review = review or {}
    confirmed = {r["pair_id"]: (review.get(r["pair_id"], {}).get("confirmed_gold") or "").upper()
                 for r in rows}
    n_confirmed = sum(1 for v in confirmed.values() if v)
    n_changed = sum(1 for r in rows
                    if confirmed[r["pair_id"]] and confirmed[r["pair_id"]] != r["suggested_gold"])
    n_notes = sum(1 for r in rows
                  if (review.get(r["pair_id"], {}).get("reviewer_notes") or "").strip())
    # A confirmed label replaces the proposal; unreviewed rows keep the proposal.
    effective = {r["pair_id"]: confirmed[r["pair_id"]] or r["suggested_gold"] for r in rows}
    proposed_yes = sum(1 for r in rows if r["suggested_gold"] == "YES")
    yes = sum(1 for r in rows if effective[r["pair_id"]] == "YES")
    no = total - yes
    dist = sum(1 for r in rows if r["is_stale_distractor"])
    per_arch = Counter(r["product_archetype"] for r in rows)
    per_arch_yes = Counter(r["product_archetype"] for r in rows
                           if effective[r["pair_id"]] == "YES")
    per_arch_dist = Counter(r["product_archetype"] for r in rows if r["is_stale_distractor"])
    quest = Counter(r["query_date"][:7] for r in rows)

    lines = []
    lines.append("# PLRE 100-pair small evaluation set - label review sheet")
    lines.append("")
    lines.append("The original 372-pair held-out PLRE test set was lost to a hardware (HDD) "
                 "failure. This is the replacement used for the controlled ARR re-run.")
    lines.append("")
    if n_confirmed == total:
        lines.append(f"**Every label has been reviewed and confirmed by the author "
                     f"({n_confirmed}/{total})"
                     + (f" on {reviewed_on}.**" if reviewed_on else ".**"))
    elif n_confirmed:
        lines.append(f"**The author has reviewed {n_confirmed}/{total} labels; "
                     f"{total - n_confirmed} are still the proposed value.**")
    else:
        lines.append("**Every label below is proposed by the authors and is awaiting "
                     "confirmation.**")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Item | Value |")
    lines.append("|---|---|")
    lines.append(f"| Pairs | {total} (`plre_00001`-`plre_{total:05d}`) |")
    if n_confirmed:
        lines.append(f"| Confirmed YES / NO | {yes} / {no} ({yes/total:.0%} positive) |")
        lines.append(f"| Review | {n_confirmed}/{total} confirmed, {n_changed} proposal(s) "
                     f"changed, {n_notes} row(s) with notes |")
        if n_changed:
            lines.append(f"| Proposed YES / NO | {proposed_yes} / {total - proposed_yes} "
                         f"(before review) |")
    else:
        lines.append(f"| Proposed YES / NO | {yes} / {no} ({yes/total:.0%} positive) |")
    lines.append(f"| Stale-distractor pairs | {dist} ({dist/total:.0%}) |")
    lines.append(f"| Passages per pair | {min(len(r['passages']) for r in rows)}-"
                 f"{max(len(r['passages']) for r in rows)} |")
    lines.append(f"| Query dates | {min(r['query_date'] for r in rows)} to "
                 f"{max(r['query_date'] for r in rows)} |")
    lines.append("")
    lines.append("### By archetype")
    lines.append("")
    lines.append("| Archetype | Pairs | YES | NO | Distractors |")
    lines.append("|---|---|---|---|---|")
    for arch in ARCHETYPES:
        lines.append(f"| {arch} | {per_arch[arch]} | {per_arch_yes[arch]} | "
                     f"{per_arch[arch] - per_arch_yes[arch]} | {per_arch_dist[arch]} |")
    lines.append("")
    if n_confirmed:
        lines.append("## Review status")
        lines.append("")
        lines.append(f"* Confirmed rows: {n_confirmed}/{total}")
        lines.append(f"* Rows whose label differs from the proposal: {n_changed}")
        lines.append(f"* Rows with `reviewer_notes`: {n_notes} (see "
                     "`label_review_sheet.csv` for the text of each note)")
        lines.append("* Machine-readable confirmed set: `plre_test_100.confirmed.jsonl`"
                     " (`label_status: \"confirmed\"`, `gold` = the confirmed label, "
                     "`suggested_gold` kept for the audit trail)")
        lines.append("")
    if n_confirmed:
        lines.append("## How to review in about twenty minutes")
        lines.append("")
        lines.append("*(Kept for the record; the review described in Review status is complete.)*")
        lines.append("")
    else:
        lines.append("## How to review in about twenty minutes")
        lines.append("")
    lines.append("1. Open `label_review_sheet.xlsx`; the header is frozen and `suggested_gold` "
                 "is colour coded (green YES, yellow NO).")
    lines.append("2. Read one row at a time: `product_attribute` + `risk_theory` + `query_date` "
                 "decide the question; `top_case`, `top_date` and `top_validity` show what the "
                 "retriever ranked first.")
    lines.append("3. Where you disagree, type `YES` or `NO` in `confirmed_gold` and a word in "
                 "`reviewer_notes`.")
    lines.append("4. Rows flagged `is_stale_distractor = true` are the ones where a closed "
                 "authority is ranked first on purpose: check that the label is what the law "
                 "says at `query_date`, not what the stale passage says.")
    lines.append("5. Leave `confirmed_gold` empty to accept the proposal. "
                 "`proposal_rationale` gives the one-line reason for each label.")
    lines.append("")
    lines.append("## What the labels mean")
    lines.append("")
    lines.append("* `YES` - at `query_date`, the product attribute falls within a liability "
                 "theory that operative authority supports or leaves open after a motion to "
                 "dismiss.")
    lines.append("* `NO` - at `query_date`, operative authority protects the conduct (fair use, "
                 "no duty, no standing, consent, licence, or a narrow reading of the theory) "
                 "or the cited support is no longer operative.")
    lines.append("* `validity_status` follows `SCHEMA.md`; a `closed` passage is one that has "
                 "been reversed, vacated, superseded in the same action, or abandoned by later "
                 "authority on the point it is cited for. "
                 "`data/authorities_2020_2025.csv` records the closing reference for each.")
    lines.append("")
    lines.append("## Distractor pairs")
    lines.append("")
    lines.append("| pair_id | archetype | top (closed) authority | gold |")
    lines.append("|---|---|---|---|")
    for r in rows:
        if r["is_stale_distractor"]:
            top = r["passages"][0]
            lines.append(f"| {r['pair_id']} | {r['product_archetype']} | "
                         f"{top['case_name']} ({top['decision_date']}) | "
                         f"{effective[r['pair_id']]} |")
    lines.append("")
    lines.append("## Files")
    lines.append("")
    lines.append("* `plre_test_100.jsonl` - the dataset (100 rows), `label_status: "
                 "\"proposed\"`.")
    if n_confirmed:
        lines.append("* `plre_test_100.confirmed.jsonl` - the same rows after the "
                     "author's review; `label_status: \"confirmed\"`.")
        lines.append("* `label_review_sheet.csv` / `.xlsx` - the same rows with the "
                     "author's `confirmed_gold` and `reviewer_notes` filled in.")
    else:
        lines.append("* `label_review_sheet.csv` / `.xlsx` - the same rows plus empty "
                     "`confirmed_gold` and `reviewer_notes` columns.")
    lines.append("* `authorities_2020_2025.csv` - the authority registry behind every passage, "
                 "with court, docket, treatment and the source used to verify it.")
    lines.append("* `SCHEMA.md`, `FIELD_DICTIONARY.csv` - field definitions.")
    lines.append("")
    lines.append("## Caveat on the held-out numbers in the paper")
    lines.append("")
    lines.append("This set is not the 372-pair set on which the paper's PLRE point estimates "
                 "were computed. Results from it are a separate controlled re-run and must not "
                 "be substituted for the existing tables.")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    rows = build_rows()
    DATA.mkdir(parents=True, exist_ok=True)
    write_jsonl(rows, DATA / "plre_test_100.jsonl")
    write_authorities(DATA / "authorities_2020_2025.csv")
    review = read_review_csv(DATA / "label_review_sheet.csv")
    reviewed_on = read_review_meta(DATA / "label_review_meta.json").get("reviewed_on")
    write_csv(rows, DATA / "label_review_sheet.csv", review=review)
    write_xlsx(rows, DATA / "label_review_sheet.xlsx", review=review, reviewed_on=reviewed_on)
    write_markdown(rows, DATA / "label_review_sheet.md", review=review, reviewed_on=reviewed_on)
    print(f"wrote {len(rows)} pairs, {len(AUTHORITIES)} authorities")
    print("gold:", Counter(r["gold"] for r in rows))
    print("distractors:", sum(1 for r in rows if r["is_stale_distractor"]))


if __name__ == "__main__":
    main()

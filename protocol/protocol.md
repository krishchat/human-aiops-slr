# Review Protocol: Human-Centered AIOps Structured Literature Review

**Authors:** Krishnendu Chatterjee and Sarthak Saptarshi Bandopadhyay. The eligibility criteria were written after the searches and before screening. The protocol was not registered in advance.

**Target:** Empirical Software Engineering (EMSE), special issue "Human-Centered AI Transformation for Software Engineering". Submission deadline 31 January 2027.

**Submitted to:** PeerJ Computer Science (version 1.1 of this package). The target above is the one set when the protocol was written.

## Purpose

Review published evidence against three research questions (original wording; see Deviation 7 for the revised RQ1 and RQ2):

- **RQ1:** how GenAI and AIOps reshape engineer roles, workflows and expertise
- **RQ2:** which human-centered factors (trust calibration, verification burden, onboarding and mentoring, governance) enable or block sustainable adoption
- **RQ3:** how transformation value is measured, and which hidden coordination and verification costs efficiency metrics miss

## Eligibility criteria

A record is **included** only if it meets all of these:

| Code | Criterion |
| --- | --- |
| I1 | The AI capability is AIOps, generative AI, an LLM or a coding assistant, used in software engineering or IT operations work |
| I2 | It reports primary empirical evidence: survey, interviews, controlled or field experiment, case study, telemetry or log analysis, or a structured industry experience report |
| I3 | It studies practitioners (developers, SREs, operators, engineering leaders) or their real work artifacts |
| I4 | It reports a human-centered or organizational finding: trust, oversight or verification, adoption, roles, workflow, expertise, collaboration, governance, or productivity measured as a human outcome |
| I5 | It is in English, dated 2015 or later, and is a peer-reviewed publication or an arXiv preprint with full text available |

A record is **excluded** with the first matching code:

| Code | Reason |
| --- | --- |
| E1 | Outside software engineering or IT operations (healthcare, finance, security operations with no SE work, general public use, etc.) |
| E2 | Technique, tool or model paper whose evaluation has no human-centered finding |
| E3 | Education setting, or fewer than 10% working practitioners among participants (threshold added after full-text screening, Deviation 5). A multi-part study qualifies if one part meets it |
| E4 | Secondary study (SLR, survey of literature, mapping). Kept aside as a snowballing seed and for background |
| E5 | Opinion, vision, keynote, tutorial, editorial or position paper with no primary data |
| E6 | Wrong publication type: book or book chapter, thesis, dataset, abstract only, or non-arXiv repository record (Zenodo, SSRN, Figshare, Research Square, Preprints.org, etc.) |
| E7 | Full text unavailable after reasonable effort (full-text stage only) |
| E8 | Duplicate or extended version of an included study, where the fuller version is kept |

## Information sources and exact search strings

All searches were run on **2026-11-01** and limited to 2015 onward. The full strings and counts are in [search_log.csv](search_log.csv).

| Source | How it was run | Role |
| --- | --- | --- |
| ACM Digital Library | Advanced search, web interface | Guide source |
| IEEE Xplore | Command search, web interface | Guide source |
| arXiv | arXiv API, abstract field, categories cs.SE and cs.HC | Guide source |
| DBLP | Web API, 100 title-word combinations across the three concept blocks | Guide's named substitute for Scopus |
| OpenAlex | Web API, title and abstract search using the Scopus string | Added to the Scopus substitute, because DBLP cannot search abstracts |

## Deviations from the search guide

The searches followed the authors' search guide, with these deviations. All are reported in the manuscript.

**Deviation 1: plural term added in ACM and IEEE.** Neither engine stems quoted phrases. The guide's singular `"large language model"` misses the far more common plural. In ACM it matched 9 records in that concept block against 84 for the plural. Results went from 63 to 130 in ACM and from 297 to 558 in IEEE. Both exact-string counts are logged. arXiv returned identical counts for both forms (115 each in the test query), so it needed no change. The guide permits engine-specific changes when logged, provided all three concept blocks remain.

**Deviation 2: Scopus replaced.** The authors have no Scopus or Web of Science access. The guide names DBLP as the fallback. DBLP searches titles only, so OpenAlex was added to run the Scopus string on titles and abstracts.

**Deviation 3: records captured through search interfaces and APIs instead of RIS/BibTeX exports.** Result identifiers (IEEE article number and DOI; ACM DOI) were captured from the search result pages and metadata was retrieved by DOI from OpenAlex, Crossref and Semantic Scholar. Every captured record, with its identifiers and source, is listed in `screening/prescreen_log.csv`.

**Deviation 4: Zotero not used for de-duplication.** De-duplication is scripted in `code/normalize_dedup.py` (DOI, arXiv id, then title similarity of at least 95%) and every removal is logged in `screening/duplicates_removed_log.csv`.

### Known inconsistencies in the search strings (kept as written in the guide, and reported as a limitation)

- The IEEE and arXiv strings omit `"AI for IT operations"` and `incident`, which the ACM and Scopus strings include. For a review about AIOps, the missing `incident` term may lower recall for reliability work in IEEE and arXiv.
- ACM searches the abstract field; IEEE searches All Metadata, which is broader. Raw counts across databases are therefore not directly comparable.

## Screening process

1. **Metadata rules.** A script (`code/prescreen_rules.py`) excluded 496 records on publication type, non-arXiv repository source, or no software engineering or IT operations vocabulary.
2. **Title and abstract.** 900 records were excluded on title alone; the abstracts of the other 189 were read, 70 were excluded and 119 passed to full text. Decisions were AI-assisted under the authors' supervision. These counts include the corrections from author verification (Deviation 11). The `basis` column of `screening/prescreen_log.csv` records which stage applied (`rule`, `title`, `abstract`).
3. **Full text.** Each retrieved report was assessed against the criteria and every exclusion was logged with a code and reason (`screening/fulltext_screening_log.csv`). Assessment was AI-assisted under the authors' supervision.
4. **Snowballing.** Backward and forward, one round, from the included set (Deviations 8 and 9).
5. **Extraction and appraisal.** Fields were drafted with AI assistance from the full text and verified by the authors against each paper; the `Status` column of `extraction/extraction_table.csv` records each row's verification state.
6. **Author verification.** The authors' checks of the AI-assisted decisions and extraction are recorded in `verification/` and summarized in the manuscript (Section 3.7). `code/apply_verification.py` applies them to the logs and tables.

## AI use

Generative AI assisted the searches, scripts, screening, extraction and appraisal, under the authors' supervision. The manuscript's Methods and AI-use statement describe each use and how the authors checked it.

## Additions after the search (2026-11-01)

- **Full-text routes.** arXiv, OpenAlex open-access links, publisher `citation_pdf_url` links, and ACM HTML (R0014, R0027, R0034, R0039, R0154). Wrong-paper matches were removed after a title check (R0231).
- **Third retrieval (2026-11-01).** Through an author's institutional library access, 59 PDFs came from IEEE, ACM and Springer, and two open-access Elsevier articles were read from their pages. With AI assistance, the authors assessed all 61 against the same criteria: 45 included and 16 excluded. Taylor & Francis, Wiley and Emerald gave no full text.
- **Unretrieved reports.** 9 reports (6 database, 3 snowball) were not retrieved or assessed, and are listed in `screening/pending_full_text.csv`. They are reported as not retrieved, not excluded under E7. Before author verification there were 14 (8 database, 6 snowball); the authors retrieved 6 of them, and one record sent to full text in verification (R1153) could not be found.
- **Deviation 5: rule for mixed samples.** E3 originally read "students only, with no practitioner evidence", yet the full-text decisions had excluded mostly-student samples while including others. A threshold is set after full-text screening: at least 10% working practitioners. It is a judgment, not an established standard. It moved Nam et al. (2024, S0016; 3 of 32 in industry roles) from included to excluded, leaving 128 studies before author verification. The other E3 exclusions already fell below it (R0549, about 2%; S0010, 4%; S0048, 0%; S0061, 9%; S0030, none reported) or did not establish reaching it (S0090, at most 12%, with no count of working practitioners). Included studies nearest the line are Perry et al. (2023, 15%) and Barke et al. (2023, 25%).
- **Deviation 6: quality appraisal added after selection.** With AI assistance, the authors appraised all included studies with a six-item checklist adapted from Dybå and Dingsøyr (2008) and coded design, setting, population and outcomes, working from extraction records and methods passages retrieved from the full text, not a complete rereading. Ratings were not used to exclude studies. Four studies (R0014, R0027, R0034, R0154) were read online and their text was not stored; an attempt to re-read them was blocked or incomplete and an arXiv search found no copies, so they were rated Unverified. In author verification the authors read all four and rated them (R0014 Low; R0027, R0034 and R0154 High), so no study remains Unverified. S0020 was appraised from its arXiv copy (2302.07080). Decisions are in `extraction/quality_appraisal_decisions.txt`.
- **Deviation 7: scope narrowed after synthesis.** The included evidence rarely reached operations, so the authors retitled the paper around generative AI in software engineering, with AIOps as an identified gap. RQ1 now reads: how does GenAI assistance reshape engineer roles, workflows and expertise in software engineering, and how far does that evidence reach AIOps and reliability engineering? RQ2 no longer limits trust calibration to AI alerts. The searches and criteria did not change. The framework, scorecard and two named constructs predate the search and are reported as proposals. The research questions under Purpose are the original ones.
- **Deviation 8: late studies and snowballing.** Snowballing ran from the 56 studies included before the third retrieval, so the 17 database studies added afterwards did not seed it.
- **Deviation 9: snowballing limits.** One round. Backward candidates had to be cited by at least 3 of the 53 resolved seeds. Forward candidates had to match a developer or software term and a human-centered term, from 2022 on. Candidates already in the de-duplicated set were dropped.
- **Deviation 10: other source.** Becker et al. (2025, METR) was known to the authors and was found by neither search nor snowballing. It is counted separately. Peng et al. (2023) surfaced only through snowballing.
- **Second retrieval attempt (2026-11-01).** Publisher routes for pending non-ACM, non-IEEE reports returned nothing new (`code/fetch_pending_routes.py`). ACM HTML returned S0020 only, and S0020 was added.
- **Deviation 11: author verification (2026-11-09 to 2026-11-11).** The authors verified the AI-assisted work by hand (`verification/`). Beyond what the protocol planned, they double-screened a stratified sample of 240 title and abstract decisions and then, because the abstract-stage miss rate was high, independently re-screened all remaining abstract-stage exclusions. Verification sent 18 previously excluded records to full text (15 included, 2 excluded, 1 not retrieved), reversed two full-text decisions (R1536 excluded, R0916 included), retrieved and assessed 6 of the 14 unretrieved reports (S0113 and S0157 included; R0737, R0949, R1098 and S0152 excluded) and corrected exclusion codes. The included set went from 128 to 145 studies. At title and abstract the authors sometimes recorded the failed inclusion criterion instead of an E-code: `I1` means the AI capability criterion fails (no AI in the work studied) and `I5` means the language or publication criterion fails. **S0152** (Matejić et al., 2025) is written in Serbian with an English abstract only, so it fails I5 and is excluded, as R1536 (Portuguese) was; the authors' round-2 decision had been include. Setting code `NR` (not reported) was added for S0062. The 18 studies added in verification did not seed snowballing. Extraction rows for the 18 studies added in verification were produced with AI assistance and checked by the authors: for 8 (S0062, S0113, S0157, R0122, R0916, R1251, R1523, R1572), Claude in Chrome extracted the data from the full texts and an author checked each row; the 10 included in the last round were drafted with AI assistance and checked field by field by the authors. For three Section 4 claims (C011, C019, C024), the same assistant checked the cited passages before the authors decided. Each row's `Status` records how it was produced and who checked it.
- **Deviation 12: research questions as reported in the article.** For the article submitted to PeerJ Computer Science, the authors framed the synthesis around how generative-AI value is measured and reworded the research questions again. The article's questions are: RQ1, how is the value of GenAI adoption in software engineering measured across individual, team, and organizational levels, and how do those measures relate? RQ2, which human-centered mechanisms (verification load, trust calibration, coordination, onboarding, and skill) explain divergence between individual gains and organizational outcomes? RQ3, how far does this evidence reach AIOps and reliability engineering? The searches, eligibility criteria, included studies, extraction and appraisal did not change. The `RQ` column in the extraction and appraisal tables keeps the codes assigned under the earlier wording.

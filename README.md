# The measurement gap in generative-AI adoption: protocol, logs, extraction data and code for a systematic review

Replication package for the systematic review "The Measurement Gap in Generative-AI Adoption: Why Individual Productivity Gains Do Not Become Organizational Outcomes in Software Engineering — A Systematic Review" by Sarthak Saptarshi Bandopadhyay and Krishnendu Chatterjee, submitted to *PeerJ Computer Science*. The review was planned around human-centered AIOps and reported, after synthesis, as a review of how generative-AI value is measured in software engineering, with AIOps as an identified gap (protocol, Deviation 7 onward and the article's Section 3.1). The searches were run on 2026-11-01.

Version 1.1. The data, code and verification records are the same as in version 1.0 apart from the corrections in `CHANGELOG.md`. The code is also kept at https://github.com/krishchat/human-aiops-slr.

Generative AI assisted the searches, scripts, screening, data extraction and quality appraisal, under the authors' supervision. The authors verified that work by hand; their checks and consensus decisions are recorded in `verification/` and applied to the data by `code/apply_verification.py`. The manuscript's Methods section and AI-use statement describe each use.

## Contents

| Path | Contents |
|---|---|
| `protocol/protocol.md` | Research questions, eligibility criteria (E1–E8), sources and deviations |
| `protocol/search_log.csv` | Exact search strings, filters, dates and counts for each database |
| `screening/duplicates_removed_log.csv` | Every duplicate removed (290), with the match type |
| `screening/prescreen_log.csv` | Title and abstract decision, code, reason and basis (`rule`, `title`, `abstract`) for each of the 1,585 records |
| `screening/snowball_prescreen_log.csv` | Decision for each of the 158 snowball candidates |
| `screening/fulltext_screening_log.csv` | Full-text decisions for the 185 reports assessed and the 9 not retrieved |
| `screening/pending_full_text.csv` | The 9 reports not retrieved or assessed |
| `extraction/extraction_table.csv`, `.xlsx` | Data extracted from the 145 included studies (the same table in two formats); `Status` gives each row's verification state. Open the `.xlsx` in Excel: Excel reads IDs such as `2604.26590` in the `.csv` as numbers and drops trailing zeros |
| `extraction/bibliographic_corrections.csv` | The version 1.1 corrections to study labels, identifiers and venues, with the version 1.0 values |
| `extraction/quality_appraisal.csv` | Quality appraisal (Q1–Q6, score, rating) and coding of design, setting, population and outcomes |
| `extraction/quality_appraisal_decisions.txt` | The appraisal decisions, one line per study, with a legend of the codes |
| `evidence/evidence_summary.json` | Counts behind the manuscript's Tables 2 and 3 |
| `prisma/` | PRISMA counts, exclusions by code and stage, and the flow diagram (manuscript Figure 1) |
| `verification/round1/` | Each author's verification workbook (`verification_SSB.xlsx`, `verification_KC.xlsx`), the guide they followed, the merged results and agreement statistics (`round1_numbers.json`) |
| `verification/consensus/` | The two consensus workbooks (round 2 and round 3), the AI-drafted extraction rows for the last 10 includes, and the authors' check of those rows (`final_check_drafted_rows.xlsx`) |
| `verification/pre_verification/` | The logs, extraction table and appraisal decisions before verification, the input to `apply_verification.py` |
| `verification/applied_changes.csv`, `final_numbers.json` | Every change verification made to the data, and the final counts |
| `verification/scripts/` | The script that merged the round-1 workbooks |
| `code/` | Python scripts used to run the review, plus `check_deposit.py`, which checks the deposit automatically (`requirements.txt`; tested on Python 3.9 and 3.12; the pinned matplotlib does not install on Python 3.13 or later) |
| `CHANGELOG.md`, `CITATION.cff`, `LICENSE`, `LICENSE-DATA` | What changed in each version, how to cite, and the licences |

## Codes used in the data

- **Exclusion codes E1–E8** are defined in `protocol/protocol.md`.
- **Appraisal items:** Q1 clear aim, Q2 design suits the aim and is described, Q3 sample and recruitment reported, Q4 analysis procedure reported, Q5 validity threats discussed, Q6 independent of the authors' own tool, team or employer. Y = 1, P = 0.5, N = 0, U = could not be checked. A study scoring 5 or more is High, 3.5 to 4.5 is Medium, and below 3.5 is Low. Any U makes it Unverified.
- **Design, setting, population and outcome codes** are listed at the top of `extraction/quality_appraisal_decisions.txt`.
- **`I1`, `I5` as exclusion codes** (author verification only) mean the record fails that inclusion criterion (protocol, Deviation 11).
- **ID prefixes:** `R` = database record, `S` = snowball candidate, `METR` = the one study from another source.

## Scripts and file locations

The scripts write to a working layout (`data/00_raw` … `data/06_extraction`, `outputs/`) that also holds the paper PDFs, extracted text and abstracts. Those files are not deposited, because they belong to their publishers or authors. The deposited files map to that layout as follows:

| Deposited file | Written by | Working location |
|---|---|---|
| `protocol/search_log.csv` | `write_search_log.py` | `protocol/` |
| `screening/duplicates_removed_log.csv` | `normalize_dedup.py` | `data/02_deduplicated/` |
| `screening/prescreen_log.csv` | `prescreen_rules.py`, `build_screening.py` | `data/03_title_abstract_screening/` |
| `screening/snowball_prescreen_log.csv` | `snowball.py`, `screen_snowball.py` | `data/05_snowballing/` |
| `screening/fulltext_screening_log.csv`, `pending_full_text.csv` | `build_outputs.py` | `data/04_full_text/` |
| `extraction/extraction_table.*` | `extraction_data.py`, `build_outputs.py` | `data/06_extraction/` |
| `extraction/quality_appraisal*` | `build_evidence.py` | `data/06_extraction/` |
| `evidence/evidence_summary.json` | `build_evidence.py` | `outputs/evidence/` |
| `prisma/*` | `build_outputs.py` | `outputs/prisma/` |

After those scripts, `code/apply_verification.py` applies the author verification. It reads only deposited files (`verification/pre_verification/`, `verification/consensus/` and `verification/round1/extraction_verification.csv`) and rewrites the screening logs, extraction and appraisal tables, evidence summary and PRISMA files, so the deposited versions can be regenerated from the deposit alone: `python code/apply_verification.py` (needs pandas, openpyxl and matplotlib).

The searches query live databases, so re-running them returns different counts.

## Checking the deposit

`python code/check_deposit.py --regenerate` checks that the tables agree with each other (the same 145 included studies in every table, one unique `Surname et al. (YYYY)` label per study whose year matches the appraisal, an author check recorded for every extraction row, PRISMA counts that add up, and an evidence summary that matches the appraisal). It then re-runs `apply_verification.py` in a temporary copy and confirms that every deposited output is reproduced. Adding `--references FILE` (BibTeX, or the article's reference list as plain text) also matches every included study to the article's reference list by DOI or arXiv ID and reports any surname or year that differs. Version 1.1 passes all three checks: 145 of 145 studies match the article's references.

## License

Data and documentation: CC BY 4.0 (`LICENSE-DATA`). Code in `code/` and `verification/scripts/`: MIT (`LICENSE`).

## How to cite

Cite the article together with this package. To cite every version, use the concept DOI https://doi.org/10.5281/zenodo.24146310, which always resolves to the latest version. Version 1.0 is https://doi.org/10.5281/zenodo.24146311. `CITATION.cff` gives the citation in machine-readable form.

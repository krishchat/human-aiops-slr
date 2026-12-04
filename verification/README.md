# Author verification records

The authors checked the AI-assisted screening, extraction, appraisal and references by hand, in three rounds. `code/apply_verification.py` applies the result to the deposited data.

| Folder or file | Contents |
|---|---|
| `round1/verification_SSB.xlsx`, `round1/verification_KC.xlsx` | Each author's independent checks: blind title/abstract sample (sheet A), full-text decisions (B), unretrieved reports (C), extraction (D), appraisal (E), references (F) and Section 4 claims (G) |
| `round1/REVIEW_GUIDE.md` | The instructions both authors followed |
| `round1/*.csv`, `round1/round1_numbers.json` | The merged round-1 results and agreement statistics; every disagreement and its consensus decision is in `consensus/consensus_round2.xlsx` |
| `consensus/consensus_round2.xlsx` | Consensus on every disagreement, the 7 sampled records sent to full text, the re-screen of the remaining 52 abstract-stage exclusions, and extraction rows for new includes (sheet J, extracted from the full texts by Claude in Chrome and checked by an author; the cell comment on E2 gives the source) |
| `consensus/consensus_round3.xlsx` | Full-text decisions for the 11 records round 2 sent on, extraction for the 5 round-2 includes (sheet L, extracted from the full texts by Claude in Chrome and checked by an author), the authors' check of the round-2 new-include rows (sheet M), and three claims whose cited passages Claude in Chrome checked before the authors decided (sheet N). Cell comments on L!E1 and N!D1 give the sources |
| `consensus/drafted_extraction_round3_includes.csv` | AI-drafted extraction and appraisal for the 10 studies included in round 3, with the source each was drafted from |
| `consensus/final_check_drafted_rows.xlsx` | The authors' field-by-field check of those 10 drafted rows (210 fields, 11 corrected, with page evidence) |
| `pre_verification/` | The logs, extraction table and appraisal decisions before verification |
| `applied_changes.csv` | Every change verification made to the data |
| `final_numbers.json` | Final PRISMA counts and evidence summary |
| `scripts/merge_verification.py` | The round-1 merge that produced the CSVs and `round1_numbers.json` (it also needs the sheet-A answer key, which is not deposited) |

Reading basis: for every report, the authors read the abstract and the method, sample and results sections, not the whole paper. That is why `Full text read (Y/N)` is N in sheet B.

The answer key for the blind sample (sheet A) is not deposited separately; the recorded decisions it held are in `round1/title_abstract_sample_verification.csv`.

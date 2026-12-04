# Author verification guide

## Why we are doing this

The screening, extraction and appraisal were AI-assisted. This check produces the evidence for the manuscript sentence "the authors verified…". Its results go into the deposit's `verification/` folder.

## Files

- `verification_SSB.xlsx` holds Sarthak's work. `verification_KC.xlsx` holds Krishnendu's.
- Each workbook contains only your own rows, plus the rows marked **Both**.
- Fill the yellow columns. Leave the blue columns as they are.
- `answer_key_DO_NOT_OPEN_until_sheet_A_done.csv` holds the recorded decisions for sheet A. Don't open it, or the screening logs, until both of you have finished sheet A.

## Ground rules

1. Work independently. Don't discuss **Both** rows or sheet A until both workbooks are finished.
2. Judge from the paper and the protocol criteria (E1–E8 in `deposit/human_aiops_slr_data/protocol/protocol.md`). Don't use the AI tool to decide.
3. Fill every yellow cell on every row. Use the dropdowns where they exist. Write corrections as the final value, not as a comment.
4. Put your initials in Reviewer (pre-filled) and the date in Date (YYYY-MM-DD).
5. Keep the file names and column headers unchanged. The merge reads them.

## Sheet by sheet

| Sheet | Rows each | What you check | What you enter |
|---|---|---|---|
| **A_TitleAbstract_blind** | 240, same rows for both | A stratified random sample of the title/abstract stage: 200 database records (40 rule, 80 title-excluded, 40 abstract-excluded, 40 passed) and 40 snowball candidates. The recorded decision is hidden. | `Your decision` (include = send to full text, exclude). If exclude, `Your code` (first matching E-code). Open the link to read the abstract. |
| **B_FullText** | ~97 (65 yours + 32 Both) | Each recorded full-text include/exclude decision | `Full text read` = Y once you have read the paper's method and sample. `Agree` Y/N. If N: `Corrected decision` and `Corrected code / reason`. |
| **C_NotRetrieved** | 7 | The 14 reports never retrieved | Try once more (library, author's site, preprint, email to the author). `Retrieved now` Y/N. If Y: decision, code and reason, plus where you got it. |
| **D_Extraction** | ~77 (51 yours + 26 Both) | Every field of the extraction row against the paper | For each field: `OK` Y/N. If N: the correct value in that field's `corrected` column. |
| **E_Appraisal** | the same ~77 papers as D | Design, setting, population, operations, regulated, Q1–Q6 and outcomes coding | Fill every `Your …` column from the paper, even where you agree. Then `Agree with all` Y/N. |
| **F_References** | ~79 | Every reference in the main list and in the included-studies list | `Correct` Y/N. If N: the full corrected reference. |
| **G_ManuscriptClaims** | 16 | Every Section 4 sentence that cites an included study | `Supported` Y/N, where in the paper (page, table or figure), and corrected wording if needed |

Sheets D and E cover the same papers. Do both in one sitting per paper. The four studies rated Unverified (R0014, R0027, R0034, R0154) need their full text found first.

## Codes for sheet E

- **Design:** EXP experiment · FIELD field or longitudinal study with measured data · SURV survey · QUAL interviews, focus groups or observation · MIX mixed methods · ART repository or public-post analysis · REP experience report or self-evaluated case
- **Setting:** COMPANY one organization · MULTI several organizations · ONLINE open recruitment · OSS public repositories · LAB lab study
- **Population:** PRO practitioners · MIXED includes students or non-practitioners · PUBLIC authors of public artifacts
- **Operations:** Y studies operations directly · P in part · N no. **Regulated:** Y regulated or safety-critical · N no or not stated
- **Q1–Q6:** Y yes, P partly, N no.
  - Q1: clear aim
  - Q2: design suits the aim and is described
  - Q3: sample and recruitment reported
  - Q4: analysis procedure reported
  - Q5: validity threats or limitations discussed
  - Q6: independent of the authors' own tool, team or employer
- **Outcomes:** join with `+`, for example `TRUST+ADOPT`. SPEED · ACTIVITY · DELIVERY · QUALITY · VERIFY · PERCEIVED · TRUST · ADOPT · EXPER · COORD

## What to return

Round 1: both filled workbooks, saved back into this folder under the same names.

Round 2: I merge them and produce `disagreements.xlsx`. It lists every **Both** row and sheet-A record where you two disagree, or where either of you disagrees with the recorded value. You meet, agree a consensus value for each row, and fill one `Consensus` column. That consensus is final.

## What the merge produces (goes into the deposit's `verification/`)

- `verification_summary.md` with:
  - **Sheet A:** Cohen's kappa between the two authors, and each author's agreement with the recorded decisions, by stratum
  - **Sheets B and E:** agreement on the Both rows, and the number of recorded decisions changed
  - **Sheet D:** error rate per field and the number of rows corrected
  - **Sheet F:** references corrected
  - **Sheet G:** claims corrected
- `fulltext_verification.csv`, `extraction_verification.csv`, `appraisal_verification.csv`, `reference_corrections.csv`: one row per checked item, with reviewer, value and consensus
- The deposit updated to the consensus values:
  - extraction `Status` set to `AI-assisted extraction; verified by SSB` (or KC, or `SSB and KC`)
  - Tables 2 and 3, the PRISMA counts and Figure 1 regenerated if any decision or code changed
- The sentences for Methods and Threats to Validity, with the real numbers filled in

## Time estimate (each)

| Sheet | Estimate |
|---|---|
| A | ~3 h |
| B | ~5 h (skim each paper's method and sample) |
| D + E | ~6 h |
| F | ~2 h |
| G | ~1 h |

Roughly 2–3 working days each.

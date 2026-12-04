# Changelog

## 1.1 (2026-12)

Bibliographic corrections, documentation and checks. No screening decision, extraction value, appraisal item, rating or PRISMA count changed, so the author verification records of version 1.0 still apply unchanged. `code/check_deposit.py --regenerate` confirms this by regenerating every deposited table from `verification/` alone.

- **Study labels and identifiers aligned with the article's reference list.** Eight labels used a year or surname that differed from the published version cited in the article. Same-year studies with the same first-author surname now carry a/b suffixes in reference-list order. Two preprint identifiers were replaced by the published DOI, and two venues were updated. All 22 changes, with their version 1.0 values, are in `extraction/bibliographic_corrections.csv`, and are applied by `code/apply_verification.py` (`LABEL_FIX`, `ID_FIX`).
  - Year: Tufano et al. 2024 → 2025; Tabarsi et al. 2025 → 2026; Schmitt et al. 2024 → 2025; Johnson et al. 2025 → 2026; Khati et al. 2025 → 2026; Lambiase et al. (IST) 2025 → 2026; Sergeyuk et al. 2024 → 2025.
  - Surname: Montes and Khojah → Martinez Montes and Khojah (2025).
  - Suffixes: Alami, Chen, Gao, Khojah and Li et al. (2026a/2026b).
  - Identifiers: Tufano et al. (2025) → 10.1109/icse55347.2025.00060; Khojah et al. (2026b) → 10.1145/3832783.3834423 (ASE). Venues: Khojah et al. (2026b) ASE; Schmitt et al. (2025) ICIS.
- **Values that follow from those labels:** the `Year` column of `extraction/quality_appraisal.csv` for six studies, and the `Preprint` flag of Khojah et al. (2026b). In `evidence/evidence_summary.json`, `preprints` goes from 18 to 17 and `since_2025` from 105 to 107. The article reports neither count.
- **New:** `code/check_deposit.py` (automated consistency, regeneration and reference checks), `CHANGELOG.md`, `CITATION.cff`, `LICENSE` (MIT, code), `LICENSE-DATA` (CC BY 4.0, data and documentation).
- **Documentation:** the README names the article's title and journal (PeerJ Computer Science) and the GitHub repository; the protocol notes the submission journal and adds Deviation 12 (the research questions as worded in the article). The tested Python versions are stated.

## 1.0 (2026-11-11)

First release: https://doi.org/10.5281/zenodo.24146311

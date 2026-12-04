"""Turn the appraisal decisions into a per-study table and the evidence summaries used in the manuscript."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import EXTRACTION, OUTPUTS

DECISIONS = EXTRACTION / "quality_appraisal_decisions.txt"
SCORE = {"Y": 1.0, "P": 0.5, "N": 0.0, "U": 0.0}
MEASURED = {"SPEED", "ACTIVITY", "DELIVERY", "QUALITY"}
PUBLISHED_AS = {"R0755": "2025"}  # extracted from the preprint, cited through the published version
DESIGNS = {"EXP": "Controlled experiment or randomized trial", "FIELD": "Field or longitudinal study with measured data", "SURV": "Survey",
           "QUAL": "Interviews, focus groups, or observation", "MIX": "Mixed methods", "ART": "Analysis of repositories or public posts", "REP": "Experience report or self-evaluated case"}
OUTCOMES = {"ADOPT": "Adoption or patterns of use", "PERCEIVED": "Perceived productivity or usefulness", "TRUST": "Trust or reliance", "EXPER": "Experience, wellbeing, identity, or cognitive load",
            "QUALITY": "Measured code quality or security", "VERIFY": "Review or verification work", "SPEED": "Measured task time", "ACTIVITY": "Measured activity or throughput",
            "COORD": "Coordination or collaboration", "DELIVERY": "Delivery or operations metrics"}


def rating(scores):
    if "U" in scores:
        return "Unverified"
    total = sum(SCORE[s] for s in scores)
    return "High" if total >= 5 else "Medium" if total >= 3.5 else "Low"


def main():
    rows = {r["ID"]: r for r in csv.DictReader(open(EXTRACTION / "extraction_table.csv", encoding="utf-8"))}
    table = []
    for line in DECISIONS.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        i, design, setting, population, ops, regulated, scores, outcomes = line.split("|")
        r = rows[i]
        table.append({"ID": i, "Study": r["Study (author, year)"], "Design": design, "Setting": setting, "Population": population, "Operations": ops, "Regulated": regulated,
                      **{f"Q{n + 1}": s for n, s in enumerate(scores)}, "Score": sum(SCORE[s] for s in scores), "Rating": rating(scores), "Outcomes": outcomes,
                      "Preprint": "Yes" if "arXiv" in r["Venue / type"] and i not in PUBLISHED_AS else "No", "RQ": r["RQ"], "Year": PUBLISHED_AS.get(i, r["Study (author, year)"].rsplit("(", 1)[1][:4])})
    missing, extra = set(rows) - {t["ID"] for t in table}, {t["ID"] for t in table} - set(rows)
    if missing or extra:
        raise SystemExit(f"appraisal does not match extraction: missing {missing}, extra {extra}")

    with open(EXTRACTION / "quality_appraisal.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)

    out = OUTPUTS / "evidence"
    out.mkdir(parents=True, exist_ok=True)
    outcome_counts = Counter(o for t in table for o in t["Outcomes"].split("+"))
    summary = {
        "n": len(table),
        "design": {DESIGNS[k]: {"n": sum(t["Design"] == k for t in table), **{a: sum(t["Design"] == k and t["Rating"] == a for t in table) for a in ("High", "Medium", "Low", "Unverified")}} for k in DESIGNS},
        "rating": Counter(t["Rating"] for t in table),
        "outcomes": {OUTCOMES[k]: outcome_counts[k] for k in sorted(OUTCOMES, key=lambda k: -outcome_counts[k])},
        "any_measured": sum(bool(MEASURED & set(t["Outcomes"].split("+"))) for t in table),
        "only_perceived_or_experience": sum(not (MEASURED | {"VERIFY"}) & set(t["Outcomes"].split("+")) for t in table),
        "population": Counter(t["Population"] for t in table), "setting": Counter(t["Setting"] for t in table),
        "operations": Counter(t["Operations"] for t in table), "regulated": sum(t["Regulated"] == "Y" for t in table),
        "preprints": sum(t["Preprint"] == "Yes" for t in table), "since_2025": sum(int(t["Year"]) >= 2025 for t in table),
        "items_yes": {f"Q{n}": sum(t[f"Q{n}"] == "Y" for t in table) for n in range(1, 7)},
        "items_not_independent": sum(t["Q6"] in "PN" for t in table),
        "low": [t["Study"] for t in table if t["Rating"] == "Low"], "unverified": [t["Study"] for t in table if t["Rating"] == "Unverified"],
    }
    (out / "evidence_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

"""Merge rule, title-read and abstract-read decisions into one log."""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DEDUP, SCREENING, read_json, write_json

REASONS = {"E1": "outside software engineering or IT operations", "E2": "technique or tool paper; no human-centered finding",
           "E3": "education or students only", "E4": "secondary study; kept as snowball seed",
           "E5": "opinion, vision, framework or position paper without primary data", "E6": "wrong publication type"}
SECONDARY = re.compile(r"systematic|literature review|\breview\b|\bsurvey of\b|\bsurvey on\b|a survey\b|mapping study|"
                       r"bibliometric|scoping|\bsok\b|state of the art|roadmap|landscape", re.I)
EDUCATION = re.compile(r"\beducation|students?\b|curricul|classroom|\bcourse|teaching|learners?\b|undergraduate|pedagog|"
                       r"higher education|assessment and feedback", re.I)
OPINION = re.compile(r"vision|keynote|workshop|proceedings|summary of|report on|manifesto|preface|editorial|perspective|"
                     r"the future|agenda|letter to|position paper|thoughts", re.I)
OFF_DOMAIN = re.compile(r"health|clinical|medical|patient|cancer|financ|bank|fraud|insur|legal|law\b|agricultur|vehicle|"
                        r"driving|drone|smart grid|energy|power grid|manufactur|cyber|threat|intrusion|malware|phishing|"
                        r"deepfake|zero.trust|iot\b|6g|network|blockchain|marketing|accounting|audit|govern|tourism|"
                        r"e-commerce|retail|industrial anomaly|image", re.I)


def load_abstract_decisions():
    decisions = {}
    for line in (SCREENING / "abstract_decisions.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            code, ids = line.split(":", 1)
            for i in ids.split():
                decisions[f"R{int(i):04d}"] = code.strip()
    return decisions


def title_code(r):
    """Assign a reason to records excluded from their title. The title read decided; this only labels why."""
    title = r["title"]
    if SECONDARY.search(title):
        return "E4"
    if EDUCATION.search(title):
        return "E3"
    if OPINION.search(title):
        return "E5"
    if OFF_DOMAIN.search(title):
        return "E1"
    return "E2"


def ris_entry(r):
    kind = "CONF" if r["kind"] in ("C", "conference-paper") else "JOUR"
    lines = [f"TY  - {kind}", f"TI  - {r['title']}", f"ID  - {r['record_id']}"]
    lines += [f"AU  - {a}" for a in r["authors"]]
    if r["year"]:
        lines.append(f"PY  - {r['year']}")
    if r["venue"]:
        lines.append(f"JO  - {r['venue']}")
    if r["doi"]:
        lines.append(f"DO  - {r['doi']}")
    if r["abstract"]:
        lines.append("AB  - " + " ".join(r["abstract"].split()))
    lines.append("ER  - ")
    return "\n".join(lines)


def main():
    records = read_json(DEDUP / "deduplicated_records.json")
    rules = read_json(SCREENING / "rule_decisions.json")
    read = load_abstract_decisions()
    rows = []
    for r in records:
        rid = r["record_id"]
        if rid in rules:
            d = rules[rid]
            row = {"decision": "exclude", "code": d["code"], "reason": d["reason"], "basis": "rule"}
        elif rid in read:
            code = read[rid]
            row = {"decision": "include_for_full_text" if code == "INCLUDE" else "exclude", "code": code,
                   "reason": "" if code == "INCLUDE" else REASONS[code], "basis": "abstract"}
        else:
            code = title_code(r)
            row = {"decision": "exclude", "code": code, "reason": REASONS[code], "basis": "title"}
        rows.append({"record_id": rid, "title": r["title"], "year": r["year"], "venue": r["venue"], "doi": r["doi"],
                     "arxiv_id": r["arxiv_id"], "sources": ";".join(r["sources"]), **row})
    with open(SCREENING / "prescreen_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    write_json(SCREENING / "included_for_full_text.json",
               [r for r, row in zip(records, rows) if row["decision"] != "exclude"])
    print("records", len(rows), "included", sum(x["decision"] != "exclude" for x in rows))
    print("by basis", Counter(x["basis"] for x in rows))
    print("exclusion codes", sorted(Counter(x["code"] for x in rows if x["decision"] == "exclude").items()))


if __name__ == "__main__":
    main()

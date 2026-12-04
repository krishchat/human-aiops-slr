"""First pre-screening pass: apply only the mechanical exclusions. Everything else goes to reading."""
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DEDUP, SCREENING, read_json, write_json

BAD_KINDS = {"book-chapter", "dissertation", "dataset", "B", "book", "report", "editorial", "software",
             "reference-entry", "other", "Data and Artifacts", "paratext", "letter", "erratum", "peer-review"}
REPOSITORIES = re.compile(r"zenodo|ssrn|figshare|research square|preprints\.org|techrxiv|osf|authorea|"
                          r"qeios|engrxiv|hal \(|book series|ebooks", re.I)
REPOSITORY_DOIS = re.compile(r"^10\.(5281|2139|6084|21203|20944|31219|36227|22541|32388|31224)/", re.I)
SE_OPS = re.compile(r"software|developer|programm|coding|code\b|codebase|devops|devsecops|\bsre\b|site reliability|"
                    r"aiops|it operations|incident|anomaly detection|root cause|observability|microservice|cloud|"
                    r"copilot|engineer|mlops|llmops|kubernetes|deployment|repositor|pull request|github|agile|scrum", re.I)


def rule(r):
    text = f"{r['title']} {r['abstract']}"
    if r["kind"] in BAD_KINDS:
        return "E6", f"publication type: {r['kind']}"
    if not r["arxiv_id"] and (REPOSITORIES.search(r["venue"]) or REPOSITORY_DOIS.match(r["doi"])):
        return "E6", f"non-arXiv repository or book series: {r['venue'] or r['doi']}"
    if not SE_OPS.search(text):
        return "E1", "no software engineering or IT operations vocabulary in title or abstract"
    return None


def main():
    records = read_json(DEDUP / "deduplicated_records.json")
    decided, to_read = {}, []
    for r in records:
        result = rule(r)
        if result:
            decided[r["record_id"]] = {"decision": "exclude", "code": result[0], "reason": result[1], "basis": "rule"}
        else:
            to_read.append(r)
    write_json(SCREENING / "rule_decisions.json", decided)
    write_json(SCREENING / "to_read.json", to_read)
    print("rule-excluded", len(decided), Counter(d["code"] for d in decided.values()), "to read", len(to_read))
    print("to_read with no abstract", sum(not r["abstract"] for r in to_read))


if __name__ == "__main__":
    main()

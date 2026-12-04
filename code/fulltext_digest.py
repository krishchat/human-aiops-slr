"""Pull the abstract plus method and sample sentences from each retrieved full text, for assessment and extraction."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FULLTEXT, SCREENING, read_json

SAMPLE = re.compile(r"\b(\d[\d,]*|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty)\s+"
                    r"(?:\w+[- ]){0,3}?(participants?|respondents?|developers?|engineers?|practitioners?|interview(?:s|ees)?|"
                    r"professionals?|students?|companies|organi[sz]ations|teams?|conversations|pull requests|repositories|employees)\b", re.I)
METHOD = re.compile(r"\b(we (?:conducted|surveyed|interviewed|performed|ran|carried out|collected|analy[sz]ed)|"
                    r"randomi[sz]ed|controlled (?:experiment|trial)|semi-structured|grounded theory|thematic analysis|"
                    r"difference-in-differences|case study)\b", re.I)


def sentences(text):
    text = re.sub(r"-\n", "", text)
    text = re.sub(r"\s+", " ", text)
    return re.split(r"(?<=[.?!])\s+(?=[A-Z])", text)


def pick(text, limit=3):
    found, seen = [], set()
    # Skip the reference list so sample sizes come from this study.
    cut = re.search(r"\bREFERENCES\b|\bReferences\b(?!\s*\[)", text[len(text) // 2:])
    if cut:
        text = text[:len(text) // 2 + cut.start()]
    for s in sentences(text)[:400]:
        if 30 < len(s) < 280 and SAMPLE.search(s) and METHOD.search(s) and s[:40] not in seen:
            found.append(s)
            seen.add(s[:40])
        if len(found) >= limit:
            break
    return found


def main():
    records = {r["record_id"]: r for r in read_json(SCREENING / "included_for_full_text.json")}
    status = read_json(FULLTEXT / "retrieval_status.json")
    only = set(sys.argv[1:])
    for s in status:
        rid = s["record_id"]
        if s["status"] != "retrieved" or (only and rid not in only):
            continue
        r = records[rid]
        text = (FULLTEXT / "text" / f"{rid}.txt").read_text(encoding="utf-8")
        print(f"## {rid[1:]} | {r['year']} | {r['venue'][:30]} | {r['authors'][0] if r['authors'] else '?'} | pp{s['pages']} | {r['title'][:80]}")
        print("ABS:", " ".join(r["abstract"].split())[:900] or text[:600].replace("\n", " "))
        for line in pick(text):
            print(" M:", line)


if __name__ == "__main__":
    main()

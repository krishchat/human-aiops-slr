"""Record the AI-assisted pre-screen of snowball candidates (title, then abstract) using the protocol's criteria."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import SNOWBALL, read_json, write_json

PASS = [10, 13, 16, 18, 20, 21, 25, 28, 29, 30, 31, 32, 34, 35, 37, 38, 40, 41, 44, 45, 46, 48, 54, 55, 57, 58, 59, 60, 61,
        66, 68, 69, 73, 74, 79, 80, 84, 85, 87, 90, 91, 96, 98, 99, 100, 103, 107, 112, 113, 114, 115, 119, 123, 125, 128,
        130, 131, 132, 133, 135, 138, 140, 141, 143, 147, 150, 151, 152, 154, 156, 157]
EXCLUDE = {
    "E1": [1, 2, 3, 4, 5, 6, 7, 9, 15, 19, 22, 26, 27, 33, 36, 43, 56, 64, 67, 72, 76, 83, 86, 97, 104, 108, 110, 111, 129,
           149, 155, 158],
    "E2": [12, 14, 42, 47, 50, 52, 70, 78, 81, 89, 93, 102, 116, 120, 121, 122, 124, 134, 136, 139, 148, 153],
    "E3": [39, 51, 53, 82, 88, 95, 106, 118, 126, 127, 137],
    "E4": [8, 11, 23, 24, 49, 65, 92, 117, 142, 144],
    "E5": [17, 62, 63, 71, 75, 94, 101, 105, 109, 146],
    "E6": [145],
    "E8": [77],
}
NOTES = {77: "SSRN version of S0074", 3: "also before the 2015 limit", 42: "builders of prompt-powered software, not AI assistance for their work",
         52: "builders of product copilots, not AI assistance for their work", 93: "hot fixing practice; AI is not the focus",
         139: "motivation theory; AI is not the focus", 120: "platform comparison; no human-centered finding"}
READ_ABSTRACT = set(PASS) | {42, 52, 62, 77, 93, 97, 106, 120, 137, 139, 145}


def main():
    cands = read_json(SNOWBALL / "snowball_candidates.json")
    code = {n: c for c, ns in EXCLUDE.items() for n in ns}
    rows = []
    for c in cands:
        n = int(c["snowball_id"][1:])
        if (n in code) == (n in PASS):
            raise SystemExit(f"S{n:04d} must be in exactly one list")
        rows.append({"snowball_id": c["snowball_id"], "route": c["route"], "doi": c["doi"], "year": c["year"], "title": c["title"],
                     "decision": "pass_to_full_text" if n in PASS else "exclude", "code": code.get(n, ""),
                     "basis": "abstract" if n in READ_ABSTRACT else "title", "note": NOTES.get(n, "") or ("no abstract in OpenAlex" if not c["abstract"] else "")})
    with open(SNOWBALL / "snowball_prescreen_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    write_json(SNOWBALL / "passed_for_full_text.json", [c for c in cands if int(c["snowball_id"][1:]) in PASS])
    print("candidates", len(rows), "pass", len(PASS), {k: len(v) for k, v in EXCLUDE.items()})


if __name__ == "__main__":
    main()

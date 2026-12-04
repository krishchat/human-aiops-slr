"""Write protocol/search_log.csv: the exact string, date and count for every database run."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, ROOT, read_json

DATE = "2026-11-01"
ACM_EXACT = ('Abstract:("AIOps" OR "AI for IT operations" OR "generative AI" OR "large language model" OR "copilot") AND '
             'Abstract:("software engineering" OR "site reliability" OR "incident" OR "anomaly detection" OR "developer productivity") AND '
             'Abstract:("trust" OR "human-centered" OR "oversight" OR "adoption")')
ACM_USED = ACM_EXACT.replace('"large language model" OR', '"large language model" OR "large language models" OR')
IEEE_EXACT = ('("All Metadata":"AIOps" OR "All Metadata":"generative AI" OR "All Metadata":"large language model" OR "All Metadata":"copilot") AND '
              '("All Metadata":"software engineering" OR "All Metadata":"site reliability" OR "All Metadata":"anomaly detection" OR "All Metadata":"developer productivity") AND '
              '("All Metadata":"trust" OR "All Metadata":"human-centered" OR "All Metadata":"oversight" OR "All Metadata":"adoption")')
IEEE_USED = IEEE_EXACT.replace('"All Metadata":"large language model" OR', '"All Metadata":"large language model" OR "All Metadata":"large language models" OR')


def latest(folder, prefix):
    return read_json(sorted((RAW / folder).glob(f"{prefix}_*.json"))[-1])


def main():
    arxiv, openalex, dblp = latest("arxiv", "arxiv"), latest("scopus_substitute", "openalex"), latest("scopus_substitute", "dblp")
    rows = [
        ("ACM Digital Library", "guide string, exact (logged only)", ACM_EXACT, "Publication date 2015-2026", 63, "No"),
        ("ACM Digital Library", "plural added (used)", ACM_USED, "Publication date 2015-2026", 130, "Yes"),
        ("IEEE Xplore", "guide string, exact (logged only)", IEEE_EXACT, "Year 2015-2026", 297, "No"),
        ("IEEE Xplore", "plural added (used)", IEEE_USED, "Year 2015-2026", 558, "Yes"),
        ("arXiv", "guide string in API syntax (used)", arxiv["query"], "cs.SE or cs.HC; abstract field; submitted 2015 onward", arxiv["total_reported"], "Yes"),
        ("OpenAlex (Scopus substitute)", "guide's Scopus string, title and abstract (used)", openalex["filter"], "2015 onward; English", openalex["total_reported"], "Yes"),
        ("DBLP (Scopus substitute)", "guide's fallback, 100 title-word combinations (used)", dblp["query"], "Title metadata only", dblp["total_reported"], "Yes"),
        ("Scopus", "not run", "TITLE-ABS-KEY string in the guide", "No institutional access", "", "No"),
    ]
    path = ROOT / "protocol" / "search_log.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["database", "variant", "exact_string", "filters", "records_returned", "counted_in_prisma", "run_date"])
        for row in rows:
            w.writerow([*row[:3], row[3], row[4], row[5], DATE if row[1] != "not run" else ""])
    print("wrote", path)


if __name__ == "__main__":
    main()

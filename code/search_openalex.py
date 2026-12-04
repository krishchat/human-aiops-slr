"""Scopus substitute candidate: run the guide's Scopus string against OpenAlex title and abstract search."""
import datetime as dt
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, get_json, openalex_abstract, quote, write_json

QUERY = ('("AIOps" OR "AI for IT operations" OR "generative AI" OR "large language model" OR "copilot") AND '
         '("software engineering" OR "site reliability" OR "incident" OR "anomaly detection" OR "developer productivity") AND '
         '("trust" OR "human-centered" OR "oversight" OR "adoption")')
FILTER = f"title_and_abstract.search:{QUERY},from_publication_date:2015-01-01,language:en"
BASE = "https://api.openalex.org/works?filter=" + quote(FILTER)


def main():
    count_only = "--count" in sys.argv
    first = get_json(BASE + "&per-page=1")
    time.sleep(1.2)  # OpenAlex limits queries with many boolean operators to one request per second
    total = first["meta"]["count"]
    print("OpenAlex count:", total)
    if count_only:
        return
    records, page_no = [], 1
    while len(records) < total:
        page = get_json(BASE + f"&per-page=200&page={page_no}&sort=publication_date:asc")
        if not page["results"]:
            break
        for w in page["results"]:
            source = (w.get("primary_location") or {}).get("source") or {}
            records.append({
                "openalex_id": w["id"], "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
                "title": w.get("title") or "", "year": w.get("publication_year"), "type": w.get("type"),
                "venue": source.get("display_name"),
                "authors": [a["author"]["display_name"] for a in w.get("authorships", [])],
                "abstract": openalex_abstract(w.get("abstract_inverted_index")),
                "cited_by": w.get("cited_by_count"),
                "oa_url": (w.get("open_access") or {}).get("oa_url"),
            })
        page_no += 1
        print(len(records), "/", total, flush=True)
        time.sleep(1.2)
    write_json(RAW / "scopus_substitute" / f"openalex_{dt.date.today()}.json",
               {"query": QUERY, "filter": FILTER, "run_at": dt.datetime.now().isoformat(),
                "total_reported": total, "records": records})


if __name__ == "__main__":
    main()

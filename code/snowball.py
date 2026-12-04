"""One round of snowballing from the included studies, using OpenAlex.

Backward: references cited by at least MIN_SHARED included studies.
Forward: works citing an included study whose title or abstract mention developers or software plus a human-centered term.
Candidates already in the de-duplicated set are dropped.
"""
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DEDUP, FULLTEXT, SNOWBALL, get_json, openalex_abstract, quote, read_json, write_json
from normalize_dedup import norm_title

MIN_SHARED = 3
SELECT = "id,doi,title,publication_year,type,primary_location,authorships,abstract_inverted_index,referenced_works,cited_by_count"
FORWARD_TERMS = ('("developer" OR "software engineer" OR "software engineering") AND '
                 '("trust" OR "adoption" OR "interview" OR "survey" OR "controlled experiment")')


def api(params):
    time.sleep(1.2)
    return get_json("https://api.openalex.org/works?" + params)


def included_ids():
    ids = []
    for line in (FULLTEXT / "fulltext_decisions.txt").read_text().splitlines():
        if line and not line.startswith("#") and line.split("|")[1] == "include":
            ids.append(f"R{int(line.split('|')[0]):04d}")
    return ids


def resolve_seeds(records):
    """Find each seed's OpenAlex work by DOI, falling back to the arXiv DOI."""
    dois = {}
    for r in records:
        doi = r["doi"] or (f"10.48550/arxiv.{r['arxiv_id']}" if r["arxiv_id"] else "")
        if doi:
            dois[doi] = r["record_id"]
    works, keys = [], list(dois)
    for i in range(0, len(keys), 50):
        flt = "doi:" + "|".join(keys[i:i + 50])
        works += api("per-page=50&select=id,doi,referenced_works&filter=" + quote(flt))["results"]
    return works


def candidate(w, route):
    source = (w.get("primary_location") or {}).get("source") or {}
    return {"openalex_id": w["id"], "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower(),
            "title": w.get("title") or "", "year": w.get("publication_year"), "type": w.get("type"),
            "venue": source.get("display_name") or "",
            "authors": [a["author"]["display_name"] for a in w.get("authorships", [])],
            "abstract": openalex_abstract(w.get("abstract_inverted_index")),
            "cited_by": w.get("cited_by_count"), "route": route}


def main():
    all_records = read_json(DEDUP / "deduplicated_records.json")
    by_id = {r["record_id"]: r for r in all_records}
    seeds = [by_id[i] for i in included_ids()]
    works = resolve_seeds(seeds)
    print("seeds", len(seeds), "resolved", len(works))

    counts = Counter(ref for w in works for ref in w.get("referenced_works", []))
    shared = [ref for ref, n in counts.items() if n >= MIN_SHARED]
    print("unique references", len(counts), "shared by", MIN_SHARED, "or more:", len(shared))
    cands = {}
    short = [s.rsplit("/", 1)[-1] for s in shared]
    for i in range(0, len(short), 50):
        for w in api("per-page=50&select=" + SELECT + "&filter=" + quote("openalex:" + "|".join(short[i:i + 50])))["results"]:
            cands[w["id"]] = candidate(w, f"backward:{counts[w['id']]}")

    seed_ids = [w["id"].rsplit("/", 1)[-1] for w in works]
    forward = 0
    for i in range(0, len(seed_ids), 50):
        flt = f"cites:{'|'.join(seed_ids[i:i + 50])},title_and_abstract.search:{FORWARD_TERMS},from_publication_date:2022-01-01,language:en"
        page, seen = 1, 0
        while page <= 5:  # five pages of 200, ranked by citations; keeps the request budget bounded
            data = api(f"per-page=200&page={page}&sort=cited_by_count:desc&select={SELECT}&filter=" + quote(flt))
            for w in data["results"]:
                cands.setdefault(w["id"], candidate(w, "forward"))
            seen += len(data["results"])
            if seen >= data["meta"]["count"] or not data["results"]:
                break
            page += 1
        forward += seen
        print("forward batch", i, "count", data["meta"]["count"], flush=True)

    known_dois = {r["doi"] for r in all_records if r["doi"]}
    known_titles = {norm_title(r["title"]) for r in all_records}
    new = [c for c in cands.values() if c["doi"] not in known_dois and norm_title(c["title"]) not in known_titles]
    for n, c in enumerate(sorted(new, key=lambda x: -(x["cited_by"] or 0)), 1):
        c["snowball_id"] = f"S{n:04d}"
    write_json(SNOWBALL / "snowball_candidates.json", sorted(new, key=lambda x: x["snowball_id"]))
    print("candidates", len(cands), "new after removing known", len(new), "forward hits", forward)


if __name__ == "__main__":
    main()

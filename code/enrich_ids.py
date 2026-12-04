"""Fetch full metadata for records captured only as DOI lists (IEEE, ACM).

Order: OpenAlex (batch by DOI), then Crossref and Semantic Scholar for any abstract still missing.
Usage: enrich_ids.py <input.psv> <output.json>
Input lines: article_id|doi|year|type[|title]
"""
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import get_json, openalex_abstract, quote, write_json


def load(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            parts = line.split("|", 4)
            rows.append({"article_id": parts[0], "doi": parts[1].lower(), "year": parts[2], "kind": parts[3],
                         "title": parts[4] if len(parts) > 4 else "", "abstract": "", "authors": [], "venue": ""})
    return rows


def from_openalex(rows):
    by_doi = {r["doi"]: r for r in rows if r["doi"]}
    dois = list(by_doi)
    for i in range(0, len(dois), 50):
        chunk = dois[i:i + 50]
        flt = "doi:" + "|".join(chunk)
        data = get_json("https://api.openalex.org/works?per-page=50&filter=" + quote(flt))
        for w in data["results"]:
            r = by_doi.get((w.get("doi") or "").replace("https://doi.org/", "").lower())
            if r:
                source = (w.get("primary_location") or {}).get("source") or {}
                r["title"] = r["title"] or w.get("title") or ""
                r["abstract"] = openalex_abstract(w.get("abstract_inverted_index"))
                r["authors"] = [a["author"]["display_name"] for a in w.get("authorships", [])]
                r["venue"] = source.get("display_name") or ""
                r["oa_url"] = (w.get("open_access") or {}).get("oa_url")
                r["cited_by"] = w.get("cited_by_count")
        print("openalex", min(i + 50, len(dois)), "/", len(dois), flush=True)
        time.sleep(0.3)


def from_crossref(rows):
    for r in rows:
        if r["doi"] and not (r["title"] and r["abstract"]):
            try:
                m = get_json("https://api.crossref.org/works/" + quote(r["doi"]), retries=2)["message"]
            except Exception:
                continue
            r["title"] = r["title"] or " ".join(m.get("title") or [])
            r["venue"] = r["venue"] or " ".join(m.get("container-title") or [])
            r["authors"] = r["authors"] or [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", [])]
            r["abstract"] = re.sub(r"<[^>]+>", " ", m.get("abstract") or "").strip()
            time.sleep(0.1)


def from_title_search(rows):
    """DOI-less IEEE records keep their title; look up the abstract by exact title."""
    for r in rows:
        if not r["abstract"] and not r["doi"] and r["title"]:
            flt = "title.search:" + re.sub(r"[^\w\s-]", " ", r["title"])
            try:
                for w in get_json("https://api.openalex.org/works?per-page=3&filter=" + quote(flt), retries=2)["results"]:
                    if (w.get("title") or "").strip().lower() == r["title"].strip().lower():
                        r["abstract"] = openalex_abstract(w.get("abstract_inverted_index"))
                        r["authors"] = [a["author"]["display_name"] for a in w.get("authorships", [])]
                        r["doi"] = (w.get("doi") or "").replace("https://doi.org/", "").lower()
                        break
            except Exception:
                pass
            time.sleep(0.3)


def from_semantic_scholar(rows):
    for r in rows:
        if r["doi"] and not r["abstract"]:
            try:
                d = get_json(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{quote(r['doi'])}?fields=abstract,title",
                             retries=2)
                r["abstract"] = d.get("abstract") or ""
                r["title"] = r["title"] or d.get("title") or ""
            except Exception:
                pass
            time.sleep(1.5)


def main():
    rows = load(sys.argv[1])
    from_openalex(rows)
    from_crossref(rows)
    from_title_search(rows)
    from_semantic_scholar(rows)
    write_json(Path(sys.argv[2]), rows)
    print("records", len(rows), "missing title", sum(not r["title"] for r in rows),
          "missing abstract", sum(not r["abstract"] for r in rows))


if __name__ == "__main__":
    main()

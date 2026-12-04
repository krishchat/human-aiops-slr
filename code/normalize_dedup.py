"""Combine every source into one schema, then de-duplicate by DOI, arXiv id and fuzzy title.

Writes the per-source counts and the de-duplicated set, recording which sources found each record.
"""
import csv
import glob
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DEDUP, NORMALIZED, RAW, read_json, write_json
from rapidfuzz import fuzz

TITLE_MATCH = 95
ARXIV_DOI = re.compile(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})", re.I)


def norm_title(title):
    t = unicodedata.normalize("NFKD", title or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()


def record(source, source_id, title, abstract, year, venue, kind, authors, doi="", arxiv_id="", oa_url=""):
    doi = (doi or "").lower().strip()
    match = ARXIV_DOI.match(doi)
    if match:
        arxiv_id = arxiv_id or match.group(1)
    return {"source": source, "source_id": source_id, "title": (title or "").strip().rstrip("."),
            "abstract": abstract or "", "year": str(year or ""), "venue": venue or "", "kind": kind or "",
            "authors": authors or [], "doi": doi, "arxiv_id": re.sub(r"v\d+$", "", arxiv_id or ""),
            "oa_url": oa_url or ""}


def load_all():
    rows = []
    for r in read_json(RAW / "ieee" / "ieee_enriched_2026-11-01.json"):
        rows.append(record("IEEE", r["article_id"], r["title"], r["abstract"], r["year"], r["venue"], r["kind"],
                           r["authors"], r["doi"], oa_url=r.get("oa_url")))
    for r in read_json(RAW / "acm" / "acm_enriched_2026-11-01.json"):
        rows.append(record("ACM", r["doi"], r["title"], r["abstract"], r["year"], r["venue"], "", r["authors"],
                           r["doi"], oa_url=r.get("oa_url")))
    for r in read_json(Path(glob.glob(str(RAW / "arxiv" / "arxiv_*.json"))[0]))["records"]:
        rows.append(record("arXiv", r["arxiv_id"], r["title"], r["abstract"], r["published"][:4], r["journal_ref"],
                           "preprint", r["authors"], r["doi"], r["arxiv_id"],
                           f"https://arxiv.org/pdf/{r['arxiv_id']}"))
    for r in read_json(Path(glob.glob(str(RAW / "scopus_substitute" / "openalex_*.json"))[0]))["records"]:
        rows.append(record("OpenAlex", r["openalex_id"], r["title"], r["abstract"], r["year"], r["venue"], r["type"],
                           r["authors"], r["doi"], oa_url=r["oa_url"]))
    for r in read_json(RAW / "scopus_substitute" / "dblp_2026-11-01.json")["records"]:
        rows.append(record("DBLP", r["key"], r["title"], "", r["year"], r["venue"], r["type"], [], r["doi"]))
    return rows


def merge(into, other):
    """Keep the richest metadata; prefer the published version's venue and DOI over a preprint's."""
    into["sources"] = sorted(set(into["sources"]) | set(other["sources"]))
    into["source_ids"] = into["source_ids"] + other["source_ids"]
    if len(other["abstract"]) > len(into["abstract"]):
        into["abstract"] = other["abstract"]
    for field in ("venue", "authors", "oa_url", "arxiv_id", "year"):
        into[field] = into[field] or other[field]
    if other["doi"] and (not into["doi"] or ARXIV_DOI.match(into["doi"])) and not ARXIV_DOI.match(other["doi"]):
        into["doi"], into["venue"], into["kind"] = other["doi"], other["venue"] or into["venue"], other["kind"]


def dedup(rows):
    kept, by_doi, by_arxiv, by_title = [], {}, {}, {}
    log = []
    for r in rows:
        r = dict(r, sources=[r["source"]], source_ids=[f"{r['source']}:{r['source_id']}"])
        title = norm_title(r["title"])
        hit, why = None, ""
        if r["doi"] and r["doi"] in by_doi:
            hit, why = by_doi[r["doi"]], "doi"
        elif r["arxiv_id"] and r["arxiv_id"] in by_arxiv:
            hit, why = by_arxiv[r["arxiv_id"]], "arxiv_id"
        elif title in by_title and len(title) > 15:
            hit, why = by_title[title], "exact_title"
        elif len(title) > 25:
            prefix = title[:12]
            for other_title, other in by_title.items():
                if other_title[:12] == prefix and fuzz.ratio(title, other_title) >= TITLE_MATCH:
                    hit, why = other, "fuzzy_title"
                    break
        if hit is not None:
            log.append({"kept": hit["title"][:90], "dropped_source": r["source"], "dropped_id": r["source_id"], "match": why})
            merge(hit, r)
        else:
            kept.append(r)
            hit = r
        if hit["doi"]:
            by_doi[hit["doi"]] = hit
        if r["doi"]:
            by_doi[r["doi"]] = hit
        if r["arxiv_id"]:
            by_arxiv[r["arxiv_id"]] = hit
        if title:
            by_title.setdefault(title, hit)
    return kept, log


def main():
    rows = load_all()
    write_json(NORMALIZED / "all_records.json", rows)
    # ACM and IEEE first so their authoritative metadata wins; preprints merge into them.
    order = {"ACM": 0, "IEEE": 1, "DBLP": 2, "OpenAlex": 3, "arXiv": 4}
    kept, log = dedup(sorted(rows, key=lambda r: order[r["source"]]))
    for i, r in enumerate(kept, 1):
        r["record_id"] = f"R{i:04d}"
        r.pop("source", None)
        r.pop("source_id", None)
    write_json(DEDUP / "deduplicated_records.json", kept)
    with open(DEDUP / "duplicates_removed_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kept", "dropped_source", "dropped_id", "match"])
        w.writeheader()
        w.writerows(log)
    print("identified", Counter(r["source"] for r in rows), "total", len(rows))
    print("after dedup", len(kept), "removed", len(log), Counter(x["match"] for x in log))
    print("no abstract", sum(not r["abstract"] for r in kept), "no title", sum(not r["title"] for r in kept))


if __name__ == "__main__":
    main()

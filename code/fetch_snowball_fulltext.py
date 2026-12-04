"""Retrieve open-access full text for snowball candidates: arXiv title match, OpenAlex OA URL, publisher citation_pdf_url."""
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import SNOWBALL, get_json, http_get, quote, read_json, write_json
from fetch_fulltext import NS, download, to_text
from fetch_fulltext_pass2 import PDF_META
from normalize_dedup import norm_title
from rapidfuzz import fuzz

PDFS, TEXTS = SNOWBALL / "pdfs", SNOWBALL / "text"


def arxiv_match(title):
    words = [w for w in re.sub(r"[^\w\s]", " ", title).split() if len(w) > 3][:7]
    root = ET.fromstring(http_get(f"https://export.arxiv.org/api/query?search_query={quote('ti:' + ' AND ti:'.join(words))}&max_results=8"))
    time.sleep(3.1)
    for e in root.findall("a:entry", NS):
        if fuzz.ratio(norm_title(e.findtext("a:title", namespaces=NS)), norm_title(title)) >= 90:
            return re.sub(r"v\d+$", "", e.findtext("a:id", namespaces=NS).rsplit("/abs/", 1)[-1])
    return None


def oa_urls(cands):
    urls, ids = {}, [c["openalex_id"].rsplit("/", 1)[-1] for c in cands]
    for i in range(0, len(ids), 50):
        time.sleep(1.2)
        data = get_json("https://api.openalex.org/works?per-page=50&select=id,best_oa_location&filter=" + quote("openalex:" + "|".join(ids[i:i + 50])))
        for w in data["results"]:
            urls[w["id"]] = ((w.get("best_oa_location") or {}).get("pdf_url")) or ""
    return urls


def main():
    PDFS.mkdir(exist_ok=True)
    TEXTS.mkdir(exist_ok=True)
    cands = read_json(SNOWBALL / "passed_for_full_text.json")
    urls = oa_urls(cands)
    status = []
    for c in cands:
        sid = c["snowball_id"]
        pdf = PDFS / f"{sid}.pdf"
        entry = {"snowball_id": sid, "title": c["title"], "doi": c["doi"], "status": "not_found", "route": "", "pages": 0}
        try:
            arxiv_id = c["doi"].rsplit("arxiv.", 1)[-1] if "arxiv." in c["doi"] else arxiv_match(c["title"])
            if arxiv_id and download(f"https://arxiv.org/pdf/{arxiv_id}", pdf):
                entry["route"] = f"arXiv:{arxiv_id}"
            elif urls.get(c["openalex_id"]) and download(urls[c["openalex_id"]], pdf):
                entry["route"] = urls[c["openalex_id"]]
            elif c["doi"] and not c["doi"].startswith(("10.1109", "10.1145")):
                match = PDF_META.search(http_get(f"https://doi.org/{c['doi']}", retries=1, timeout=40))
                if match and download(match.group(1), pdf):
                    entry["route"] = match.group(1)
            if pdf.exists():
                entry["pages"] = to_text(pdf, TEXTS / f"{sid}.txt")
                entry["status"] = "retrieved"
        except Exception as e:
            entry["status"] = f"not_found ({type(e).__name__})"
        status.append(entry)
        print(sid, entry["status"], entry["route"][:50], flush=True)
    write_json(SNOWBALL / "retrieval_status.json", status)
    print("retrieved", sum(s["status"] == "retrieved" for s in status), "of", len(status))


if __name__ == "__main__":
    main()

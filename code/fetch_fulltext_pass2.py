"""Second retrieval pass: publisher citation_pdf_url links and a looser arXiv title match, for what pass one missed."""
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FULLTEXT, SCREENING, http_get, quote, read_json, write_json
from fetch_fulltext import NS, PDFS, TEXTS, download, to_text
from normalize_dedup import norm_title
from rapidfuzz import fuzz

PDF_META = re.compile(r'<meta[^>]+name=["\']citation_pdf_url["\'][^>]+content=["\']([^"\']+)', re.I)


def arxiv_loose(title):
    words = [w for w in re.sub(r"[^\w\s]", " ", title).split() if len(w) > 3][:6]
    query = "ti:" + " AND ti:".join(words)
    root = ET.fromstring(http_get(f"https://export.arxiv.org/api/query?search_query={quote(query)}&max_results=8"))
    time.sleep(3.1)
    best, score = None, 0
    for e in root.findall("a:entry", NS):
        s = fuzz.token_set_ratio(norm_title(e.findtext("a:title", namespaces=NS)), norm_title(title))
        if s > score:
            best, score = re.sub(r"v\d+$", "", e.findtext("a:id", namespaces=NS).rsplit("/abs/", 1)[-1]), s
    return best if score >= 88 else None


def main():
    records = {r["record_id"]: r for r in read_json(SCREENING / "included_for_full_text.json")}
    status = read_json(FULLTEXT / "retrieval_status.json")
    for s in status:
        if s["status"] == "retrieved":
            continue
        rid, r = s["record_id"], records[s["record_id"]]
        pdf = PDFS / f"{rid}.pdf"
        try:
            arxiv_id = arxiv_loose(r["title"])
            if arxiv_id and download(f"https://arxiv.org/pdf/{arxiv_id}", pdf):
                s["route"] = f"arXiv (loose title match, verify):{arxiv_id}"
            elif r["doi"] and not r["doi"].startswith(("10.1109", "10.1145")):
                page = http_get(f"https://doi.org/{r['doi']}", retries=1, timeout=40)
                match = PDF_META.search(page)
                if match and download(match.group(1), pdf):
                    s["route"] = match.group(1)
            if pdf.exists():
                s["pages"] = to_text(pdf, TEXTS / f"{rid}.txt")
                s["status"] = "retrieved"
        except Exception as e:
            s["status"] = f"not_found ({type(e).__name__})"
        print(rid, s["status"], s["route"][:60], "|", r["title"][:50], flush=True)
    write_json(FULLTEXT / "retrieval_status.json", status)
    print("retrieved", sum(s["status"] == "retrieved" for s in status), "of", len(status))


if __name__ == "__main__":
    main()

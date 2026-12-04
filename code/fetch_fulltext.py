"""Download open-access PDFs for records passing title/abstract pre-screening and extract their text.

Tries, in order: the record's arXiv id, an arXiv title match, the OA URL from OpenAlex.
"""
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FULLTEXT, SCREENING, http_get, quote, read_json, write_json
from normalize_dedup import norm_title
from pypdf import PdfReader
from rapidfuzz import fuzz

NS = {"a": "http://www.w3.org/2005/Atom"}
PDFS = FULLTEXT / "pdfs"
TEXTS = FULLTEXT / "text"


def arxiv_by_title(title):
    words = re.sub(r"[^\w\s]", " ", title).split()[:12]
    query = "ti:" + " AND ti:".join(words)
    root = ET.fromstring(http_get(f"https://export.arxiv.org/api/query?search_query={quote(query)}&max_results=5"))
    time.sleep(3.1)
    for e in root.findall("a:entry", NS):
        if fuzz.ratio(norm_title(e.findtext("a:title", namespaces=NS)), norm_title(title)) >= 92:
            return re.sub(r"v\d+$", "", e.findtext("a:id", namespaces=NS).rsplit("/abs/", 1)[-1])
    return None


def download(url, path):
    data = http_get(url, binary=True, retries=2, timeout=90)
    if data[:4] != b"%PDF":
        return False
    path.write_bytes(data)
    return True


def to_text(pdf, out):
    reader = PdfReader(str(pdf))
    out.write_text("\n".join(p.extract_text() or "" for p in reader.pages), encoding="utf-8")
    return len(reader.pages)


def main():
    records = read_json(SCREENING / "included_for_full_text.json")
    TEXTS.mkdir(parents=True, exist_ok=True)
    status = []
    for r in records:
        rid = r["record_id"]
        pdf, txt = PDFS / f"{rid}.pdf", TEXTS / f"{rid}.txt"
        entry = {"record_id": rid, "title": r["title"], "doi": r["doi"], "status": "not_found", "route": "", "pages": 0}
        try:
            if not pdf.exists():
                arxiv_id = r["arxiv_id"] or arxiv_by_title(r["title"])
                if arxiv_id and download(f"https://arxiv.org/pdf/{arxiv_id}", pdf):
                    entry["route"] = f"arXiv:{arxiv_id}"
                    time.sleep(3.1)
                elif r["oa_url"] and download(r["oa_url"], pdf):
                    entry["route"] = r["oa_url"]
            else:
                entry["route"] = "already downloaded"
            if pdf.exists():
                entry["pages"] = to_text(pdf, txt)
                entry["status"] = "retrieved"
        except Exception as e:
            entry["status"] = f"error: {type(e).__name__}"
        status.append(entry)
        print(rid, entry["status"], entry["route"][:50], flush=True)
    write_json(FULLTEXT / "retrieval_status.json", status)
    print("retrieved", sum(s["status"] == "retrieved" for s in status), "of", len(status))


if __name__ == "__main__":
    main()

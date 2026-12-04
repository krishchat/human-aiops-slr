"""Run the guide's arXiv string through the arXiv API, limited to cs.SE and cs.HC abstracts."""
import datetime as dt
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, http_get, quote, write_json

TOOLS = ["AIOps", '"generative AI"', '"large language model"', "copilot"]
ACTIVITY = ['"site reliability"', '"anomaly detection"', '"developer productivity"', '"software engineering"']
HUMAN = ["trust", "oversight", '"human-centered"', "adoption"]
PAGE = 200
NS = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/",
      "x": "http://arxiv.org/schemas/atom"}


def block(terms):
    return "(" + " OR ".join(f"abs:{t}" for t in terms) + ")"


def main():
    today = dt.date.today().strftime("%Y%m%d")
    query = (f"(cat:cs.SE OR cat:cs.HC) AND {block(TOOLS)} AND {block(ACTIVITY)} AND {block(HUMAN)} "
             f"AND submittedDate:[201501010000 TO {today}2359]")
    records, start, total = [], 0, None
    while total is None or start < total:
        url = ("https://export.arxiv.org/api/query?search_query=" + quote(query) +
               f"&start={start}&max_results={PAGE}&sortBy=submittedDate&sortOrder=ascending")
        root = ET.fromstring(http_get(url))
        total = int(root.findtext("o:totalResults", namespaces=NS))
        entries = root.findall("a:entry", NS)
        if not entries and start < total:
            time.sleep(10)  # the API occasionally returns an empty page; retry it
            continue
        for e in entries:
            records.append({
                "arxiv_id": e.findtext("a:id", namespaces=NS).rsplit("/abs/", 1)[-1],
                "title": " ".join(e.findtext("a:title", namespaces=NS).split()),
                "abstract": " ".join(e.findtext("a:summary", namespaces=NS).split()),
                "published": e.findtext("a:published", namespaces=NS),
                "authors": [a.findtext("a:name", namespaces=NS) for a in e.findall("a:author", NS)],
                "doi": e.findtext("x:doi", namespaces=NS),
                "journal_ref": e.findtext("x:journal_ref", namespaces=NS),
                "categories": [c.get("term") for c in e.findall("a:category", NS)],
            })
        start += len(entries)
        print(f"{start}/{total}", flush=True)
        time.sleep(3.1)  # arXiv asks for at most one request every three seconds
    write_json(RAW / "arxiv" / f"arxiv_{dt.date.today()}.json",
               {"query": query, "run_at": dt.datetime.now().isoformat(), "total_reported": total, "records": records})
    print("saved", len(records), "of", total)


if __name__ == "__main__":
    main()

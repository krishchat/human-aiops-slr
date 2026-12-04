"""Try publisher routes for pending reports that are not at ACM or IEEE; saves only real PDFs, and only where one is missing."""
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FULLTEXT, SNOWBALL, http_get
from fetch_fulltext import download, to_text
from fetch_fulltext_pass2 import PDF_META


def routes(doi):
    if doi.startswith("10.1007"):
        yield f"https://link.springer.com/content/pdf/{doi}.pdf"
    if doi.startswith("10.31234"):
        yield f"https://osf.io/{doi.split('osf.io/')[1].split('_')[0]}/download"
    if doi.startswith("10.1002"):
        yield f"https://onlinelibrary.wiley.com/doi/pdfdirect/{doi}"
    if doi.startswith("10.3390"):
        yield f"https://www.mdpi.com/{doi}/pdf"


def main():
    rows = list(csv.DictReader(open(FULLTEXT / "pending_full_text.csv", encoding="utf-8")))
    for r in rows:
        doi, rid = r["DOI"], r["ID"]
        if not doi or doi.startswith(("10.1145", "10.1109")):
            continue
        base = SNOWBALL if rid.startswith("S") else FULLTEXT
        pdf = base / "pdfs" / f"{rid}.pdf"
        got = ""
        urls = list(routes(doi))
        try:
            page = http_get(f"https://doi.org/{doi}", retries=1, timeout=40)
            m = PDF_META.search(page)
            if m:
                urls.append(m.group(1))
        except Exception as e:
            print(rid, "landing page", type(e).__name__, flush=True)
        for url in urls:
            try:
                if download(url, pdf):
                    got = url
                    break
            except Exception as e:
                print(rid, url[:60], type(e).__name__, flush=True)
            time.sleep(1.5)
        if got:
            print(rid, "retrieved", to_text(pdf, base / "text" / f"{rid}.txt"), "pp", got[:70], flush=True)
        else:
            print(rid, "none", flush=True)
    print("finished")


if __name__ == "__main__":
    main()

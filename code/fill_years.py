"""ACM result capture had no reliable year, so fill it from Crossref by DOI."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, get_json, quote, read_json, write_json


def main():
    path = RAW / "acm" / "acm_enriched_2026-11-01.json"
    rows = read_json(path)
    for r in rows:
        if not r["year"]:
            try:
                m = get_json("https://api.crossref.org/works/" + quote(r["doi"]), retries=2)["message"]
                parts = (m.get("issued") or {}).get("date-parts") or [[None]]
                r["year"] = str(parts[0][0] or "")
            except Exception:
                pass
            time.sleep(0.1)
    write_json(path, rows)
    print("still missing year", sum(not r["year"] for r in rows), "of", len(rows))


if __name__ == "__main__":
    main()

"""File papers from data/new_papers with the other full texts, update retrieval status, and print a digest for assessment."""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DEDUP, FULLTEXT, ROOT, SNOWBALL, read_json, write_json
from fulltext_digest import METHOD, SAMPLE, sentences
from pypdf import PdfReader

INBOX = ROOT / "data" / "new_papers"
ROUTE = "Institutional access through Chrome (author's login)"
OPEN_HTML = {"R0685", "R0857"}


def extract(pdf):
    reader = PdfReader(pdf)
    return len(reader.pages), "\n".join(p.extract_text() or "" for p in reader.pages)


def ingest():
    """Move each inbox file to its stage folder and mark it retrieved."""
    rstatus = read_json(FULLTEXT / "retrieval_status.json")
    sstatus = read_json(SNOWBALL / "retrieval_status.json")
    index = {s["record_id"]: s for s in rstatus} | {s["snowball_id"]: s for s in sstatus}
    for path in sorted(INBOX.iterdir()):
        pid = path.stem
        if path.suffix not in (".pdf", ".txt") or pid not in index:
            continue
        base = FULLTEXT if pid.startswith("R") else SNOWBALL
        if path.suffix == ".pdf":
            pages, text = extract(path)
            shutil.move(path, base / "pdfs" / path.name)
            route = ROUTE
        else:
            pages, text = 0, path.read_text(encoding="utf-8")
            path.unlink()
            route = "Open-access article page, read through Chrome"
        (base / "text" / f"{pid}.txt").write_text(text, encoding="utf-8")
        index[pid].update(status="retrieved", route=route, pages=pages)
    write_json(FULLTEXT / "retrieval_status.json", rstatus)
    write_json(SNOWBALL / "retrieval_status.json", sstatus)


def digest(pid, title, abstract, year, venue, text):
    """Abstract plus the sentences that state the method and sample, before the reference list."""
    half = len(text) // 2
    cut = re.search(r"\bREFERENCES\b|\bReferences\b(?!\s*\[)", text[half:])
    body = text[:half + cut.start()] if cut else text
    picked, seen = [], set()
    for s in sentences(body)[:500]:
        if 30 < len(s) < 300 and SAMPLE.search(s) and METHOD.search(s) and s[:40] not in seen:
            picked.append(s)
            seen.add(s[:40])
        if len(picked) >= 4:
            break
    print(f"## {pid} | {year} | {venue[:30]} | {title[:90]}")
    print("ABS:", " ".join(abstract.split())[:800] or " ".join(body.split())[:900])
    for line in picked:
        print(" M:", line)


def main():
    if "--digest-only" not in sys.argv:
        ingest()
    recs = {r["record_id"]: r for r in read_json(DEDUP / "deduplicated_records.json")}
    cands = {c["snowball_id"]: c for c in read_json(SNOWBALL / "snowball_candidates.json")}
    done = {line.split("|")[0] for line in (SNOWBALL / "snowball_fulltext_decisions.txt").read_text().splitlines() if line and line[0] != "#"}
    done |= {f"R{int(line.split('|')[0]):04d}" for line in (FULLTEXT / "fulltext_decisions.txt").read_text().splitlines() if line and line[0] != "#"}
    for s in read_json(FULLTEXT / "retrieval_status.json"):
        pid = s["record_id"]
        if s["status"] == "retrieved" and pid not in done:
            r = recs[pid]
            digest(pid, r["title"], r["abstract"], r["year"], r["venue"], (FULLTEXT / "text" / f"{pid}.txt").read_text(encoding="utf-8"))
    for s in read_json(SNOWBALL / "retrieval_status.json"):
        pid = s["snowball_id"]
        if s["status"] == "retrieved" and pid not in done:
            c = cands[pid]
            digest(pid, c["title"], c["abstract"], c["year"], c["venue"], (SNOWBALL / "text" / f"{pid}.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()

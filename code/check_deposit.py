"""Automated consistency checks for the deposit, so it can be re-released without re-checking anything by hand.

Run from the deposit root:
  python code/check_deposit.py                         internal checks
  python code/check_deposit.py --regenerate            also re-run apply_verification.py in a temporary copy and
                                                       confirm it reproduces every deposited output
  python code/check_deposit.py --references refs.bib   also match every included study to the article's reference
                                                       list (BibTeX, or plain text with one reference per paragraph
                                                       or per "[n]" entry) by DOI / arXiv ID, then by surname, and
                                                       report any surname or year that differs

Exit status is 0 when every check passes, 1 otherwise.
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

problems = []


def check(ok, msg):
    if not ok:
        problems.append(msg)
    return ok


def rows(rel):
    with open(ROOT / rel, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def ascii_lower(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


def norm_id(x):
    x = x.strip().lower().rstrip(".")
    for p in ("https://doi.org/", "doi:", "arxiv:", "10.48550/arxiv."):
        x = x.replace(p, "")
    return re.sub(r"v\d+$", "", x) if re.match(r"^\d{4}\.\d{4,5}v\d+$", x) else x


LABEL = re.compile(r"^(?P<sur>.+?)(?: et al\.| and .+?)? \((?P<year>\d{4})(?P<suf>[a-z]?)\)$")


def internal():
    ext = rows("extraction/extraction_table.csv")
    qa = rows("extraction/quality_appraisal.csv")
    ft = rows("screening/fulltext_screening_log.csv")
    pre = rows("screening/prescreen_log.csv")
    sn = rows("screening/snowball_prescreen_log.csv")
    dec = [ln.split("|")[0] for ln in (ROOT / "extraction/quality_appraisal_decisions.txt").read_text(encoding="utf-8").splitlines()
           if ln.strip() and not ln.startswith("#")]
    prisma = {r["Stage (Screening)"]: int(r["Count"]) for r in rows("prisma/prisma_counts.csv")}

    ids = [r["ID"] for r in ext]
    included = {r["ID"] for r in ft if r["decision"] == "include"} | {"METR"}
    check(len(ids) == len(set(ids)), "duplicate IDs in extraction table")
    check(set(ids) == included, f"extraction IDs differ from full-text includes: {sorted(set(ids) ^ included)}")
    check(set(ids) == {r['ID'] for r in qa}, "appraisal IDs differ from extraction IDs")
    check(set(ids) == set(dec), "appraisal decisions IDs differ from extraction IDs")
    check(len(ids) == prisma["TOTAL included"], f"{len(ids)} extraction rows but PRISMA total {prisma['TOTAL included']}")

    labels = [r["Study (author, year)"] for r in ext]
    dup = {x for x in labels if labels.count(x) > 1}
    check(not dup, f"labels shared by more than one study (add a/b): {sorted(dup)}")
    qa_by = {r["ID"]: r for r in qa}
    for r in ext:
        m = LABEL.match(r["Study (author, year)"])
        if check(m, f"{r['ID']}: label not in 'Surname et al. (YYYY)' form: {r['Study (author, year)']}"):
            check(qa_by[r["ID"]]["Year"] == m["year"], f"{r['ID']}: label year {m['year']} but appraisal Year {qa_by[r['ID']]['Year']}")
        check(qa_by[r["ID"]]["Study"] == r["Study (author, year)"], f"{r['ID']}: appraisal label differs from extraction label")
        check(re.search(r"(verified|checked) by (SSB|KC)", r["Status"]), f"{r['ID']}: no author check recorded in Status")
    ft_study = {r["ID"]: r["Study"] for r in ft}
    for r in ext:
        if r["ID"] in ft_study:
            check(ft_study[r["ID"]] == r["Study (author, year)"], f"{r['ID']}: full-text log label differs from extraction label")
    for r in ft:
        if r["decision"] == "exclude":
            check(r["Exclusion code"], f"{r['ID']}: full-text exclusion without a code")

    p = prisma
    check(p["Identified: ACM Digital Library"] + p["Identified: IEEE Xplore"] + p["Identified: Scopus substitute (OpenAlex 949 + DBLP 7)"]
          + p["Identified: arXiv"] == p["TOTAL identified"], "identified counts do not sum")
    check(p["TOTAL identified"] - p["Detail: duplicates removed"] == p["After de-duplication"] == len(pre), "de-duplication count")
    check(p["After de-duplication"] - p["Detail: excluded by metadata rule"] - p["Detail: excluded on title"] - p["Detail: excluded on abstract"]
          == p["After title/abstract screening"], "title/abstract counts do not sum")
    check(p["After title/abstract screening"] == p["Detail: database reports assessed"] + p["Detail: database reports not retrieved"],
          "database reports sought != assessed + not retrieved")
    check(p["Detail: database reports assessed"] - p["Detail: database reports excluded at full text"] == p["Included after full-text screening"],
          "database full-text counts do not sum")
    check(p["Detail: snowball candidates screened"] == len(sn), "snowball candidate count")
    check(p["Detail: snowball reports sought"] == p["Detail: snowball reports assessed"] + p["Detail: snowball reports not retrieved"],
          "snowball sought != assessed + not retrieved")
    check(p["Detail: snowball reports assessed"] - p["Detail: snowball reports excluded at full text"] == p["Added by snowballing"],
          "snowball full-text counts do not sum")
    check(p["Included after full-text screening"] + p["Added by snowballing"] + p["Added from other sources (METR)"] == p["TOTAL included"],
          "included counts do not sum")

    from apply_verification import evidence  # same function that wrote the summary
    qa_t = [{**r, "Score": float(r["Score"])} for r in qa]
    summ = json.loads((ROOT / "evidence/evidence_summary.json").read_text(encoding="utf-8"))
    check(evidence(qa_t) == summ, "evidence_summary.json does not match quality_appraisal.csv")
    fin = json.loads((ROOT / "verification/final_numbers.json").read_text(encoding="utf-8"))
    check(fin["evidence"] == summ, "final_numbers.json evidence differs from evidence_summary.json")
    check(fin["prisma"] == prisma, "final_numbers.json PRISMA differs from prisma_counts.csv")
    print(f"internal: {len(ids)} studies, {len(pre)} records, {len(sn)} snowball candidates, {len(ft)} full-text reports checked")
    return ext


def parse_references(path):
    text = Path(path).read_text(encoding="utf-8")
    refs = []
    if path.endswith(".bib"):
        for e in re.split(r"\n(?=@)", text):
            if not e.startswith("@"):
                continue
            f = {k.lower(): v for k, v in re.findall(r"(\w+)\s*=\s*[{\"](.+?)[}\"]\s*,?\s*\n", e)}
            sur = f.get("author", "").split(" and ")[0]
            sur = sur.split(",")[0] if "," in sur else sur.split()[-1] if sur else ""
            ids = [norm_id(f[k]) for k in ("doi", "eprint") if k in f]
            refs.append({"key": e.split("{", 1)[1].split(",", 1)[0], "sur": sur.strip("{} "), "year": f.get("year", "").strip("{} "), "ids": ids})
    else:
        text = re.sub(r"-\s*\n\s*", "-", text)
        parts = re.split(r"\n\s*\[(\d+)\]\s+|\n\s*\n", "\n" + text)
        for b in [p for p in parts if p and not p.isdigit()]:
            b = " ".join(b.split())
            y = re.search(r"\((\d{4})[a-z]?\)", b) or re.search(r"\b((?:19|20)\d{2})[a-z]?\b", b)
            ids = [norm_id(x) for x in re.findall(r"doi:\s?(\S+)", b, re.I)] + re.findall(r"arXiv:(\d{4}\.\d{4,5})", b)
            refs.append({"key": b[:50], "sur": b.split(",")[0].strip(), "year": y.group(1) if y else "", "ids": ids})
    return refs


def against_references(ext, path):
    refs = parse_references(path)
    used, n_ok = set(), 0
    for r in ext:
        m = LABEL.match(r["Study (author, year)"])
        if not m:
            continue
        did = norm_id(r["DOI / arXiv"])
        hit = [k for k, x in enumerate(refs) if did and did in x["ids"]]
        if not hit:
            hit = [k for k, x in enumerate(refs) if k not in used and ascii_lower(x["sur"]).endswith(ascii_lower(m["sur"].split()[-1]))
                   and x["year"] == m["year"]]
            if check(len(hit) == 1, f"{r['ID']} {r['Study (author, year)']}: {len(hit)} reference matches, and its ID {did or '-'} is not in the list"):
                used.add(hit[0])
                n_ok += check(not refs[hit[0]]["ids"], f"{r['ID']}: the reference cites {refs[hit[0]]['ids']}, the deposit {did or '-'}")
            continue
        x = refs[hit[0]]
        used.add(hit[0])
        ok = check(x["year"] == m["year"], f"{r['ID']} {r['Study (author, year)']}: reference year {x['year']}")
        ok &= check(ascii_lower(x["sur"]).startswith(ascii_lower(m["sur"])) or ascii_lower(m["sur"]).startswith(ascii_lower(x["sur"])),
                    f"{r['ID']} {r['Study (author, year)']}: reference surname {x['sur']}")
        n_ok += ok
    print(f"references: {len(refs)} entries read; {n_ok} of {len(ext)} studies match by identifier, surname and year")


def regenerate():
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "deposit"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        subprocess.run([sys.executable, "-I", str(copy / "code" / "apply_verification.py")], check=True, capture_output=True)
        n = 0
        for f in sorted(ROOT.rglob("*")):
            rel = f.relative_to(ROOT)
            if not f.is_file() or rel.parts[0] in (".git",) or "__pycache__" in rel.parts:
                continue
            g = copy / rel
            if f.suffix == ".png":
                continue  # the flow diagram is redrawn with a new timestamp; its numbers come from prisma_counts.csv
            if f.suffix == ".xlsx":
                import pandas as pd
                a, b = pd.read_excel(f, sheet_name=None, dtype=str), pd.read_excel(g, sheet_name=None, dtype=str)
                check(a.keys() == b.keys() and all(a[k].fillna("").equals(b[k].fillna("")) for k in a), f"regenerated {rel} differs")
            else:
                check(f.read_bytes() == g.read_bytes(), f"regenerated {rel} differs")
            n += 1
        print(f"regenerate: apply_verification.py reproduced {n} deposited files")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--references")
    ap.add_argument("--regenerate", action="store_true")
    a = ap.parse_args()
    ext = internal()
    if a.references:
        against_references(ext, a.references)
    if a.regenerate:
        regenerate()
    for p in problems:
        print("FAIL", p)
    print("all checks passed" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)

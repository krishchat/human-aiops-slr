"""Build the extraction table, full-text log, pending list, reviewer workbook and PRISMA counts and diagram."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DEDUP, EXTRACTION, FULLTEXT, OUTPUTS, SCREENING, SNOWBALL, read_json
from extraction_data import OTHER_ROW, ROWS, SNOWBALL_ROWS

# Updated per row once an author has verified the extraction against the paper (see verification/README.md).
STATUS = "AI-assisted extraction; pending author verification"
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

HEAD = ["ID", "Study (author, year)", "Venue / type", "AI capability", "Setting / participants", "Outcomes measured", "Reported effect",
        "Human-centered finding", "Include reason / notes", "RQ", "Source", "DOI / arXiv", "Status"]
PARTICLES = {"de", "van", "von", "der", "da", "le"}


def surname(name):
    parts = name.replace(".", "").split()
    if len(parts) > 2 and parts[-2].lower() in PARTICLES:
        return " ".join(parts[-2:])
    return parts[-1]


def cite(authors, year):
    if not authors:
        return f"Unknown ({year})"
    if len(authors) == 1:
        return f"{surname(authors[0])} ({year})"
    if len(authors) == 2:
        return f"{surname(authors[0])} and {surname(authors[1])} ({year})"
    return f"{surname(authors[0])} et al. ({year})"


# Venues missing from or garbled in the search metadata; the LIPIcs venue is read from its DOI, the others from Crossref.
VENUES = {"10.1145/3597503.3608128": "IEEE/ACM International Conference on Software Engineering (ICSE)", "10.1145/3640543.3645198": "International Conference on Intelligent User Interfaces (IUI)",
          "10.1016/j.infsof.2026.108295": "Information and Software Technology", "10.1145/3520312.3534864": "ACM SIGPLAN International Symposium on Machine Programming (MAPS)",
          "10.1145/3803846.3807462": "International Conference on Predictive Models and Data Analytics in Software Engineering (PROMISE)", "10.1145/3830405": "ACM Transactions on Software Engineering and Methodology",
          "10.4230/lipics.esem.2026.9": "International Symposium on Empirical Software Engineering and Measurement (ESEM), LIPIcs", "10.1109/esem64174.2025.00013": "International Symposium on Empirical Software Engineering and Measurement (ESEM)",
          "10.18293/seke2023-077": "International Conference on Software Engineering and Knowledge Engineering (SEKE)", "10.1016/j.infsof.2025.107804": "Information and Software Technology", "10.1145/3652154": "ACM Transactions on Software Engineering and Methodology"}


def venue_type(venue, ident):
    if "arxiv" in ident.lower() or not ident.startswith("10."):
        return "arXiv preprint"
    return VENUES.get(ident, venue or "See DOI")


def decisions(path):
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            key, decision, code, note = (line.split("|") + [""])[:4]
            out[key] = (decision, code, note)
    return out


def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def add_sheet(wb, title, head, rows, widths=None):
    ws = wb.create_sheet(title)
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in rows:
        ws.append(r)
    ws.freeze_panes = "A2"
    for i, _ in enumerate(head):
        ws.column_dimensions[ws.cell(1, i + 1).column_letter].width = (widths or {}).get(i, 26)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    return ws


def main():
    recs = {r["record_id"]: r for r in read_json(DEDUP / "deduplicated_records.json")}
    ft = decisions(FULLTEXT / "fulltext_decisions.txt")
    ftsb = decisions(SNOWBALL / "snowball_fulltext_decisions.txt")
    cands = {c["snowball_id"]: c for c in read_json(SNOWBALL / "snowball_candidates.json")}

    table = []
    for n, cap, setting, outcome, effect, finding, rq in ROWS:
        r = recs[f"R{n:04d}"]
        ident = r["doi"] or r["arxiv_id"] or ""
        table.append([f"R{n:04d}", cite(r["authors"], r["year"]), venue_type(r["venue"], ident), cap, setting, outcome, effect, finding,
                      ft[str(n)][2], rq, "Database search", ident, STATUS])
    for sid, cap, setting, outcome, effect, finding, rq in SNOWBALL_ROWS:
        c = cands[sid]
        assert ftsb[sid][0] == "include", sid
        table.append([sid, cite(c["authors"], c["year"]), venue_type(c["venue"], c["doi"]), cap, setting, outcome, effect, finding, "",
                      rq, f"Snowballing ({c['route'].split(':')[0]})", c["doi"], STATUS])
    table.append(["METR", "Becker et al. (2025)", "arXiv preprint", *OTHER_ROW[1:6], "Cited in the authors' draft; not returned by search or snowballing",
                  OTHER_ROW[6], "Other source", "arXiv:2507.09089", STATUS])
    write_csv(EXTRACTION / "extraction_table.csv", HEAD, table)

    status = {s["record_id"]: s for s in read_json(FULLTEXT / "retrieval_status.json")}
    read_html = {"R0014", "R0027", "R0034", "R0039", "R0154"}
    log, pending = [], []
    for rid, s in status.items():
        r = recs[rid]
        d = ft.get(str(int(rid[1:])))
        if d:
            route = "ACM HTML (read in browser)" if rid in read_html else s["route"]
            log.append([rid, cite(r["authors"], r["year"]), r["title"], r["doi"], route, d[0], d[1], d[2]])
        else:
            log.append([rid, cite(r["authors"], r["year"]), r["title"], r["doi"], "", "not retrieved", "", "Not assessed"])
            pending.append([rid, cite(r["authors"], r["year"]), r["title"], r["doi"], f"https://doi.org/{r['doi']}" if r["doi"] else "", "Database search"])
    sbstatus = read_json(SNOWBALL / "retrieval_status.json")
    for s in sbstatus:
        sid, c = s["snowball_id"], cands[s["snowball_id"]]
        d = ftsb.get(sid)
        if d:
            log.append([sid, cite(c["authors"], c["year"]), c["title"], c["doi"], s["route"], d[0], d[1], d[2]])
        else:
            log.append([sid, cite(c["authors"], c["year"]), c["title"], c["doi"], "", "not retrieved", "", "Not assessed"])
            pending.append([sid, cite(c["authors"], c["year"]), c["title"], c["doi"], f"https://doi.org/{c['doi']}" if c["doi"] else "", "Snowballing"])
    log_head = ["ID", "Study", "Title", "DOI", "Retrieval route", "decision", "Exclusion code", "Reason / note"]
    write_csv(FULLTEXT / "fulltext_screening_log.csv", log_head, log)
    write_csv(FULLTEXT / "pending_full_text.csv", ["ID", "Study", "Title", "DOI", "Link", "Found through"], pending)

    prescreen = list(csv.DictReader(open(SCREENING / "prescreen_log.csv", encoding="utf-8")))
    passed = len(read_json(SCREENING / "included_for_full_text.json"))
    db_inc = sum(d[0] == "include" for d in ft.values())
    sb_inc = sum(d[0] == "include" for d in ftsb.values())
    log_rows = list(csv.DictReader(open(SNOWBALL / "snowball_prescreen_log.csv", encoding="utf-8")))
    sb_pass = sum(r["decision"] == "pass_to_full_text" for r in log_rows)
    sources = {"ACM Digital Library": 130, "IEEE Xplore": 558, "Scopus substitute (OpenAlex + DBLP)": 956, "arXiv": 231}
    total = sum(sources.values())
    after = len(recs)
    counts = [["Identified: ACM Digital Library", 130], ["Identified: IEEE Xplore", 558], ["Identified: Scopus substitute (OpenAlex 949 + DBLP 7)", 956],
              ["Identified: arXiv", 231], ["TOTAL identified", total], ["After de-duplication", after], ["After title/abstract screening", passed],
              ["Included after full-text screening", db_inc], ["Added by snowballing", sb_inc], ["Added from other sources (METR)", 1],
              ["TOTAL included", db_inc + sb_inc + 1], ["Detail: duplicates removed", total - after], ["Detail: database reports assessed", len(ft)],
              ["Detail: database reports excluded at full text", len(ft) - db_inc], ["Detail: database reports not retrieved", passed - len(ft)],
              ["Detail: snowball candidates screened", len(log_rows)], ["Detail: snowball reports sought", sb_pass], ["Detail: snowball reports assessed", len(ftsb)],
              ["Detail: snowball reports excluded at full text", len(ftsb) - sb_inc], ["Detail: snowball reports not retrieved", sb_pass - len(ftsb)]]
    OUTPUTS.joinpath("prisma").mkdir(parents=True, exist_ok=True)
    write_csv(OUTPUTS / "prisma" / "prisma_counts.csv", ["Stage (Screening)", "Count"], counts)
    excl = Counter(r["code"] for r in prescreen if r["code"])
    ftx = Counter(d[1] for d in ft.values() if d[0] == "exclude")
    sbx = Counter(r["code"] for r in log_rows if r["code"])
    write_csv(OUTPUTS / "prisma" / "exclusions_by_code.csv", ["Code", "Title/abstract", "Full text (database)", "Snowball title/abstract", "Full text (snowball)"],
              [[c, excl[c], ftx[c], sbx[c], sum(d[1] == c for d in ftsb.values())] for c in sorted(set(excl) | set(ftx) | set(sbx))])

    wb = Workbook()
    wb.remove(wb.active)
    add_sheet(wb, "Read me", ["Note"], [["Title/abstract screening decisions with exclusion codes. The manuscript Methods describe how decisions were made and checked."],
                                        ["Extraction status per row is in the Status column of the extraction table."]], {0: 100})
    add_sheet(wb, "Title-abstract", list(prescreen[0]), [list(r.values()) for r in prescreen], {2: 8})
    add_sheet(wb, "Full text", log_head, log, {2: 60})
    add_sheet(wb, "Snowball prescreen", list(log_rows[0]), [list(r.values()) for r in log_rows], {4: 60})
    add_sheet(wb, "Pending full text", ["ID", "Study", "Title", "DOI", "Link", "Found through"], pending, {2: 60})
    wb.save(SCREENING / "prescreen_workbook.xlsx")

    wb = Workbook()
    wb.remove(wb.active)
    add_sheet(wb, "Extraction", HEAD, table, {1: 24, 2: 24})
    add_sheet(wb, "PRISMA counts", ["Stage (Screening)", "Count"], counts, {0: 60})
    wb.save(EXTRACTION / "extraction_table.xlsx")

    draw(counts=dict(counts), out=OUTPUTS / "prisma" / "prisma_flow.png")
    for row in counts:
        print(row)
    print("extraction rows", len(table), "pending", len(pending))


def draw(counts, out):
    fig, ax = plt.subplots(figsize=(9.5, 10.5), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 112)
    ax.axis("off")

    def box(x, y, w, h, text, bold=False):
        ax.add_patch(plt.Rectangle((x, y), w, h, fill=True, facecolor="#ffffff", edgecolor="#333333", lw=0.9))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.2, fontweight="bold" if bold else "normal", color="#111111", linespacing=1.3)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", lw=0.9, color="#333333"))

    t = counts["TOTAL identified"]
    a = counts["After de-duplication"]
    p = counts["After title/abstract screening"]
    box(4, 95, 52, 14, f"Records identified (n = {t:,})\nACM 130 · IEEE 558 · arXiv 231\nOpenAlex + DBLP, substituting for Scopus 956")
    box(66, 97, 30, 10, f"Duplicates removed\n(n = {counts['Detail: duplicates removed']})")
    arrow(56, 102, 66, 102)
    arrow(30, 95, 30, 87)
    box(4, 76, 52, 11, f"Records screened on title and abstract\n(n = {a:,})")
    basis = Counter(r["basis"] for r in csv.DictReader(open(SCREENING / "prescreen_log.csv", encoding="utf-8")) if r["decision"] == "exclude")
    box(66, 76, 30, 11, f"Records excluded (n = {a - p:,})\nMetadata rule {basis['rule']} · title {basis['title']}\nabstract {basis['abstract']}")
    arrow(56, 81.5, 66, 81.5)
    arrow(30, 76, 30, 68)
    box(4, 57, 52, 11, f"Reports sought for retrieval\n(n = {p})")
    box(66, 57, 30, 11, f"Reports not retrieved\n(n = {counts['Detail: database reports not retrieved']})")
    arrow(56, 62.5, 66, 62.5)
    arrow(30, 57, 30, 49)
    box(4, 38, 52, 11, f"Reports assessed in full text\n(n = {counts['Detail: database reports assessed']})")
    box(66, 38, 30, 11, f"Reports excluded, with reasons\n(n = {counts['Detail: database reports excluded at full text']})")
    arrow(56, 43.5, 66, 43.5)
    arrow(20, 38, 20, 13)
    box(38, 16, 58, 17, (f"Snowballing, one round: {counts['Detail: snowball candidates screened']} new candidates screened; "
                         f"{counts['Detail: snowball reports sought']} sought;\n{counts['Detail: snowball reports not retrieved']} not retrieved; "
                         f"{counts['Detail: snowball reports assessed']} assessed;\n{counts['Detail: snowball reports excluded at full text']} excluded; "
                         f"{counts['Added by snowballing']} added\nOther sources: 1 added (Becker et al., 2025)"))
    arrow(47, 16, 47, 13)
    box(4, 1, 52, 12, (f"Studies included (n = {counts['TOTAL included']})\n{counts['Included after full-text screening']} database · "
                       f"{counts['Added by snowballing']} snowballing · 1 other source"), bold=True)
    fig.savefig(out, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()

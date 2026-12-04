"""Apply the authors' verification (round 1 workbooks, round 2 and round 3 consensus) to the deposited data.

Inputs (all in the deposit):
  verification/pre_verification/   the logs, extraction table and appraisal decisions as they stood before verification
  verification/consensus/consensus_round2.xlsx, consensus_round3.xlsx   the authors' consensus decisions
  verification/consensus/drafted_extraction_round3_includes.csv        AI-drafted rows for the round-3 includes
  verification/round1/extraction_verification.csv                       who verified which extraction row

Outputs (overwritten): screening/*.csv, extraction/* (including bibliographic_corrections.csv, the v1.1 label and
identifier corrections), evidence/evidence_summary.json, prisma/*, verification/applied_changes.csv, final_numbers.json.
The script always starts from pre_verification/, so running it again gives the same result.

Run from the deposit root:  python code/apply_verification.py
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VER = ROOT / "verification"
BASE = VER / "pre_verification"
CONS = VER / "consensus"

# I5 requires English. R1536 (Portuguese) was excluded on this ground in round 2. S0152 is written in Serbian with an
# English abstract only, so it is excluded on the same ground. Set to True to keep the authors' round-2 include instead.
KEEP_S0152 = False

# Setting codes outside the legend, as entered in round 3, mapped to the legend.
SETTING_MAP = {"SINGLE": "COMPANY", "UNSPEC": "NR"}
# Venue cells written as "type, venue" in rounds 2-3, normalized to the table's venue style.
VENUE_MAP = {
    "S0113": "Theoretical and Applied Ergonomics",
    "S0152": "Limes plus",
    "S0157": "Journal of Information Systems Applied Research and Analytics (JISARA)",
    "R0916": "International Journal of Computational and Experimental Science and Engineering (IJCESEN)",
    "R0122": "International Conference on Mining Software Repositories (MSR)",
    "R1251": "arXiv preprint", "R1523": "arXiv preprint", "R1572": "arXiv preprint",
    "S0062": "International Conference on Design Science Research in Information Systems and Technology (DESRIST), LNCS",
}
# Follow-ups to the authors' check of the drafted rows: the first author of R0453 is Ashif Anwar (surname Anwar);
# one corrected value ended mid-sentence and one used a gendered pronoun for the study's author.
DRAFT_LABEL = {"R0453": "Anwar (2026)"}
DRAFT_FIX = {
    ("R0517", "Human-centered finding"): "Expert validation stays essential: dual validators confirmed only 79–97% of unanimous LLM mappings "
                                         "(N=34), and validation takes about 35% of effort",
}
GENDER_NEUTRAL = ("single author evaluating his own framework", "single author evaluating the author's own framework")
# v1.1 bibliographic corrections. These change only how a study is labelled and identified, never a screening,
# extraction or appraisal value. Each was found by matching the deposit's DOI / arXiv column against the article's
# reference list (the authors' DOI-checked list) with code/check_deposit.py --references, and is written to
# extraction/bibliographic_corrections.csv. Labels follow the year of the published version; same-surname studies
# from one year take a/b suffixes in reference-list order.
LABEL_FIX = {
    "R1487": "Tufano et al. (2025)",           # ICSE 2025
    "R1492": "Tabarsi et al. (2026)",          # Empirical Software Engineering 2026
    "R0755": "Schmitt et al. (2025)",          # ICIS 2025
    "S0073": "Johnson et al. (2026)",          # ACM TOSEM 35(7), 2026
    "R0087": "Khati et al. (2026)",            # ACM TOSEM 35(11), 2026
    "R1496": "Lambiase et al. (2026)",         # Information and Software Technology, 2026
    "S0032": "Sergeyuk et al. (2025)",         # Information and Software Technology 178, 2025
    "S0087": "Martinez Montes and Khojah (2025)",  # first author's surname is Martinez Montes
    "R0049": "Alami et al. (2026a)", "R1374": "Alami et al. (2026b)",
    "R1562": "Chen et al. (2026a)", "S0100": "Chen et al. (2026b)",
    "R0095": "Gao et al. (2026a)", "R0125": "Gao et al. (2026b)",
    "R0205": "Khojah et al. (2026a)", "R1565": "Khojah et al. (2026b)",
    "R0031": "Li et al. (2026a)", "R0517": "Li et al. (2026b)",
}
# Preprint identifiers replaced by the published version the article cites, and venues updated to match
# (None keeps the identifier: Schmitt et al. appeared at ICIS 2025 without a DOI, so the arXiv ID stays).
ID_FIX = {
    "R1487": ("10.1109/icse55347.2025.00060", None),
    "R1565": ("10.1145/3832783.3834423", "IEEE/ACM International Conference on Automated Software Engineering (ASE)"),
    "R0755": (None, "International Conference on Information Systems (ICIS)"),
}
# Study labels for new full-text rows that have no extraction row (excluded or not retrieved).
STUDY = {"R0038": "Barrocas et al. (2026)", "R0866": "Li et al. (2025)", "R1153": "Hadi (2026)"}

SCORE = {"Y": 1.0, "P": 0.5, "N": 0.0, "U": 0.0}
ITEMS = ["Design", "Setting", "Population", "Operations", "Regulated", "Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Outcomes"]
HEAD = ["ID", "Study (author, year)", "Venue / type", "AI capability", "Setting / participants", "Outcomes measured", "Reported effect",
        "Human-centered finding", "Include reason / notes", "RQ", "Source", "DOI / arXiv", "Status"]
FIELDS = HEAD[1:8] + ["RQ", "DOI / arXiv"]


def s(v):
    return "" if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip().lower() == "nan" else str(v).strip()


def rating(q):
    if "U" in q:
        return "Unverified"
    t = sum(SCORE[x] for x in q)
    return "High" if t >= 5 else "Medium" if t >= 3.5 else "Low"


def resolve(rows, recorded_col, proposed_col):
    """Final value for one (ID, field) from its consensus rows (ACCEPT / RECORDED / SSB / KC / literal)."""
    both = [r for r in rows if "Both" in s(r["Reviewer"])]
    r = both[0] if both else rows[0]
    c, rec, prop = s(r["Consensus value"]), s(r[recorded_col]), s(r[proposed_col])
    if c == "RECORDED":
        return rec
    if c == "ACCEPT":
        return prop
    if c in ("SSB", "KC"):
        if "SSB:" in prop:
            parts = dict(p.split(":", 1) for p in prop.split(" | "))
            v = s(parts.get(c, "")) if c in parts else ""
            return v or rec
        if s(r["Reviewer"]) == c or not both:
            return prop or rec
        return rec
    return c


def main():
    r2 = pd.read_excel(CONS / "consensus_round2.xlsx", sheet_name=None, dtype=str)
    r3 = pd.read_excel(CONS / "consensus_round3.xlsx", sheet_name=None, dtype=str)
    drafts = pd.read_csv(CONS / "drafted_extraction_round3_includes.csv", dtype=str).fillna("")
    pre = pd.read_csv(BASE / "prescreen_log.csv", dtype=str).fillna("")
    sn = pd.read_csv(BASE / "snowball_prescreen_log.csv", dtype=str).fillna("")
    ft = pd.read_csv(BASE / "fulltext_screening_log.csv", dtype=str).fillna("")
    ext = pd.read_csv(BASE / "extraction_table.csv", dtype=str).fillna("")
    changes = []

    # ---- 1. Title/abstract decisions (sheets A and I, plus records sent on from sheet H) -------------------------
    to_ft, code_change = {}, {}
    for sheet in ("A_TitleAbstract", "I_Abstract_Rescreen"):
        for _, r in r2[sheet].iterrows():
            dec, code = s(r["Consensus decision"]), s(r["Consensus code"])
            note = s(r.get("Consensus note"))
            if dec == "include":
                to_ft[r.ID] = f"round 2 sheet {sheet[0]}: {note}"
            elif dec == "exclude" and code:
                code_change[r.ID] = (code, note)
    for i in r2["H_FullText_New"].ID:
        to_ft.setdefault(i, "round 1 sheet A: both authors would send to full text")

    pre_i = pre.set_index("record_id")
    sn_i = sn.set_index("snowball_id")
    for i, why in to_ft.items():
        if i in pre_i.index and pre_i.at[i, "decision"] == "exclude":
            old = f"{pre_i.at[i, 'code']} at {pre_i.at[i, 'basis']}"
            pre_i.loc[i, ["decision", "code", "reason"]] = ["include_for_full_text", "INCLUDE",
                                                            f"Sent to full text in author verification ({why}); originally excluded {old}"]
            changes.append((i, "title/abstract", f"exclude ({old}) -> full text"))
        elif i in sn_i.index and sn_i.at[i, "decision"] == "exclude":
            old = f"{sn_i.at[i, 'code']} at {sn_i.at[i, 'basis']}"
            sn_i.loc[i, ["decision", "code", "note"]] = ["pass_to_full_text", "",
                                                        f"Sent to full text in author verification ({why}); originally excluded {old}"]
            changes.append((i, "snowball title/abstract", f"exclude ({old}) -> full text"))
    for i, (code, note) in code_change.items():
        for tab, col in ((pre_i, "reason"), (sn_i, "note")):
            if i in tab.index and tab.at[i, "decision"] == "exclude" and tab.at[i, "code"] != code:
                changes.append((i, "title/abstract code", f"{tab.at[i, 'code']} -> {code}"))
                tab.loc[i, "code"] = code
                tab.loc[i, col] = f"{note} (code corrected in author verification)"
    pre, sn = pre_i.reset_index(), sn_i.reset_index()

    # ---- 2. Full-text decisions (sheets B, C, H, K) ----------------------------------------------------------------
    ft_i = ft.set_index("ID")
    title = {**dict(zip(pre.record_id, pre.title)), **dict(zip(sn.snowball_id, sn.title))}
    doi = {**{r.record_id: r.doi or (f"arXiv:{r.arxiv_id}" if r.arxiv_id else "") for r in pre.itertuples()},
           **dict(zip(sn.snowball_id, sn.doi))}

    def set_ft(i, decision, code, note, route=None):
        if i not in ft_i.index:
            ft_i.loc[i] = ["", title.get(i, ""), doi.get(i, ""), "", "", "", ""]
        old = (ft_i.at[i, "decision"], ft_i.at[i, "Exclusion code"])
        if route is not None:
            ft_i.at[i, "Retrieval route"] = route
        ft_i.loc[i, ["decision", "Exclusion code", "Reason / note"]] = [decision, code, note]
        if old != (decision, code):
            changes.append((i, "full text", f"{old[0] or 'new'} {old[1]} -> {decision} {code}".strip()))

    for _, r in r2["B_FullText"].iterrows():
        dec, code = s(r["Consensus decision"]), s(r["Consensus code"])
        if r.ID == "R1536":
            code = code or "I5"
        set_ft(r.ID, dec, code if dec == "exclude" else "", f"Author verification: {s(r['Consensus note'])}")
    for _, r in r2["C_NotRetrieved"].iterrows():
        dec, code = s(r["Consensus decision"]), s(r["Consensus code"])
        set_ft(r.ID, dec, code if dec == "exclude" else "", f"Retrieved in author verification: {s(r['Consensus note'])}",
               route="Retrieved during author verification")
    for _, r in r2["H_FullText_New"].iterrows():
        dec, code = s(r["Consensus decision"]), s(r["Consensus code"])
        set_ft(r.ID, dec, code if dec == "exclude" else "", f"Author verification (round 2): {s(r['Consensus reason'])}",
               route=s(r["Where obtained"]) or "Obtained during author verification")
    for _, r in r3["K_FullText_Pending"].iterrows():
        if s(r["Full text obtained (Y/N)"]) == "N":
            set_ft(r.ID, "not retrieved", "", f"Not retrieved in author verification: {s(r['Reason'])}", route="")
        else:
            dec, code = s(r["Decision"]), s(r["Code"])
            set_ft(r.ID, dec, code if dec == "exclude" else "", f"Author verification (round 3): {s(r['Reason'])}",
                   route=s(r["Where obtained"]))
    if not KEEP_S0152:
        set_ft("S0152", "exclude", "I5", "Full text in Serbian (English abstract only): fails I5, as for R1536. "
               "The authors' round-2 decision was include; excluded for consistency with the language criterion.")
    base_note = ft.set_index("ID").at["S0016", "Reason / note"].replace("Deviation 11", "Deviation 5")
    ft_i.loc["S0016", "Reason / note"] = f"{base_note}. Confirmed in author verification"

    # ---- 3. Extraction table --------------------------------------------------------------------------------------
    included = set(ft_i.index[ft_i.decision == "include"]) | {"METR"}
    ext_i = ext.set_index("ID")
    dx = r2["D_Extraction"]
    for (i, field), g in dx.groupby(["ID", "Field"]):
        if i in ext_i.index:
            new = resolve(g.to_dict("records"), "Recorded", "Corrected")
            if new != ext_i.at[i, field]:
                ext_i.at[i, field] = new
                changes.append((i, f"extraction {field}", "corrected"))
    assigned = Counter()
    who = {}
    for r in csv.DictReader(open(VER / "round1" / "extraction_verification.csv", encoding="utf-8")):
        who.setdefault(r["ID"], set()).update(["SSB", "KC"] if r["Assigned"] == "Both" else [r["Assigned"]])
    for i in ext_i.index:
        w = sorted(who.get(i, set()), reverse=True)
        ext_i.at[i, "Status"] = f"AI-assisted extraction; verified by {' and '.join(w)}" if w else ext_i.at[i, "Status"]
        assigned[" and ".join(w)] += 1

    new_rows, appraisal_new = [], {}
    src = {r.snowball_id: f"Snowballing ({r.route.split(':')[0]})" for r in sn.itertuples()}

    def add(r, status, note):
        i = r["ID"]
        if i not in included:
            return
        study = s(r["Study (author, year)"]).replace(" & ", " and ")
        new_rows.append({"ID": i, "Study (author, year)": study, "Venue / type": VENUE_MAP.get(i, s(r["Venue / type"])),
                         **{f: s(r[f]) for f in HEAD[3:8]}, "Include reason / notes": note, "RQ": s(r["RQ"]),
                         "Source": src.get(i, "Database search"), "DOI / arXiv": s(r["DOI / arXiv"]), "Status": status})
        appraisal_new[i] = [SETTING_MAP.get(s(r[k]), s(r[k])) if k == "Setting" else s(r[k]) for k in ITEMS]

    for _, r in r2["J_NewIncludes"].iterrows():
        add(r, f"AI-assisted extraction from full text (Claude in Chrome); checked by {s(r['Reviewers'])}, then by SSB and KC (round 3)",
            "Added in author verification (round 2)")
    for _, r in r3["L_NewIncludes"].iterrows():
        add(r, f"AI-assisted extraction from full text (Claude in Chrome); checked by {s(r['Reviewers'])}",
            "Added in author verification (round 2, sheet H)")
    # The authors' field-by-field check of the drafted rows (consensus/final_check_drafted_rows.xlsx)
    chk = pd.read_excel(CONS / "final_check_drafted_rows.xlsx", dtype=str).fillna("")
    checked_by = {}
    for _, c in chk.iterrows():
        checked_by.setdefault(c.ID, set()).add(c["Checked by"])
        if c["Correct (Y/N)"] == "N":
            val = c["Correct value (if N)"].split(" | Evidence:")[0].strip()
            if c.Field in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6"):
                val = val[0]
            val = DRAFT_FIX.get((c.ID, c.Field), val)
            drafts.loc[drafts.ID == c.ID, c.Field] = val
            changes.append((c.ID, f"drafted {c.Field}", "corrected in author check"))
    drafts = drafts.replace(GENDER_NEUTRAL[0], GENDER_NEUTRAL[1], regex=True)
    for i, lab in DRAFT_LABEL.items():
        drafts.loc[drafts.ID == i, "Study (author, year)"] = lab
    for _, r in drafts.iterrows():
        who_chk = " and ".join(sorted(checked_by.get(r.ID, set()), reverse=True))
        status = (f"AI-drafted extraction; checked by {who_chk}" if who_chk else
                  "AI-drafted extraction (basis in verification/consensus/drafted_extraction_round3_includes.csv); pending author check")
        add(r, status, "Added in author verification (round 3)")
    ext_i = ext_i[ext_i.index.isin(included)]
    table = pd.concat([ext_i.reset_index(), pd.DataFrame(new_rows)], ignore_index=True)[HEAD]
    missing = included - set(table.ID)
    if missing:
        raise SystemExit(f"included studies without an extraction row: {sorted(missing)}")
    biblio = []
    for i, lab in LABEL_FIX.items():
        k = table.index[table.ID == i][0]
        biblio.append((i, "Study (author, year)", table.at[k, "Study (author, year)"], lab))
        table.at[k, "Study (author, year)"] = lab
    for i, (new_id, venue) in ID_FIX.items():
        k = table.index[table.ID == i][0]
        if new_id:
            biblio.append((i, "DOI / arXiv", table.at[k, "DOI / arXiv"], new_id))
            table.at[k, "DOI / arXiv"] = new_id
        if venue:
            biblio.append((i, "Venue / type", table.at[k, "Venue / type"], venue))
            table.at[k, "Venue / type"] = venue
    pd.DataFrame(biblio, columns=["ID", "Field", "v1.0 value", "v1.1 value"]).to_csv(
        ROOT / "extraction" / "bibliographic_corrections.csv", index=False)
    table["_k"] = table["Study (author, year)"].str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii").str.lower()
    table = table.sort_values(["_k", "ID"]).drop(columns="_k")
    table.to_csv(ROOT / "extraction" / "extraction_table.csv", index=False)

    # ---- 4. Appraisal ---------------------------------------------------------------------------------------------
    lines = (BASE / "quality_appraisal_decisions.txt").read_text(encoding="utf-8").splitlines()
    header = [ln for ln in lines if ln.startswith("#")]
    appr = {}
    for ln in lines:
        if ln.strip() and not ln.startswith("#"):
            i, d, st, p, o, rg, q, out = ln.split("|")
            appr[i] = [d, st, p, o, rg, *q, out]
    ex = r2["E_Appraisal"]
    for (i, item), g in ex.groupby(["ID", "Item"]):
        if i in appr:
            k = ITEMS.index(item)
            new = resolve(g.to_dict("records"), "Recorded", "Reviewer value")
            if new != appr[i][k]:
                appr[i][k] = new
                changes.append((i, f"appraisal {item}", f"-> {new}"))
    appr.update(appraisal_new)
    appr = {i: v for i, v in appr.items() if i in included}
    header = [h.replace("128 included studies", f"{len(appr)} included studies") for h in header]
    header = [h.replace("LAB lab study", "LAB lab study, NR not reported") for h in header]
    header = [h + "; all U items were resolved in author verification" if h.startswith("# Q scores") else h for h in header]
    order = table.ID.tolist()
    (ROOT / "extraction" / "quality_appraisal_decisions.txt").write_text(
        "\n".join(header + [f"{i}|{'|'.join(appr[i][:5])}|{''.join(appr[i][5:11])}|{appr[i][11]}" for i in sorted(appr)]) + "\n",
        encoding="utf-8")

    rows = {r["ID"]: r for r in table.to_dict("records")}
    published_as = {"R0755": "2025"}
    qa = []
    for i in order:
        d, st, p, o, rg, *q, out = appr[i]
        q = q[:6]
        r = rows[i]
        qa.append({"ID": i, "Study": r["Study (author, year)"], "Design": d, "Setting": st, "Population": p, "Operations": o, "Regulated": rg,
                   **{f"Q{n + 1}": x for n, x in enumerate(q)}, "Score": sum(SCORE[x] for x in q), "Rating": rating(q), "Outcomes": out,
                   "Preprint": "Yes" if "arXiv" in r["Venue / type"] and i not in published_as else "No", "RQ": r["RQ"],
                   "Year": published_as.get(i, re.search(r"\((\d{4})", r["Study (author, year)"]).group(1))})
    pd.DataFrame(qa).to_csv(ROOT / "extraction" / "quality_appraisal.csv", index=False)

    # ---- 5. Logs ------------------------------------------------------------------------------------------------
    ft = ft_i.reset_index()
    ext_study = dict(zip(table.ID, table["Study (author, year)"]))
    ft["Study"] = [ext_study.get(i) or STUDY.get(i) or st for i, st in zip(ft.ID, ft.Study)]
    ft["_o"] = [(0 if i.startswith("R") else 1, i) for i in ft.ID]
    ft = ft.sort_values("_o").drop(columns="_o")
    pre.to_csv(ROOT / "screening" / "prescreen_log.csv", index=False)
    sn.to_csv(ROOT / "screening" / "snowball_prescreen_log.csv", index=False)
    ft.to_csv(ROOT / "screening" / "fulltext_screening_log.csv", index=False)
    nr = ft[ft.decision == "not retrieved"]
    pd.DataFrame({"ID": nr.ID, "Study": nr.Study, "Title": nr.Title, "DOI": nr.DOI,
                  "Link": ["https://doi.org/" + d if d.startswith("10.") else "" for d in nr.DOI],
                  "Found through": ["Database search" if i.startswith("R") else "Snowballing" for i in nr.ID]}
                 ).to_csv(ROOT / "screening" / "pending_full_text.csv", index=False)

    # ---- 6. PRISMA ----------------------------------------------------------------------------------------------
    dbft, sbft = ft[ft.ID.str.startswith("R")], ft[ft.ID.str.startswith("S")]
    sought = int((pre.decision == "include_for_full_text").sum())
    sb_sought = int((sn.decision == "pass_to_full_text").sum())
    assert sought == len(dbft) and sb_sought == len(sbft), (sought, len(dbft), sb_sought, len(sbft))
    basis = Counter(pre[pre.decision == "exclude"].basis)
    c = {"db_inc": int((dbft.decision == "include").sum()), "db_exc": int((dbft.decision == "exclude").sum()),
         "db_nr": int((dbft.decision == "not retrieved").sum()), "sb_inc": int((sbft.decision == "include").sum()),
         "sb_exc": int((sbft.decision == "exclude").sum()), "sb_nr": int((sbft.decision == "not retrieved").sum())}
    total_inc = c["db_inc"] + c["sb_inc"] + 1
    assert total_inc == len(table), (total_inc, len(table))
    counts = [["Identified: ACM Digital Library", 130], ["Identified: IEEE Xplore", 558], ["Identified: Scopus substitute (OpenAlex 949 + DBLP 7)", 956],
              ["Identified: arXiv", 231], ["TOTAL identified", 1875], ["After de-duplication", len(pre)], ["After title/abstract screening", sought],
              ["Included after full-text screening", c["db_inc"]], ["Added by snowballing", c["sb_inc"]], ["Added from other sources (METR)", 1],
              ["TOTAL included", total_inc], ["Detail: duplicates removed", 1875 - len(pre)],
              ["Detail: excluded by metadata rule", basis["rule"]], ["Detail: excluded on title", basis["title"]], ["Detail: excluded on abstract", basis["abstract"]],
              ["Detail: database reports assessed", c["db_inc"] + c["db_exc"]], ["Detail: database reports excluded at full text", c["db_exc"]],
              ["Detail: database reports not retrieved", c["db_nr"]], ["Detail: snowball candidates screened", len(sn)],
              ["Detail: snowball reports sought", sb_sought], ["Detail: snowball reports assessed", c["sb_inc"] + c["sb_exc"]],
              ["Detail: snowball reports excluded at full text", c["sb_exc"]], ["Detail: snowball reports not retrieved", c["sb_nr"]]]
    with open(ROOT / "prisma" / "prisma_counts.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["Stage (Screening)", "Count"], *counts])
    ta, ftx = Counter(pre.code[pre.code != ""]), Counter(dbft.loc[dbft.decision == "exclude", "Exclusion code"])
    sbx, sbf = Counter(sn.code[sn.code != ""]), Counter(sbft.loc[sbft.decision == "exclude", "Exclusion code"])
    with open(ROOT / "prisma" / "exclusions_by_code.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Code", "Title/abstract", "Full text (database)", "Snowball title/abstract", "Full text (snowball)"])
        for k in sorted(set(ta) | set(ftx) | set(sbx) | set(sbf)):
            w.writerow([k, ta[k], ftx[k], sbx[k], sbf[k]])
    draw(dict(counts), ROOT / "prisma" / "prisma_flow.png")

    # ---- 7. Workbook, evidence summary, change log -------------------------------------------------------------
    wb = Workbook()
    for name, df in (("Extraction", table), ("PRISMA counts", pd.DataFrame(counts, columns=["Stage (Screening)", "Count"]))):
        ws = wb.active if name == "Extraction" else wb.create_sheet(name)
        ws.title = name
        ws.append(list(df.columns))
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for row in df.itertuples(index=False):
            ws.append(list(row))
        for j in range(1, len(df.columns) + 1):
            ws.column_dimensions[ws.cell(1, j).column_letter].width = 26 if name == "Extraction" else 60
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
    wb.save(ROOT / "extraction" / "extraction_table.xlsx")

    summary = evidence(qa)
    (ROOT / "evidence" / "evidence_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    pd.DataFrame(changes, columns=["ID", "What", "Change"]).to_csv(VER / "applied_changes.csv", index=False)
    stats = {"prisma": dict(counts), "extraction_status": Counter(table.Status.str.split(";").str[0]),
             "verified_by": assigned, "changes": len(changes)}
    (VER / "final_numbers.json").write_text(json.dumps({**stats, "evidence": summary}, indent=1, default=dict), encoding="utf-8")
    for k, v in counts:
        print(f"{k}: {v}")
    print(json.dumps(summary["rating"]), len(changes), "changes")


DESIGNS = {"EXP": "Controlled experiment or randomized trial", "FIELD": "Field or longitudinal study with measured data", "SURV": "Survey",
           "QUAL": "Interviews, focus groups, or observation", "MIX": "Mixed methods", "ART": "Analysis of repositories or public posts",
           "REP": "Experience report or self-evaluated case"}
OUTCOMES = {"ADOPT": "Adoption or patterns of use", "PERCEIVED": "Perceived productivity or usefulness", "TRUST": "Trust or reliance",
            "EXPER": "Experience, wellbeing, identity, or cognitive load", "QUALITY": "Measured code quality or security",
            "VERIFY": "Review or verification work", "SPEED": "Measured task time", "ACTIVITY": "Measured activity or throughput",
            "COORD": "Coordination or collaboration", "DELIVERY": "Delivery or operations metrics"}
MEASURED = {"SPEED", "ACTIVITY", "DELIVERY", "QUALITY"}


def evidence(t):
    oc = Counter(o for x in t for o in x["Outcomes"].split("+"))
    return {
        "n": len(t),
        "design": {DESIGNS[k]: {"n": sum(x["Design"] == k for x in t), **{a: sum(x["Design"] == k and x["Rating"] == a for x in t)
                                                                           for a in ("High", "Medium", "Low", "Unverified")}} for k in DESIGNS},
        "rating": dict(Counter(x["Rating"] for x in t)),
        "outcomes": {OUTCOMES[k]: oc[k] for k in sorted(OUTCOMES, key=lambda k: -oc[k])},
        "any_measured": sum(bool(MEASURED & set(x["Outcomes"].split("+"))) for x in t),
        "experiments_and_field": sum(x["Design"] in ("EXP", "FIELD") for x in t),
        "survey_interview_mixed": sum(x["Design"] in ("SURV", "QUAL", "MIX") for x in t),
        "population": dict(Counter(x["Population"] for x in t)), "setting": dict(Counter(x["Setting"] for x in t)),
        "operations": dict(Counter(x["Operations"] for x in t)), "operations_studies": [x["Study"] for x in t if x["Operations"] in "YP"],
        "regulated": sum(x["Regulated"] == "Y" for x in t), "preprints": sum(x["Preprint"] == "Yes" for x in t),
        "since_2025": sum(int(x["Year"]) >= 2025 for x in t),
        "items_yes": {f"Q{n}": sum(x[f"Q{n}"] == "Y" for x in t) for n in range(1, 7)},
        "items_not_independent": sum(x["Q6"] in "PN" for x in t),
        "low": [x["Study"] for x in t if x["Rating"] == "Low"], "unverified": [x["Study"] for x in t if x["Rating"] == "Unverified"],
        "delivery": [x["Study"] for x in t if "DELIVERY" in x["Outcomes"]],
    }


def draw(counts, out):
    fig, ax = plt.subplots(figsize=(9.5, 10.5), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 112)
    ax.axis("off")

    def box(x, y, w, h, text, bold=False):
        ax.add_patch(plt.Rectangle((x, y), w, h, fill=True, facecolor="#ffffff", edgecolor="#333333", lw=0.9))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.2, fontweight="bold" if bold else "normal",
                color="#111111", linespacing=1.3)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", lw=0.9, color="#333333"))

    a, p = counts["After de-duplication"], counts["After title/abstract screening"]
    box(4, 95, 52, 14, f"Records identified (n = {counts['TOTAL identified']:,})\nACM 130 · IEEE 558 · arXiv 231\nOpenAlex + DBLP, substituting for Scopus 956")
    box(66, 97, 30, 10, f"Duplicates removed\n(n = {counts['Detail: duplicates removed']})")
    arrow(56, 102, 66, 102)
    arrow(30, 95, 30, 87)
    box(4, 76, 52, 11, f"Records screened on title and abstract\n(n = {a:,})")
    box(66, 76, 30, 11, f"Records excluded (n = {a - p:,})\nMetadata rule {counts['Detail: excluded by metadata rule']} · "
                        f"title {counts['Detail: excluded on title']}\nabstract {counts['Detail: excluded on abstract']}")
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
    plt.close(fig)


if __name__ == "__main__":
    main()

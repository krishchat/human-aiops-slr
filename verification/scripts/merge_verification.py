"""Round-1 merge of the two author verification workbooks.

Usage: python merge_verification.py   (run from this folder; needs pandas, openpyxl, scikit-learn)
Reads ../verification_SSB.xlsx, ../verification_KC.xlsx and the sheet-A answer key.
Writes per-sheet CSVs, disagreements.xlsx and round1_numbers.json into this folder.
"""
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

HERE = Path(__file__).resolve().parent
VER = HERE.parent
KEY = VER / "answer_key_DO_NOT_OPEN_until_sheet_A_done.csv"
WHO = {"SSB": VER / "verification_SSB.xlsx", "KC": VER / "verification_KC.xlsx"}

D_FIELDS = ["Venue / type", "AI capability", "Setting / participants", "Outcomes measured",
            "Reported effect", "Human-centered finding", "RQ", "DOI / arXiv"]
E_FIELDS = ["Design", "Setting", "Population", "Operations", "Regulated",
            "Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Outcomes"]
SCORE = {"Y": 1, "P": 0.5, "N": 0}


def load(sheet):
    out = {}
    for w, p in WHO.items():
        df = pd.read_excel(p, sheet_name=sheet, header=1, dtype=str)
        df = df.dropna(how="all")
        df["Reviewer"] = w
        out[w] = df
    return out


def rating(row, prefix):
    v = [row[f"{prefix}Q{i}"] for i in range(1, 7)]
    if any(x not in SCORE for x in v):
        return "Unverified"
    s = sum(SCORE[x] for x in v)
    return "High" if s >= 5 else "Medium" if s >= 3.5 else "Low"


def kappa(a, b):
    a, b = list(a), list(b)
    if len(set(a) | set(b)) < 2:
        return None  # undefined: only one category used
    return round(float(cohen_kappa_score(a, b)), 3)


nums, dis = {}, {}

# ---- Sheet A: blind title/abstract sample -------------------------------------------------
A = load("A_TitleAbstract_blind")
key = pd.read_csv(KEY, dtype=str)
key["recorded"] = key["recorded decision"].map(lambda x: "exclude" if x == "exclude" else "include")
m = key.merge(A["SSB"][["ID", "Your decision", "Your code", "Note"]], on="ID") \
       .merge(A["KC"][["ID", "Your decision", "Your code", "Note"]], on="ID", suffixes=("_SSB", "_KC"))
a = {"n": len(m),
     "kappa_SSB_KC": kappa(m["Your decision_SSB"], m["Your decision_KC"]),
     "agree_SSB_KC": int((m["Your decision_SSB"] == m["Your decision_KC"]).sum()),
     "kappa_SSB_recorded": kappa(m["Your decision_SSB"], m["recorded"]),
     "kappa_KC_recorded": kappa(m["Your decision_KC"], m["recorded"]),
     "agree_SSB_recorded": int((m["Your decision_SSB"] == m["recorded"]).sum()),
     "agree_KC_recorded": int((m["Your decision_KC"] == m["recorded"]).sum()),
     "recorded_exclude_both_authors_include": m[(m.recorded == "exclude") & (m["Your decision_SSB"] == "include") & (m["Your decision_KC"] == "include")]["ID"].tolist(),
     "recorded_include_both_authors_exclude": m[(m.recorded == "include") & (m["Your decision_SSB"] == "exclude") & (m["Your decision_KC"] == "exclude")]["ID"].tolist(),
     "by_stratum": {}}
for st, g in m.groupby("stratum"):
    a["by_stratum"][st] = {"n": len(g),
                           "SSB_KC": int((g["Your decision_SSB"] == g["Your decision_KC"]).sum()),
                           "SSB_recorded": int((g["Your decision_SSB"] == g.recorded).sum()),
                           "KC_recorded": int((g["Your decision_KC"] == g.recorded).sum())}
nums["A"] = a
m.to_csv(HERE / "title_abstract_sample_verification.csv", index=False)
dis["A_TitleAbstract"] = m[(m["Your decision_SSB"] != m["Your decision_KC"]) |
                           (m["Your decision_SSB"] != m.recorded) |
                           (m["Your decision_KC"] != m.recorded)].assign(Consensus="")

# ---- Sheet B: full-text decisions ----------------------------------------------------------
B = load("B_FullText")
b = pd.concat(B.values(), ignore_index=True)
b.to_csv(HERE / "fulltext_verification.csv", index=False)
bb = B["SSB"][B["SSB"].Assigned == "Both"].merge(B["KC"][B["KC"].Assigned == "Both"], on="ID", suffixes=("_SSB", "_KC"))
nums["B"] = {"reports_checked": int(b.ID.nunique()),
             "full_text_read_Y": int((b["Full text read (Y/N)"] == "Y").sum()),
             "full_text_read_N": int((b["Full text read (Y/N)"] == "N").sum()),
             "disagree_with_recorded": b[b["Agree (Y/N)"] == "N"][["ID", "Reviewer", "Recorded decision", "Recorded code", "Corrected decision"]].to_dict("records"),
             "overlap_n": len(bb),
             "overlap_agree": int((bb["Agree (Y/N)_SSB"] == bb["Agree (Y/N)_KC"]).sum())}
dis["B_FullText"] = b[b["Agree (Y/N)"] == "N"].assign(Consensus="")

# ---- Sheet C: not retrieved ----------------------------------------------------------------
C = load("C_NotRetrieved")
c = pd.concat(C.values(), ignore_index=True)
c.to_csv(HERE / "not_retrieved_followup.csv", index=False)
nums["C"] = {"n": len(c), "retrieved_now": int((c["Retrieved now (Y/N)"] == "Y").sum()),
             "new_decisions": c[c["Retrieved now (Y/N)"] == "Y"][["ID", "Study", "Your decision", "Reviewer"]].to_dict("records")}
dis["C_NotRetrieved"] = c[c["Retrieved now (Y/N)"] == "Y"].assign(Consensus="")

# ---- Sheet D: extraction -------------------------------------------------------------------
D = load("D_Extraction")
d = pd.concat(D.values(), ignore_index=True)
d.to_csv(HERE / "extraction_verification.csv", index=False)
db = D["SSB"][D["SSB"].Assigned == "Both"].merge(D["KC"][D["KC"].Assigned == "Both"], on="ID", suffixes=("_SSB", "_KC"))
nd = {"studies_checked": int(d.ID.nunique()), "rows_checked": len(d), "fields": {}}
rows = []
for f in D_FIELDS:
    nd["fields"][f] = int((d[f + " OK (Y/N)"] == "N").sum())
    for _, r in d[d[f + " OK (Y/N)"] == "N"].iterrows():
        rows.append({"ID": r.ID, "Reviewer": r.Reviewer, "Assigned": r.Assigned, "Field": f,
                     "Recorded": r[f], "Corrected": r[f + " corrected"], "Consensus": ""})
    for _, r in db[db[f + " OK (Y/N)_SSB"] != db[f + " OK (Y/N)_KC"]].iterrows():
        rows.append({"ID": r.ID, "Reviewer": "Both disagree", "Assigned": "Both", "Field": f, "Recorded": r[f + "_SSB"],
                     "Corrected": f"SSB: {r[f + ' corrected_SSB']} | KC: {r[f + ' corrected_KC']}", "Consensus": ""})
nd["fields_wrong_total"] = sum(nd["fields"].values())
nd["fields_checked_total"] = len(d) * len(D_FIELDS)
nd["rows_with_any_correction"] = int((sum((d[f + " OK (Y/N)"] == "N") for f in D_FIELDS) > 0).sum())
nd["overlap_n"] = len(db)
nd["overlap_flag_agreement"] = int(sum((db[f + " OK (Y/N)_SSB"] == db[f + " OK (Y/N)_KC"]).sum() for f in D_FIELDS))
nd["overlap_flag_total"] = len(db) * len(D_FIELDS)
nums["D"] = nd
dis["D_Extraction"] = pd.DataFrame(rows)

# ---- Sheet E: appraisal --------------------------------------------------------------------
E = load("E_Appraisal")
for w in E:
    E[w]["Your rating"] = E[w].apply(lambda r: rating(r, "Your "), axis=1)
e = pd.concat(E.values(), ignore_index=True)
e.to_csv(HERE / "appraisal_verification.csv", index=False)
eb = E["SSB"][E["SSB"].Assigned == "Both"].merge(E["KC"][E["KC"].Assigned == "Both"], on="ID", suffixes=("_SSB", "_KC"))
ne = {"studies_checked": int(e.ID.nunique()),
      "items_changed_vs_recorded": int(sum((e["Your " + f] != e[f]).sum() for f in E_FIELDS)),
      "items_total": len(e) * len(E_FIELDS),
      "rows_with_any_change": int((sum((e["Your " + f] != e[f]) for f in E_FIELDS) > 0).sum()),
      "rating_changes": e[e["Your rating"] != e["Rating"]][["ID", "Reviewer", "Rating", "Your rating"]].to_dict("records"),
      "overlap_n": len(eb),
      "overlap_item_agreement": int(sum((eb["Your " + f + "_SSB"] == eb["Your " + f + "_KC"]).sum() for f in E_FIELDS)),
      "overlap_items": len(eb) * len(E_FIELDS),
      "overlap_kappa_by_item": {f: kappa(eb["Your " + f + "_SSB"], eb["Your " + f + "_KC"]) for f in E_FIELDS}}
nums["E"] = ne
rows = []
for f in E_FIELDS:
    for _, r in e[e["Your " + f] != e[f]].iterrows():
        rows.append({"ID": r.ID, "Reviewer": r.Reviewer, "Assigned": r.Assigned, "Item": f, "Recorded": r[f], "Reviewer value": r["Your " + f], "Consensus": ""})
    for _, r in eb[eb["Your " + f + "_SSB"] != eb["Your " + f + "_KC"]].iterrows():
        rows.append({"ID": r.ID, "Reviewer": "Both disagree", "Assigned": "Both", "Item": f, "Recorded": r[f + "_SSB"],
                     "Reviewer value": f"SSB: {r['Your ' + f + '_SSB']} | KC: {r['Your ' + f + '_KC']}", "Consensus": ""})
dis["E_Appraisal"] = pd.DataFrame(rows)

# ---- Sheet F: references -------------------------------------------------------------------
F = load("F_References")
fr = pd.concat(F.values(), ignore_index=True)
fr.to_csv(HERE / "reference_corrections.csv", index=False)
nums["F"] = {"refs_checked": int(fr.Ref.nunique()), "by_list": fr.groupby("List").Ref.nunique().to_dict(),
             "corrected": int((fr["Correct (Y/N)"] == "N").sum()),
             "corrected_by_list": fr[fr["Correct (Y/N)"] == "N"].groupby("List").Ref.nunique().to_dict()}
dis["F_References"] = fr[fr["Correct (Y/N)"] == "N"].assign(Consensus="")

# ---- Sheet G: claims -----------------------------------------------------------------------
G = load("G_ManuscriptClaims")
g = pd.concat(G.values(), ignore_index=True)
g.to_csv(HERE / "claims_verification.csv", index=False)
reword = g["Corrected wording"].fillna("").str.strip().str.lower().isin(["", "no change"])
nums["G"] = {"claims_checked": int(g.Claim.nunique()),
             "not_supported_or_uncheckable": g[g["Supported by the paper (Y/N)"] == "N"].Claim.tolist(),
             "rewording_proposed": g[~reword].Claim.tolist()}
dis["G_Claims"] = g[(g["Supported by the paper (Y/N)"] == "N") | ~reword].assign(Consensus="")

# ---- write ---------------------------------------------------------------------------------
with pd.ExcelWriter(HERE / "disagreements.xlsx") as xw:
    for k, v in dis.items():
        v.to_excel(xw, sheet_name=k[:31], index=False)
(HERE / "round1_numbers.json").write_text(json.dumps(nums, indent=2, default=str))
print(json.dumps(nums, indent=2, default=str))

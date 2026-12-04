"""Cohen's kappa and a disagreement list for two reviewers.

Usage: compute_kappa.py <decisions.csv> <column A> <column B> [--out disagreements.csv]

Takes a CSV with a `title` column and one column per reviewer holding include/exclude/maybe,
for example the overlap sheet of the author verification workbook.
"Maybe" counts as include, since it sends the record on to full text.
"""
import argparse
import csv
from collections import Counter


def label(value):
    v = (value or "").strip().lower()
    if v.startswith(("includ", "maybe", "yes")):
        return "include"
    if v.startswith(("exclud", "no")):
        return "exclude"
    return None


def decisions(row, reviewer):
    return label(row.get(reviewer))


def kappa(pairs):
    n = len(pairs)
    agree = sum(a == b for a, b in pairs) / n
    a_inc = sum(a == "include" for a, _ in pairs) / n
    b_inc = sum(b == "include" for _, b in pairs) / n
    chance = a_inc * b_inc + (1 - a_inc) * (1 - b_inc)
    return agree, (agree - chance) / (1 - chance) if chance < 1 else 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("reviewer_a")
    ap.add_argument("reviewer_b")
    ap.add_argument("--out", default="disagreements.csv")
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.export, encoding="utf-8-sig", newline="")))
    pairs, missing, disagree = [], 0, []
    for row in rows:
        a, b = decisions(row, args.reviewer_a), decisions(row, args.reviewer_b)
        if not a or not b:
            missing += 1
            continue
        pairs.append((a, b))
        if a != b:
            disagree.append([row.get("title", ""), a, b])
    if not pairs:
        raise SystemExit("No record has decisions from both reviewers; check the reviewer names match the export.")
    agree, k = kappa(pairs)
    print(f"records with both decisions: {len(pairs)}; missing a decision: {missing}")
    print("counts (A, B):", dict(Counter(pairs)))
    print(f"percent agreement: {agree:.3f}")
    print(f"Cohen's kappa: {k:.3f}")
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["title", args.reviewer_a, args.reviewer_b, "resolved decision"])
        w.writerows(d + [""] for d in disagree)
    print(f"{len(disagree)} disagreements written to {args.out}")


if __name__ == "__main__":
    main()

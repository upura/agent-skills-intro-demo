#!/usr/bin/env python3
"""Deterministic CSV quality, leakage, and split-strategy checker (stdlib only)."""

import argparse
import csv
import json
import math
import re
from collections import Counter


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def try_float(val):
    if val is None or val == "":
        return None
    try:
        return float(val)
    except ValueError:
        return None


def pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    denx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    deny = math.sqrt(sum((y - my) ** 2 for y in ys))
    if denx == 0 or deny == 0:
        return None
    return num / (denx * deny)


def analyze(csv_path, target_col=None):
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        rows = list(reader)

    if not columns:
        raise ValueError("CSV has no header columns.")
    if target_col is None:
        target_col = columns[-1]
    if target_col not in columns:
        raise ValueError(f"Target column '{target_col}' not found in {columns}")

    n_rows = len(rows)
    row_tuples = [tuple(r[c] for c in columns) for r in rows]
    exact_duplicates = n_rows - len(set(row_tuples))

    missing_rates = {}
    date_columns = []
    group_columns = []
    leakage_candidates = []

    target_vals = [try_float(r[target_col]) for r in rows]
    target_counts = Counter(r[target_col] for r in rows if r[target_col] != "")

    for col in columns:
        vals = [r[col] for r in rows]
        missing = sum(1 for v in vals if v is None or v.strip() == "")
        if missing > 0:
            missing_rates[col] = {
                "missing_count": missing,
                "missing_rate_pct": round(100.0 * missing / max(n_rows, 1), 1),
            }

        non_empty = [v for v in vals if v and v.strip() != ""]
        if non_empty and sum(1 for v in non_empty[:50] if DATE_RE.match(v)) / min(len(non_empty), 50) > 0.8:
            date_columns.append({"column": col, "min": min(non_empty), "max": max(non_empty)})

        if col != target_col and ("id" in col.lower()):
            n_unique = len(set(non_empty))
            if 1 < n_unique < n_rows:
                group_columns.append({
                    "column": col,
                    "unique_count": n_unique,
                    "total_rows": n_rows,
                    "avg_rows_per_id": round(n_rows / n_unique, 2),
                })

        if col != target_col:
            pairs = [
                (try_float(r[col]), tv)
                for r, tv in zip(rows, target_vals)
                if try_float(r[col]) is not None and tv is not None
            ]
            if pairs:
                corr = pearson([p[0] for p in pairs], [p[1] for p in pairs])
                if corr is not None and abs(corr) >= 0.85:
                    leakage_candidates.append({
                        "column": col,
                        "pearson_corr_with_target": round(corr, 4),
                        "severity": "HIGH",
                    })

    positive_rate = None
    if set(target_counts.keys()).issubset({"0", "1"}):
        pos = target_counts.get("1", 0)
        tot = sum(target_counts.values())
        positive_rate = round(100.0 * pos / max(tot, 1), 1)

    return {
        "file": csv_path,
        "rows": n_rows,
        "columns": columns,
        "target_column": target_col,
        "target_distribution": dict(target_counts),
        "target_positive_rate_pct": positive_rate,
        "exact_duplicate_rows": exact_duplicates,
        "missing_columns": missing_rates,
        "leakage_candidates": leakage_candidates,
        "group_columns": group_columns,
        "date_columns": date_columns,
    }


def main():
    parser = argparse.ArgumentParser(description="Check CSV quality and leakage risks.")
    parser.add_argument("csv_path", help="Path to CSV file")
    parser.add_argument("--target", default=None, help="Target column name (default: last column)")
    args = parser.parse_args()
    result = analyze(args.csv_path, args.target)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

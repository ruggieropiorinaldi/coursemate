"""Summarizes a labeled results CSV for RQ1 and RQ2.

Usage:
    docker compose exec backend python -m app.evaluation.summary /evaluation/results/<file>.csv

Expected labels (written by hand):
    label     : correct | partly | wrong        (RQ1, rag rows)
    supported : yes | no                        (RQ2, rag and no_rag rows)
Results are given as counts with a 95% Wilson confidence interval.
"""
import csv
import math
import sys
from statistics import median


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def fmt(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    pct = 100 * k / n if n else 0
    return f"{k}/{n} ({pct:.0f}%, 95% CI {100*lo:.0f}-{100*hi:.0f}%)"


def main(path: str):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rag = [r for r in rows if r["mode"] == "rag"]
    no_rag = [r for r in rows if r["mode"] == "no_rag"]

    print("RQ1 - Coverage (rag answers)")
    labeled = [r for r in rag if r["label"]]
    for lab in ("correct", "partly", "wrong"):
        print(f"  {lab:8s}: {fmt(sum(r['label'] == lab for r in labeled), len(labeled))}")
    inside = [r for r in labeled if r["in_material"] == "yes"]
    print(f"  in material, correct: {fmt(sum(r['label'] == 'correct' for r in inside), len(inside))}")
    outside = [r for r in rag if r["in_material"] == "no"]
    refused = sum(r["label"] == "correct" for r in outside)
    by_threshold = sum(r["answered_from_material"] == "False" for r in outside)
    print(f"  not in material, refused: {fmt(refused, len(outside))}"
          f" (by the threshold: {by_threshold}, by the LLM: {refused - by_threshold})")

    print("\nRQ2 - Source adherence (answers supported by the sources)")
    for name, group in (("rag", rag), ("no_rag", no_rag)):
        lab = [r for r in group if r["supported"]]
        print(f"  {name:7s}: {fmt(sum(r['supported'] == 'yes' for r in lab), len(lab))}")

    print("\nLatency (median)")
    for name, group in (("rag", rag), ("no_rag", no_rag)):
        lat = [int(r["latency_ms"]) for r in group if r["latency_ms"]]
        if lat:
            print(f"  {name:7s}: {median(lat)/1000:.1f} s over {len(lat)} answers")


if __name__ == "__main__":
    main(sys.argv[1])

"""Runs the test set for the evaluation (RQ1, RQ2) and writes a CSV to label.

Usage (inside the backend container):
    docker compose exec backend python -m app.evaluation.run \
        --course-id 1 --testset /evaluation/testset.csv --runs 3

For each question it asks the system in two setups, with the same LLM:
    rag     -> RAGService.ask()                  (retrieval + citations)
    no_rag  -> RAGService.ask_without_retrieval() (same LLM, no retrieval)
The columns "label" and "supported" are left empty: they are filled in by
hand following evaluation/LABELING_RULES.md.
"""
from __future__ import annotations

import argparse
import csv
import os
from datetime import datetime

from app.api.container import Container
from app.application import prompts
from app.config import get_settings
from app.domain.entities import Role

FIELDS = [
    "id", "question", "in_material", "mode", "run", "answer", "answered_from_material",
    "citations", "latency_ms", "label", "supported",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--course-id", type=int, required=True)
    parser.add_argument("--testset", default="/evaluation/testset.csv")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--out-dir", default="/evaluation/results")
    parser.add_argument("--no-baseline", action="store_true", help="skip the no-RAG setup")
    args = parser.parse_args()

    settings = get_settings()
    c = Container(settings)
    evaluator = c.auth_service.ensure_user("evaluator@coursemate.local", "evaluator123",
                                           "Evaluator", Role.STUDENT)

    with open(args.testset, newline="", encoding="utf-8") as f:
        questions = list(csv.DictReader(f))

    os.makedirs(args.out_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    out_path = os.path.join(args.out_dir, f"results-{stamp}-{c.llm.name.replace(':', '_')}.csv")

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for q in questions:
            for run in range(1, args.runs + 1):
                a = c.rag_service.ask(args.course_id, evaluator.id, q["question"])  # type: ignore[arg-type]
                writer.writerow({
                    "id": q["id"], "question": q["question"], "in_material": q.get("in_material", ""),
                    "mode": "rag", "run": run, "answer": a.text,
                    "answered_from_material": a.answered_from_material,
                    "citations": "; ".join(f"{x.filename} p.{x.page}" for x in a.citations),
                    "latency_ms": a.latency_ms, "label": "", "supported": "",
                })
                if not args.no_baseline:
                    b = c.rag_service.ask_without_retrieval(q["question"])
                    writer.writerow({
                        "id": q["id"], "question": q["question"],
                        "in_material": q.get("in_material", ""), "mode": "no_rag", "run": run,
                        "answer": b.text, "answered_from_material": "", "citations": "",
                        "latency_ms": b.latency_ms, "label": "", "supported": "",
                    })
                f.flush()
            print(f"question {q['id']} done")

    print(f"\nSaved: {out_path}")
    print(f"LLM: {c.llm.name} | embeddings: {c.embeddings.name} | chunking: {c.chunking.name} | "
          f"top_k: {settings.top_k} | threshold: {settings.relevance_threshold} | "
          f"prompt: {prompts.PROMPT_VERSION}")


if __name__ == "__main__":
    main()

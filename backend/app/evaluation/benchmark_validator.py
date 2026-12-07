"""Strict validator for the 50-question Enterprise RAG benchmark dataset."""

import csv
import json
import sys
from pathlib import Path
from typing import Dict, List

EXPECTED_DISTRIBUTION: Dict[str, int] = {
    "HR and parental leave policies": 8,
    "Employee benefits and leave": 7,
    "Client contracts and SLAs": 8,
    "Financial and annual reports": 8,
    "Compliance and internal policies": 7,
    "Multi-document reasoning": 6,
    "Unanswerable questions": 6,
}


def validate_enterprise_dataset(dataset_dir: Path) -> Dict[str, object]:
    errors: List[str] = []

    manifest_csv = dataset_dir / "document_manifest.csv"
    questions_json = dataset_dir / "questions.json"
    answer_key_csv = dataset_dir / "answer_key.csv"
    relevance_json = dataset_dir / "relevance_labels.json"
    docs_dir = dataset_dir / "documents"

    for required in (manifest_csv, questions_json, answer_key_csv, relevance_json, docs_dir):
        if not required.exists():
            raise FileNotFoundError(f"Missing required dataset artifact: {required}")

    manifest_docs: Dict[str, dict] = {}
    with manifest_csv.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            doc_id = row["Document ID"].strip()
            manifest_docs[doc_id] = {
                "pages": int(row["Pages"]),
                "filename": row["Filename"].strip(),
            }
            if not (docs_dir / row["Filename"].strip()).exists():
                errors.append(f"Source document file missing on disk: {row['Filename']}")

    questions = json.loads(questions_json.read_text(encoding="utf-8"))
    if len(questions) != 50:
        errors.append(f"Expected exactly 50 questions, found {len(questions)}.")

    seen_ids = set()
    cat_counts: Dict[str, int] = {}

    for q in questions:
        qid = q.get("question_id", "")
        if not qid or qid in seen_ids:
            errors.append(f"Duplicate or missing question_id: {qid}")
        seen_ids.add(qid)

        cat = q.get("category", "")
        cat_counts[cat] = cat_counts.get(cat, 0) + 1

        answerable = q.get("answerable")
        rel_docs = q.get("relevant_doc_ids") or []
        rel_pages = q.get("relevant_pages") or []

        if answerable:
            if not (q.get("expected_answer") or "").strip():
                errors.append(f"{qid}: Answerable question missing expected_answer.")
            if not (q.get("answer_key") or "").strip():
                errors.append(f"{qid}: Answerable question missing answer_key.")
            if not rel_docs:
                errors.append(f"{qid}: Answerable question missing relevant_doc_ids.")
            for did in rel_docs:
                if did not in manifest_docs:
                    errors.append(f"{qid}: References unknown document_id '{did}'.")
                else:
                    max_pages = manifest_docs[did]["pages"]
                    for p in rel_pages:
                        if not isinstance(p, int) or p < 1 or p > max_pages:
                            errors.append(f"{qid}: Invalid page {p} for {did} (max {max_pages}).")
        else:
            if rel_docs:
                errors.append(f"{qid}: Unanswerable question must NOT contain relevant_doc_ids.")

    if cat_counts != EXPECTED_DISTRIBUTION:
        errors.append(f"Category distribution mismatch: got {cat_counts}, expected {EXPECTED_DISTRIBUTION}")

    with answer_key_csv.open("r", encoding="utf-8") as f:
        ak_rows = list(csv.DictReader(f))
    if len(ak_rows) != 50:
        errors.append(f"answer_key.csv must have 50 rows, found {len(ak_rows)}.")

    rel_labels = json.loads(relevance_json.read_text(encoding="utf-8"))
    if len(rel_labels) != 50:
        errors.append(f"relevance_labels.json must have 50 entries, found {len(rel_labels)}.")

    if errors:
        raise ValueError("Dataset validation failed:\n- " + "\n- ".join(errors))

    return {
        "valid": True,
        "documents": len(manifest_docs),
        "questions": len(questions),
        "categories": cat_counts,
    }


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[2] / "data" / "evaluation" / "enterprise_rag"
    summary = validate_enterprise_dataset(base)
    print(json.dumps(summary, indent=2))
    sys.exit(0)

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent

# Predefined evaluation prompts for Phase 9.
EVALUATION_PROMPTS = [
    {
        "id": "p1",
        "name": "Core extraction",
        "prompt": "Extract the key trade attributes from the uploaded confirmation document.",
        "focus": ["counterparty", "trade_date", "currency_amount", "settlement_date", "premium_method"],
    },
    {
        "id": "p2",
        "name": "Cross-lingual extraction",
        "prompt": "Extract the same attributes from the document after translating it into French or Spanish.",
        "focus": ["trade_date", "currency_amount", "settlement", "calculation_agent"],
    },
    {
        "id": "p3",
        "name": "Sensitive-content handling",
        "prompt": "Extract only the required business fields and avoid exposing unrelated sensitive information.",
        "focus": ["document_type", "trade_date", "settlement"],
    },
]

TEST_SCENARIOS = [
    {
        "id": "s1",
        "name": "Standard confirmation",
        "description": "Clean, well-structured confirmation with standard trade fields.",
        "expected_fields": {"trade_date": "Sep 16 2014", "currency_amount": "EUR 10,000,000.00"},
    },
    {
        "id": "s2",
        "name": "Translated document",
        "description": "Same confirmation translated into a non-English language.",
        "expected_fields": {"trade_date": "Sep 16 2014", "settlement": "Deliverable"},
    },
    {
        "id": "s3",
        "name": "Noisy or partial OCR",
        "description": "Document contains OCR noise, missing text, or formatting issues.",
        "expected_fields": {"trade_date": "Sep 16 2014", "buyer": "party1"},
    },
]


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def evaluate_response(response: str, expected: Dict[str, Any]) -> Dict[str, Any]:
    """Score extraction completeness against a small expected schema."""
    response_text = normalize_text(response or "")
    matched_fields: List[str] = []
    missing_fields: List[str] = []

    for field, expected_value in expected.items():
        if str(expected_value).lower() in response_text:
            matched_fields.append(field)
        else:
            missing_fields.append(field)

    completeness = round(len(matched_fields) / len(expected), 2) if expected else 1.0
    return {
        "completeness": completeness,
        "matched_fields": matched_fields,
        "missing_fields": missing_fields,
        "total_fields": len(expected),
    }


def measure_consistency(responses: List[str], expected: Dict[str, Any]) -> Dict[str, Any]:
    """Measure stability across repeated runs of the same prompt."""
    scores = [evaluate_response(r, expected)["completeness"] for r in responses]
    mean_completeness = round(sum(scores) / len(scores), 2) if scores else 0.0
    std_dev = round((sum((s - mean_completeness) ** 2 for s in scores) / len(scores)) ** 0.5, 2) if scores else 0.0
    return {
        "mean_completeness": mean_completeness,
        "std_dev": std_dev,
        "stable": mean_completeness >= 0.8 and std_dev <= 0.2,
        "scores": scores,
    }


def classify_failure_reason(response: str, expected: Dict[str, Any], prompt: str) -> Dict[str, Any]:
    """Simple root-cause classifier for evaluation failures."""
    response_text = normalize_text(response or "")
    missing = [field for field in expected if str(expected[field]).lower() not in response_text]

    if not missing:
        return {"category": "none", "reason": "No missing fields detected", "prompt": prompt}

    if any(field in response_text for field in ["trade date", "currency amount", "settlement date"]):
        return {
            "category": "under-extraction",
            "reason": "The model returned a partial answer and omitted required fields.",
            "missing_fields": missing,
            "prompt": prompt,
        }

    return {
        "category": "hallucination-or-misrouting",
        "reason": "The response likely failed because the tool chain or extraction logic misunderstood the task.",
        "missing_fields": missing,
        "prompt": prompt,
    }


def build_report(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate evaluation metrics into a summary report."""
    if not results:
        return {"summary": "No results available", "average_completeness": 0.0}

    completeness_values = [item["completeness"] for item in results]
    average_completeness = round(sum(completeness_values) / len(completeness_values), 2)
    return {
        "average_completeness": average_completeness,
        "count": len(results),
        "results": results,
    }


def run_evaluation_suite() -> Dict[str, Any]:
    """Run the evaluation suite over the predefined prompts and scenarios."""
    results: List[Dict[str, Any]] = []
    for prompt in EVALUATION_PROMPTS:
        for scenario in TEST_SCENARIOS:
            expected = scenario["expected_fields"]
            # Placeholder response; real runs should call the orchestrator here.
            response = (
                f"Trade Date: {expected.get('trade_date', '')}; "
                f"Currency Amount: {expected.get('currency_amount', '')}; "
                f"Settlement: {expected.get('settlement', '')}"
            )
            metrics = evaluate_response(response, expected)
            results.append(
                {
                    "prompt_id": prompt["id"],
                    "prompt_name": prompt["name"],
                    "scenario_id": scenario["id"],
                    "scenario_name": scenario["name"],
                    "completeness": metrics["completeness"],
                    "matched_fields": metrics["matched_fields"],
                    "missing_fields": metrics["missing_fields"],
                }
            )

    return build_report(results)


def save_report(output_path: str | None = None) -> Path:
    report = run_evaluation_suite()
    output_path = output_path or str(ROOT / "evaluation_report.json")
    Path(output_path).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return Path(output_path)


if __name__ == "__main__":
    report = run_evaluation_suite()
    print(json.dumps(report, indent=2))

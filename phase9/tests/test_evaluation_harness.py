import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "evaluation_harness.py"

spec = importlib.util.spec_from_file_location("evaluation_harness", MODULE_PATH)
assert spec is not None
loader = spec.loader
assert loader is not None

evaluation_harness = importlib.util.module_from_spec(spec)
loader.exec_module(evaluation_harness)


class EvaluationHarnessTests(unittest.TestCase):
    def test_evaluate_response_counts_expected_fields(self):
        expected = {"trade_date": "Sep 16 2014", "buyer": "party1"}
        response = "Trade Date: Sep 16 2014. Buyer: party1"
        metrics = evaluation_harness.evaluate_response(response, expected)
        self.assertEqual(metrics["completeness"], 1.0)
        self.assertEqual(metrics["matched_fields"], ["trade_date", "buyer"])

    def test_measure_consistency_detects_instability(self):
        expected = {"trade_date": "Sep 16 2014"}
        responses = ["Trade Date: Sep 16 2014", "Trade Date: Sep 16 2014", "Missing value"]
        metrics = evaluation_harness.measure_consistency(responses, expected)
        self.assertLess(metrics["mean_completeness"], 1.0)
        self.assertFalse(metrics["stable"])

    def test_classify_failure_reason_handles_missing_fields(self):
        expected = {"settlement_date": "Mar 16 2015"}
        response = "Trade Date: Sep 16 2014"
        reason = evaluation_harness.classify_failure_reason(response, expected, "Extract trade attributes")
        self.assertEqual(reason["category"], "under-extraction")


if __name__ == "__main__":
    unittest.main()

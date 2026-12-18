import tempfile
import unittest
from pathlib import Path
from run_analysis import analyze, ROOT

class ControlComparisonTest(unittest.TestCase):
    def test_demo_exact_counts(self):
        broad, narrow = analyze(ROOT / "demo.csv")
        self.assertEqual((broad["transactions"], broad["alerts"], broad["tp"], broad["fp"], broad["fn"]), (20, 12, 5, 7, 1))
        self.assertEqual((narrow["transactions"], narrow["alerts"], narrow["tp"], narrow["fp"], narrow["fn"]), (20, 4, 2, 2, 4))
        self.assertEqual((broad["precision_pct"], broad["recall_pct"]), (41.67, 83.33))
        self.assertEqual((narrow["precision_pct"], narrow["recall_pct"]), (50.0, 33.33))

    def test_no_alerts_precision_is_undefined(self):
        rows = analyze(ROOT / "demo.csv", 10000, 20000)
        self.assertEqual(rows[0]["alerts"], 0)
        self.assertIsNone(rows[0]["precision_pct"])
        self.assertEqual(rows[0]["recall_pct"], 0.0)

    def test_no_fraud_recall_is_undefined(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "clean.csv"
            p.write_text("amount,isFraud\n100,0\n2000,0\n")
            self.assertIsNone(analyze(p)[0]["recall_pct"])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            analyze(ROOT / "demo.csv", 5, 5)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.csv"
            for value in ("nan,0", "-1,1", "20,2", "20,x"):
                p.write_text(f"amount,isFraud\n{value}\n")
                with self.assertRaises(ValueError):
                    analyze(p)

if __name__ == "__main__":
    unittest.main()

import os
import tempfile
import unittest
import zipfile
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

    def test_chronological_split(self):
        rows = analyze(ROOT / "demo.csv", split=3)
        self.assertEqual([r["period"] for r in rows], ["earlier", "earlier", "later", "later"])
        self.assertEqual([r["transactions"] for r in rows], [10, 10, 10, 10])
        self.assertEqual([r["tp"] for r in rows], [1, 0, 4, 2])
        self.assertEqual([r["fn"] for r in rows], [1, 2, 0, 2])
        with self.assertRaises(ValueError):
            analyze(ROOT / "demo.csv", split=5)

    def test_zip_matches_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "dataset.zip"
            with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.write(ROOT / "demo.csv", "nested/demo.csv")
            self.assertEqual(analyze(p, split=3), analyze(ROOT / "demo.csv", split=3))
            with zipfile.ZipFile(p, "a") as archive:
                archive.writestr("another.csv", "amount,isFraud\n1,0\n")
            with self.assertRaises(ValueError):
                analyze(p)

    def test_missing_step_or_invalid_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.csv"
            p.write_text("amount,isFraud\n100,0\n")
            with self.assertRaises(ValueError):
                analyze(p, split=2)
            p.write_text("step,amount,isFraud\nbad,100,0\n")
            with self.assertRaises(ValueError):
                analyze(p, split=2)

    @unittest.skipUnless(os.environ.get("PAYSIM_SCALE_TEST") == "1", "optional dataset-sized scale test")
    def test_dataset_scale_counts(self):
        n = 6_362_620
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "scale.csv"
            with p.open("w") as file:
                file.write("step,amount,isFraud\n")
                for i in range(n):
                    file.write(f"{1 if i < n // 2 else 2},{500 + 500 * (i % 6)},{int(i % 10 == 0)}\n")
            rows = analyze(p, split=2)
            self.assertEqual(len(rows), 4)
            expected = {}
            for i in range(n):
                period = "earlier" if i < n // 2 else "later"
                amount, fraud = 500 + 500 * (i % 6), i % 10 == 0
                for threshold in (1000, 2000):
                    counts = expected.setdefault((period, threshold), [0, 0, 0, 0, 0])
                    alert = amount >= threshold
                    counts[0] += 1
                    counts[1] += alert
                    counts[2] += alert and fraud
                    counts[3] += alert and not fraud
                    counts[4] += not alert and fraud
            for row in rows:
                self.assertEqual(
                    [row[k] for k in ("transactions", "alerts", "tp", "fp", "fn")],
                    expected[row["period"], row["threshold"]]
                )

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

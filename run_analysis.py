"""Run a small SQL control comparison on an illustrative fixture or a PaySim CSV."""
import argparse
import csv
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def load(conn, path):
    conn.execute("CREATE TABLE transactions(amount REAL NOT NULL, is_fraud INTEGER NOT NULL)")
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required = {"amount", "isFraud"}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError("CSV must contain amount and isFraud columns")
        batch = []
        count = 0
        for row_no, row in enumerate(reader, start=2):
            try:
                amount = float(row["amount"])
                label = int(row["isFraud"])
                if not math.isfinite(amount) or amount < 0 or label not in (0, 1):
                    raise ValueError()
            except (TypeError, ValueError):
                raise ValueError(f"Invalid amount or fraud label on CSV row {row_no}") from None
            batch.append((amount, label))
            count += 1
            if len(batch) == 10000:
                conn.executemany("INSERT INTO transactions VALUES (?, ?)", batch)
                batch.clear()
        conn.executemany("INSERT INTO transactions VALUES (?, ?)", batch)
    if count == 0:
        raise ValueError("No transactions in CSV")
    conn.commit()
    return count

def analyze(path, lower=1000, upper=2000):
    if not (math.isfinite(lower) and math.isfinite(upper) and 0 <= lower < upper):
        raise ValueError("Thresholds must be finite and increasing, with lower >= 0")
    with sqlite3.connect(":memory:") as conn:
        conn.row_factory = sqlite3.Row
        load(conn, path)
        return [dict(r) for r in conn.execute(
            (ROOT / "analysis.sql").read_text(), {"lower": lower, "upper": upper}
        )]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, nargs="?", default=ROOT / "demo.csv")
    parser.add_argument("--lower", type=float, default=1000)
    parser.add_argument("--upper", type=float, default=2000)
    args = parser.parse_args()
    try:
        results = analyze(args.csv_file, args.lower, args.upper)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print("Data:", args.csv_file.name, "(synthetic/manual fixture)" if args.csv_file.resolve() == ROOT / "demo.csv" else "(user-supplied CSV; provenance not verified)")
    print("Threshold amounts are illustrative, not bank controls or AUD.")
    keys = list(results[0])
    print(", ".join(keys))
    for row in results:
        print(", ".join("n/a" if row[k] is None else str(row[k]) for k in keys))

if __name__ == "__main__":
    main()

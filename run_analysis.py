"""Compare two review thresholds on a CSV or single-CSV ZIP."""
import argparse
import csv
import io
import math
import sqlite3
import sys
import tempfile
import zipfile
from contextlib import closing, contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent


@contextmanager
def open_csv(path):
    if Path(path).suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = [m for m in archive.infolist() if not m.is_dir()
                       and m.filename.lower().endswith(".csv")]
            if len(members) != 1:
                raise ValueError("ZIP must contain exactly one CSV")
            with archive.open(members[0]) as raw:
                with io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as file:
                    yield file
    else:
        with open(path, newline="", encoding="utf-8-sig") as file:
            yield file


def load(conn, path, split):
    conn.execute("CREATE TABLE transactions(amount REAL NOT NULL, is_fraud INTEGER NOT NULL, period TEXT NOT NULL)")
    with open_csv(path) as file:
        reader = csv.DictReader(file)
        required = {"amount", "isFraud"} | ({"step"} if split is not None else set())
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError("CSV missing required columns: " + ", ".join(sorted(required)))
        batch = []
        periods = set()
        for row_no, row in enumerate(reader, start=2):
            try:
                amount = float(row["amount"])
                label = int(row["isFraud"])
                if not math.isfinite(amount) or amount < 0 or label not in (0, 1):
                    raise ValueError()
                if split is None:
                    period = "all"
                else:
                    step = int(row["step"])
                    if step < 0:
                        raise ValueError()
                    period = "earlier" if step < split else "later"
            except (TypeError, ValueError):
                raise ValueError(f"Invalid amount, fraud label or step on CSV row {row_no}") from None
            batch.append((amount, label, period))
            periods.add(period)
            if len(batch) == 10000:
                conn.executemany("INSERT INTO transactions VALUES (?, ?, ?)", batch)
                batch.clear()
        conn.executemany("INSERT INTO transactions VALUES (?, ?, ?)", batch)
    if not periods:
        raise ValueError("No transactions in CSV")
    if split is not None and periods != {"earlier", "later"}:
        raise ValueError("Split must leave transactions in both periods")
    conn.commit()


def analyze(path, lower=1000, upper=2000, split=None):
    if not (math.isfinite(lower) and math.isfinite(upper) and 0 <= lower < upper):
        raise ValueError("Thresholds must be finite and increasing, with lower >= 0")
    if split is not None and (not isinstance(split, int) or split < 1):
        raise ValueError("Split step must be a positive integer")
    # On-disk SQLite and bounded input batches; source is never modified or extracted.
    with tempfile.TemporaryDirectory() as directory:
        with closing(sqlite3.connect(Path(directory) / "analysis.sqlite")) as conn:
            conn.row_factory = sqlite3.Row
            load(conn, path, split)
            return [dict(r) for r in conn.execute(
                (ROOT / "analysis.sql").read_text(), {"lower": lower, "upper": upper}
            )]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, nargs="?", default=ROOT / "demo.csv")
    parser.add_argument("--lower", type=float, default=1000)
    parser.add_argument("--upper", type=float, default=2000)
    parser.add_argument("--split-step", type=int, help="Earlier period: step < split; later period: step >= split")
    args = parser.parse_args()
    try:
        results = analyze(args.csv_file, args.lower, args.upper, args.split_step)
    except (ValueError, OSError, zipfile.BadZipFile, sqlite3.Error) as exc:
        parser.error(str(exc))
    print("Data:", args.csv_file.name, "(synthetic/manual fixture)" if args.csv_file.resolve() == ROOT / "demo.csv" else "(user-supplied data; provenance not verified)")
    print("Threshold amounts are illustrative, not bank controls or AUD.")
    if args.split_step is not None:
        print(f"Earlier: step < {args.split_step}; later: step >= {args.split_step}. No model fitting or threshold tuning performed.")
    writer = csv.DictWriter(sys.stdout, fieldnames=list(results[0]))
    writer.writeheader()
    writer.writerows({k: "n/a" if v is None else v for k, v in row.items()} for row in results)


if __name__ == "__main__":
    main()

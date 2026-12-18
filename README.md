# Payments fraud: detection control review

A small, reproducible SQL case study about an analyst's decision: does reducing alert workload justify the additional fraud missed? This is an AI-assisted learning and portfolio draft, not a production rule or a claim about a real bank.

## Executive finding

On the **20-row, manually constructed teaching fixture** in this repository, increasing the illustrative review threshold reduced alerts from 12 to 4. False alerts fell from 7 to 2, but three additional labelled fraud cases were missed. The narrower rule therefore is **not ready for adoption** solely on the basis of the reduced workload.

| Metric | Broader review (fixture) | Narrower review (fixture) |
|---|---:|---:|
| Transactions | 20 | 20 |
| Alerts | 12 | 4 |
| Fraud caught (true positives) | 5 | 2 |
| Non-fraud alerted (false positives) | 7 | 2 |
| Fraud missed (false negatives) | 1 | 4 |
| Alert rate | 60.00% | 20.00% |
| Precision (fraud among alerts) | 41.67% | 50.00% |
| Recall (fraud caught among all fraud) | 83.33% | 33.33% |

The fixture was deliberately designed to illustrate a trade-off and has a much higher fraud prevalence than typical payment systems. It does not come from PaySim and is not evidence for real detection performance. No customer-level data or proprietary bank rules are included.

## Run it

Python 3 (standard library only, SQLite included):

```sh
python run_analysis.py
python -m unittest -v
```

To run the same analysis on a PaySim CSV or its original single-CSV ZIP downloaded independently:

```sh
python run_analysis.py /path/to/PaySim.zip --lower 1000 --upper 2000 --split-step 595
```

The amounts above are arbitrary teaching settings in the dataset's units, not Australian-dollar or production thresholds. The optional split puts transactions with step < 595 in the earlier period and step >= 595 in the later period. The cutoff is an illustrative preselected example, not a validated optimal split. Choose the candidate thresholds using earlier data only, then lock them before inspecting later results. No fitting or automatic tuning is performed. A split must contain transactions in both periods. Only the relevant amount, fraud label and period are loaded into temporary on-disk SQLite, in batches of 10,000. ZIP data is streamed without extraction.

## Validation

- Seven unit tests cover exact fixture counts, no alerts, no fraud, invalid input, chronological separation, ZIP parity and invalid split input.
- Scale test: 6,362,620 **independently generated synthetic rows** (same row count as the published PaySim dataset). All transaction, alert, true positive, false positive and false negative counts for both thresholds and periods matched a separate Python implementation. One local run was about 28 seconds (including independent verification, excluding fixture creation), peak Python process RSS about 18 MiB. Timing and memory vary by machine.
- The full original PaySim CSV has **not** been downloaded or evaluated. The scale test validates software correctness and resource use, not fraud detection effectiveness.

Reproduce the optional scale test with `PAYSIM_SCALE_TEST=1 python -m unittest -v` on macOS/Linux, or set the same environment variable before running tests on Windows.

## Read the SQL in four steps

1. `rules` creates the two candidate review policies.
2. `CROSS JOIN` evaluates every transaction against both policies.
3. `CASE WHEN` counts alerts, fraud caught, non-fraud alerts and fraud missed.
4. The final SELECT calculates alert rate, precision and recall with explicit zero-denominator handling.

The fraud label is used to evaluate outcomes only, not trigger alerts. This analysis does not use any balance columns because the original dataset documentation warns that cancelled fraud transactions can distort them.

## Analyst decision

Do not change a control based on precision or alert volume alone. Compare fraud loss exposure, review capacity, missed fraud severity, customer friction, results across transaction types and performance on an unseen later period. Record the rationale, obtain control-owner approval, and plan monitoring and rollback before a controlled release. No loss prevented estimate or production impact is claimed from this fixture.

## Sources and attribution

- [PaySim dataset and data dictionary, Edgar Lopez-Rojas](https://www.kaggle.com/datasets/ealaxi/paysim1/metadata) (CC BY-SA 4.0; external dataset not redistributed here).
- E. A. Lopez-Rojas, A. Elmir, S. Axelsson (2016), [PaySim: A Financial Mobile Money Simulator for Fraud Detection](https://www.msc-les.org/proceedings/emss/2016/EMSS2016_249.pdf).
- [PaySim simulator source](https://github.com/EdgarLopezPhD/PaySim).

`demo.csv` is an original illustrative fixture, not a sample extracted from the cited dataset.

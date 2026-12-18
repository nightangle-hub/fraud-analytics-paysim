-- Two illustrative amount-only review rules. Neither is a production control.
-- Labels are used solely to measure outcomes, never to decide whether to alert.
WITH rules AS (
    SELECT 'broader_review' AS rule, :lower AS threshold
    UNION ALL
    SELECT 'narrower_review', :upper
),
results AS (
    SELECT t.period, r.rule, r.threshold,
           COUNT(*) AS transactions,
           SUM(CASE WHEN t.amount >= r.threshold THEN 1 ELSE 0 END) AS alerts,
           SUM(CASE WHEN t.amount >= r.threshold AND t.is_fraud = 1 THEN 1 ELSE 0 END) AS tp,
           SUM(CASE WHEN t.amount >= r.threshold AND t.is_fraud = 0 THEN 1 ELSE 0 END) AS fp,
           SUM(CASE WHEN t.amount < r.threshold AND t.is_fraud = 1 THEN 1 ELSE 0 END) AS fn
    FROM transactions t CROSS JOIN rules r
    GROUP BY t.period, r.rule, r.threshold
)
SELECT period, rule, threshold, transactions, alerts, tp, fp, fn,
       ROUND(100.0 * alerts / transactions, 2) AS alert_rate_pct,
       ROUND(100.0 * tp / NULLIF(alerts, 0), 2) AS precision_pct,
       ROUND(100.0 * tp / NULLIF(tp + fn, 0), 2) AS recall_pct
FROM results
ORDER BY period, threshold;

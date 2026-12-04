-- Run against database/semiconductor_intelligence.db
-- Latest five Lam observations
SELECT Ticker, Quarter_End, YoY_Growth_Pct, ROE_Pct, Standard_Z_Score, Alert_Severity
FROM executive_intelligence WHERE Ticker = 'LRCX'
ORDER BY Quarter_End DESC LIMIT 5;

-- Compare the latest common calendar quarter
SELECT Ticker, Quarter_End, TTM_Revenue_Billions, FCF_Margin_Pct, ROA_Pct
FROM executive_intelligence WHERE Calendar_Quarter = '2026Q3'
ORDER BY TTM_Revenue_Billions DESC;

-- Alert counts, with non-evaluable observations excluded from denominator
SELECT Ticker, COUNT(*) AS evaluable,
       SUM(CASE WHEN Alert_Severity IN ('WATCH','ELEVATED','HIGH_PRIORITY') THEN 1 ELSE 0 END) AS alerts
FROM anomaly_evaluations WHERE Methods_Available = 3 GROUP BY Ticker;

-- Candidate leading economic relationship (not predictive validation)
SELECT Ticker, Target, Economic_Indicator, Lag_Quarters, Common_Observations,
       Pearson_R, Spearman_R, Pearson_All_Available
FROM economic_lag_correlations
WHERE Target = 'YoY_Growth_Pct' AND Economic_Indicator = 'Capacity_Utilization_YoY_Change_Pp'
  AND Lag_Quarters = 1 ORDER BY Pearson_R DESC;

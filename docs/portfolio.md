# Machina · portfolio draft
Built a React and Flask application for simulated aircraft engine monitoring with machine learning and maintenance workflows.

- Compared 11 classical estimators and a PyTorch GRU on NASA FD001 using engine-level splits.
- Achieved 23.70 cycles RMSE with gradient boosting across 100 test engines.
- Implemented cycle histories, failure alerts and work orders with SQLAlchemy, JWT cookies and role checks.
- Explained individual risk estimates by measuring sensitivity to sensor feature replacement.

GitHub topics — predictive-maintenance, flask, react, pytorch, xgboost, cmapss.

## Four-minute walkthrough
1. Explain the cost of unexpected downtime and identify NASA simulation as the data source. Open the fleet and compare risk with remaining cycles.
2. Replay an engine. Select a sensor and inspect its trend. Discuss how anomalous readings can occur without imminent failure.
3. Use a separate registered account to add an engine. Enter the first CSV row manually and upload the remaining rows. Review the model disagreement, inspect sensor sensitivity and acknowledge an alert.
4. Create an inspection work order and advance its state. Finish with the model comparison and explain the validation versus test reversal and Flask's startup artifact verification.

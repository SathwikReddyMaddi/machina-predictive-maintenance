# Predictive Maintenance Using ML Models → Machina
Pages 1–3 motivate combined, interpretable monitoring under noise, label scarcity and variable conditions. FD001 is our single-regime simulation choice. No numerical result here comes from the paper.

| Paper | Implementation |
| --- | --- |
| Page 4, algorithm 1 | prepare.py checks archive, shape, engine and cycle order. engine.py uses training medians, standardization, variance filtering and six-sigma clipping. HTTP inputs must be complete and finite. |
| Pages 4 and 6, algorithm 2 | Left-pad each engine with its first reading. The 20-cycle trailing window gives moments, extrema, lag, change, slope, exponential weighting and a pair correlation. No vibration waveform or sampling rate is available for physical FFT interpretation. |
| Pages 4–5, algorithm 3 and equation 5 | Failure means true life ≤30 cycles. Use probability ≥ threshold, resolving the strict comparison in the prose. Select by validation F2 to favor recall. |
| Page 5, algorithm 4 | Train on final cycle minus current cycle. Score test endpoints with supplied RUL. Clip predictions at zero. Critical through 15, Warning through 30, Healthy above. |
| Pages 6–7, diagrams | User → Asset → Reading → engine preprocessing and inference → stored result → dashboard and Event. In-app alerts replace external delivery for now. |
| Pages 7–8 | metrics.json includes confusion matrices, per-class metrics, AUC, average precision, summed probability squared error and regression error. No field trial or physical failure claim. |

Enhancements include independent three-class probabilities, Isolation Forest (positive score denotes outlier), GRU and a median-replacement sensitivity analysis. For the last row of each submitted batch, replace each sensor’s ten feature entries with training medians, holding correlation fixed. Display the five largest signed probability differences in percentage points. Interactions mean contributions need not sum to total risk.

Fit preprocessing only on engines 1–80. Classical estimators use every third training row for compute cost. GRU uses all windows, AdamW, 15% dropout, validation scheduling and checkpointing. Engine IDs 81–100 supply validation. Official test IDs belong to a separate population. Validation weights long trajectories more heavily than endpoint evaluation.

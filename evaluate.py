import json
from pathlib import Path
from time import perf_counter

import joblib
import matplotlib.pyplot as plt
import numpy as np

from engine import predict

b = joblib.load("artifacts/v1/bundle")
m = json.loads(Path("metrics.json").read_text())
x = np.load("data/test.npy")
times = []
for i in range(1, 101):
    rows = x[x[:, 0] == i][-20:]
    start = perf_counter()
    predict(rows, b)
    times.append((perf_counter() - start) * 1000)
print("ms", np.mean(times), np.percentile(times, [50, 95]))
fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
axes[0].plot(m["GRU"]["loss"])
axes[0].legend(["Training", "Validation"])
axes[0].set_title("GRU scaled MSE by epoch")
y, p = np.array(m["life GradientBoostingRegressor"]["pairs"]).T
axes[1].scatter(y, p, color="#287f79")
axes[1].plot([0, 150], [0, 150], color="gray")
axes[1].set(xlabel="True cycles", ylabel="Predicted cycles")
axes[2].hist(y - p, color="#287f79")
axes[2].set_title("Residuals in cycles")
fig.savefig("docs/evaluation.png")

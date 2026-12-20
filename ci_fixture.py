"""Generate synthetic test-only fixtures in a disposable CI checkout."""

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression, LogisticRegression

from engine import features


def main():
    target = Path("artifacts/v1/bundle")
    if target.exists() or Path("data/train.npy").exists():
        raise FileExistsError("Refusing to overwrite local artifacts or data")
    rng = np.random.default_rng(42)
    cycle = np.arange(1, 101)
    sensors = cycle[:, None] + rng.normal(size=(100, 21))
    rows = np.column_stack((np.ones(100), cycle, np.zeros((100, 3)), sensors))
    bundle = {
        "version": "synthetic-test-only",
        "window": 20,
        "mean": sensors.mean(0),
        "median": np.median(sensors, 0),
        "std": sensors.std(0),
        "keep": np.arange(21),
        "threshold": 0.5,
    }
    x = features(rows, bundle)
    y = 100 - cycle
    bundle.update(
        risk=LogisticRegression(max_iter=1000).fit(x, y <= 30),
        state=LogisticRegression(max_iter=1000).fit(
            x, (y <= 30).astype(int) + (y <= 15)
        ),
        life=LinearRegression().fit(x, y),
        iso=IsolationForest(random_state=42).fit(x),
        baseline=np.median(x, axis=0),
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    Path("data").mkdir(exist_ok=True)
    groups = []
    for unit in [1, *range(81, 87)]:
        copy = rows.copy()
        if unit != 1:
            copy = np.vstack([copy, copy])
            copy[:, 1] = np.arange(1, len(copy) + 1)
        copy[:, 0] = unit
        groups.append(copy)
    np.save("data/train.npy", np.vstack(groups))
    joblib.dump(bundle, target)
    Path("metrics.json").write_text(
        json.dumps({"sha256": hashlib.sha256(target.read_bytes()).hexdigest()})
    )


if __name__ == "__main__":
    main()

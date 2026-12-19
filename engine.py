import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

labels = ["Healthy", "Warning", "Critical"]


def health(r):
    return labels[int(r <= 30) + int(r <= 15)]


def failure(p, t):
    return bool(p >= t)


def windows(a, b):
    x = a[:, 5:]
    z = ((np.where(np.isnan(x), b["median"], x) - b["mean"]) / b["std"])[
        :, b["keep"]
    ].clip(-6, 6)
    w = b["window"]
    return (
        sliding_window_view(np.pad(z, ((w - 1, 0), (0, 0)), mode="edge"), w, axis=0)
        .transpose(0, 2, 1)
        .copy()
    )


def features(a, b):
    x = windows(a, b)
    m = x.mean(1)
    s = x.std(1)
    corr = ((x[:, :, 0] - m[:, 0, None]) * (x[:, :, 1] - m[:, 1, None])).mean(1) / (
        s[:, 0] * s[:, 1] + 1e-8
    )
    return np.column_stack(
        [
            x[:, -1],
            m,
            s,
            s * s,
            x.min(1),
            x.max(1),
            x[:, -2],
            np.diff(x[:, -2:], axis=1)[:, 0],
            (x[:, -1] - x[:, 0]) / (x.shape[1] - 1),
            np.average(x, axis=1, weights=0.8 ** np.arange(x.shape[1])[::-1]),
            corr,
            a[:, 1],
        ]
    )


def predict(a, b):
    f = features(a, b)
    risk = b["risk"]
    k = len(b["keep"])
    probes = np.repeat(f[-1:], k + 1, axis=0)
    for i in range(k):
        probes[i + 1, i : 10 * k : k] = b["baseline"][i : 10 * k : k]
    ps = risk.predict_proba(np.vstack([f, probes[1:]]))[:, 1]
    effects = ps[len(f) - 1] - ps[len(f) :]
    r = b["life"].predict(f).clip(0)
    h = b["state"].predict_proba(f)
    anomaly = -b["iso"].decision_function(f)
    return [
        {
            "cycle": int(row[1]),
            "risk": float(p),
            "failure": failure(p, b["threshold"]),
            "rul": float(y),
            "status": health(y),
            "state": labels[q.argmax()],
            "probabilities": q.tolist(),
            "anomaly": float(d),
            "effects": {
                str(b["keep"][i] + 1): float(effects[i])
                for i in np.argsort(-abs(effects))[:5]
            }
            if j == len(a) - 1
            else {},
            "version": b["version"],
        }
        for j, (row, p, y, q, d) in enumerate(zip(a, ps, r, h, anomaly))
    ]

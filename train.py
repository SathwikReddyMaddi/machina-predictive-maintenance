import hashlib
import json
import os
import time
from pathlib import Path

import joblib
import numpy as np
import torch
from sklearn import ensemble as E
from sklearn import linear_model as L
from sklearn import metrics as M
from torch import nn
from xgboost import XGBClassifier, XGBRegressor

from engine import features, windows

torch.manual_seed(42)
torch.set_num_threads(3)
out = Path("artifacts/v1")
out.mkdir(exist_ok=True, parents=True)
a, t, ytest = [np.load("data/" + i + ".npy") for i in ("train", "test", "RUL")]
z = a[a[:, 0] <= 80, 5:]
s = z.std(0)
b = {
    "mean": z.mean(0),
    "median": np.median(z, 0),
    "keep": np.flatnonzero(s > 0.001),
    "std": np.where(s > 0.001, s, 1),
    "window": int(os.getenv("WINDOW", "20")),
    "version": "FD001-v1",
}


def split(data, ids, last=False):
    groups = [data[data[:, 0] == i] for i in ids]
    f = np.vstack([features(g, b) for g in groups])
    w = np.vstack([windows(g, b) for g in groups])
    y = np.concatenate([g[-1, 1] - g[:, 1] for g in groups])
    idx = np.cumsum(list(map(len, groups))) - 1 if last else slice(None)
    return f[idx], torch.tensor(w[idx], dtype=torch.float32), ytest if last else y


x, w, y = split(a, range(1, 81))
v, u, h = split(a, range(81, 101))
q, j, g = split(t, range(1, 101), True)
b["baseline"] = np.median(x, 0)
report = {}


def regression(actual, p):
    return {
        "mae": M.mean_absolute_error(actual, p),
        "mse": M.mean_squared_error(actual, p),
        "rmse": M.mean_squared_error(actual, p) ** 0.5,
        "r2": M.r2_score(actual, p),
    }


net = nn.ModuleList(
    [
        nn.GRU(w.size(2), 32, batch_first=True),
        nn.Sequential(nn.Dropout(0.15), nn.Linear(32, 1)),
    ]
)


def run(data):
    return net[1](net[0](data)[1][-1]).flatten()


opt = torch.optim.AdamW(net.parameters(), lr=0.006)
sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, patience=1)
losses = []
best = float("inf")
start = time.time()
target = torch.Tensor(y / 100)
for epoch in range(24):
    net.train()
    total = 0
    for i in torch.randperm(len(w)).split(256):
        opt.zero_grad()
        loss = (run(w[i]) - target[i]).square().mean()
        loss.backward()
        opt.step()
        total += loss.item() * len(i)
    net.eval()
    with torch.no_grad():
        val = (run(u) - torch.Tensor(h / 100)).square().mean().item()
    losses.append([total / len(w), val])
    sched.step(val)
    if val < best:
        best = val
        saved = epoch
        torch.save(net.state_dict(), out / "gru.pt")
    elif epoch - saved >= 4:
        break
net.load_state_dict(torch.load(out / "gru.pt", weights_only=True))
report["GRU"] = dict(
    seconds=time.time() - start,
    loss=losses,
    validationRMSE=best**0.5 * 100,
    **regression(g, (run(j).detach().numpy() * 100).clip(0)),
)
print(report["GRU"], flush=True)


def classes(y):
    return (y <= 30).astype(int) + (y <= 15).astype(int)


for task, models, fn in [
    (
        "risk",
        [
            L.LogisticRegression(max_iter=2000),
            E.RandomForestClassifier,
            E.GradientBoostingClassifier,
            XGBClassifier,
        ],
        lambda y: (y <= 30).astype(int),
    ),
    (
        "state",
        [E.RandomForestClassifier, E.GradientBoostingClassifier, XGBClassifier],
        classes,
    ),
    (
        "life",
        [
            L.LinearRegression(),
            E.RandomForestRegressor,
            E.GradientBoostingRegressor,
            XGBRegressor,
        ],
        lambda y: y,
    ),
]:
    best = -np.inf
    for model in models:
        if isinstance(model, type):
            model = model(n_estimators=35, max_depth=4, random_state=42)
        name = task + " " + type(model).__name__
        start = time.time()
        model.fit(x[::3], fn(y)[::3])
        truth = fn(g)
        if task == "life":
            score = -(M.mean_squared_error(h, model.predict(v).clip(0)) ** 0.5)
            p = model.predict(q).clip(0)
            stats = regression(g, p)
            stats["pairs"] = np.c_[g, p].tolist()
        else:
            prob = model.predict_proba(q)
            threshold = 0.5
            if task == "risk":
                pv = model.predict_proba(v)[:, 1]
                score, threshold = max(
                    (M.fbeta_score(fn(h), pv >= r, beta=2), float(r))
                    for r in np.arange(0.05, 0.96, 0.025)
                )
                p = prob[:, 1] >= threshold
            else:
                score = M.f1_score(fn(h), model.predict(v), average="macro")
                p = prob.argmax(1)
            stats = {
                "accuracy": M.accuracy_score(truth, p),
                "matrix": M.confusion_matrix(truth, p).tolist(),
                "classes": M.classification_report(
                    truth, p, output_dict=True, zero_division=0
                ),
                "auc": M.roc_auc_score(
                    truth, prob[:, 1] if task == "risk" else prob, multi_class="ovr"
                ),
                "ap": M.average_precision_score(np.eye(prob.shape[1])[truth], prob),
                "brier": float(
                    ((np.eye(prob.shape[1])[truth] - prob) ** 2).sum(1).mean()
                ),
            }
        report[name] = dict(
            validation=float(score), seconds=time.time() - start, **stats
        )
        print(name, score, flush=True)
        if score > best:
            best = score
            b[task] = model
            if task == "risk":
                b["threshold"] = threshold
b["iso"] = E.IsolationForest(random_state=42, n_estimators=60).fit(x)
joblib.dump(b, out / "bundle", compress=3)
report["selected"] = {k: type(b[k]).__name__ for k in ("risk", "life", "state")}
report["threshold"] = b["threshold"]
report["sha256"] = hashlib.sha256((out / "bundle").read_bytes()).hexdigest()
Path("metrics.json").write_text(json.dumps(report, indent=2))

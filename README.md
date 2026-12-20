# Machina
**Predict failures. Prevent downtime.**

Machina tracks simulated turbofan engines from an uploaded operating history through risk scoring, remaining useful life (RUL), alerts and work orders. This is a local portfolio implementation under development. Public hosting hasn't been verified.

![Fleet](screenshots/fleet.png)

## Try it
Use Python 3.11 and Node 24 from the repository root. On Linux or macOS replace the activation line with `source .venv/bin/activate`. Use a fresh environment. Training regenerates the local v1 bundle and metrics.json. Keep a backup before retraining.

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -r requirements.txt
python prepare.py
python train.py
python evaluate.py
python -m flask db upgrade
python -m flask seed
cd frontend
npm ci
npx vite build
cd ..
python -m pytest -q test_app.py
python -m flask run --port 5050
```

Open http://127.0.0.1:5050 and select **Explore demo**. The six simulated engines come from validation histories. Select one to replay readings, compare predictions and download the cycle report. Sign out and register to write to your own fleet.

Generate an example locally with `python -c "import numpy as n; x=n.load('data/train.npy'); n.savetxt('data/example.csv',x[x[:,0]==1],delimiter=',')"`. Register a new engine and upload that CSV. This example uses training data for workflow demonstration only. Each headerless row needs the same unit, consecutive cycle from 1, three settings and S1–S21. Upload at most 500 rows per request. Only use FD001-compatible data.

## Results
On 100 test endpoints, logistic regression at the validation F2 threshold of about 0.125 reached 95% accuracy with 25 true positives, five false positives and zero false negatives. XGBoost health classification reached 90% accuracy. Gradient boosting reached 23.70 cycles RMSE versus 33.52 for the GRU. The GRU had lower validation RMSE across full trajectories (44.69 versus 48.18). The web bundle selects among classical models to keep PyTorch out of the serving process. Treat endpoint results as one benchmark, with no evidence of transfer to physical machines.

![Evaluation](docs/evaluation.png)

A local run of evaluate.py over 100 final 20-cycle windows took 20.95 ms mean, 13.98 ms median and 51.48 ms p95 per predict call, excluding HTTP and database time. [Full metrics](metrics.json) · [Research mapping](docs/research-mapping.md) · [Status and gaps](docs/implementation-progress.md) · [Mobile replay](screenshots/mobile.png)

## Architecture
React and TanStack Query poll Flask every 15 seconds. The application factory loads a checksum-verified Joblib bundle. Only use trusted local artifacts. SQLAlchemy stores owner-scoped assets, unique asset-cycle readings with JSON predictions, and events for alerts and work orders. Transactions cover each batch. A revision column guards concurrent uploads. Alembic manages schema changes.

Argon2id protects passwords. Access JWTs use HttpOnly cookies and CSRF checks on authenticated writes. Engineer logout increments a session epoch. Demo access is shared and read-only. Development uses a random secret per process and local rate limits. The production branch requires MACHINA_ENV=production, DATABASE_URL, JWT_SECRET_KEY and REDIS_URL. Prefer same-origin API proxying for cookie authentication. Do not expose the development server publicly.

## Data and rights
[NASA C-MAPSS](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data), Saxena, Goebel, Simon and Eklund, “Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation,” PHM 2008. Downloaded through the [Kaggle mirror](https://www.kaggle.com/datasets/behrad3d/nasa-cmaps). If download fails, save the original mirror archive as nasa.zip and rerun prepare.py. A changed digest requires provenance review. NASA's catalog specifies no license. Raw data, trained artifacts and the supplied paper are excluded. No software license has been granted yet.

# Implementation progress
## Verified locally
- Read paper and reviewed diagrams, validated NASA mirror, trained and compared models. See research-mapping.md.
- Migrated SQLite, seeded simulation, tested cookie auth and asset ownership, CSV predictions, alerts, maintenance and logout. Seven Python tests passed.
- Vite production build and npm audit passed after dependency upgrades. Playwright demo passed through Flask test client via bridge.py. Direct localhost requests timed out despite a listening process.
## Pending
- Public deployment, managed databases, GitHub CI results and HTTP verification. Vercel and Render chosen. No paid services authorized. Docker unavailable locally.
- Production auth lifecycle including reset, refresh, profile and admin controls. Equipment deletion, complete validation schemas, OpenAPI, model lifecycle controls, worker queue, caching, expanded reporting and alert delivery remain open.
- Replay uses existing histories. Batch processing is synchronous. Explanations are stored for batch endpoints. Additional robustness, calibration, load, accessibility, frontend unit and security testing needed. Additional documentation and license pending.
- Docker Compose is unverified. After training, set URL-safe DB_PASSWORD and JWT_SECRET_KEY locally and run docker compose up --build. Production requires HTTPS. Do not deploy without separately staging trusted artifacts and authorized seed data. Configure a same-origin /api proxy before the Vercel fallback rewrite.

## December 20
- Published main at https://github.com/SathwikReddyMaddi/machina-predictive-maintenance and verified b6ad452. CI lookup timed out.
- Added refresh-cookie rotation and CSRF/replay tests. Rotation and logout revoke older engineer sessions account-wide through an atomic epoch increment. Demo access remains short-lived. Run python -m pytest -q test_app.py.
- Added verify_postgres.py for a disposable local cluster and ci_fixture.py for isolated CI checkouts only. The latter writes synthetic test data and replaces metrics.json inside the disposable checkout.
- Ruff passed. PostgreSQL restart and new auth/browser verification pending.

## Verification update
- 8 Python tests, frontend build, Ruff and Chrome demo via Flask test bridge passed. Session refresh supersedes the earlier pending item.
- Windows PostgreSQL 18 passed migrations, seeding and restart comparison on the host. The runner now explicitly uses psycopg2. Linux CI uses TCP only to avoid long Unix socket paths.
- No public deployment yet. Hosting account authentication, artifact staging and managed services remain outstanding.

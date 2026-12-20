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

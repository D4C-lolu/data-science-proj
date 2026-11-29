# CBN Composite Indices

A Flask application for computing and exploring the Central Bank of Nigeria's composite indices: BCI, CCI, HFCI, IPI, and LMCI.

## Features

- Upload a CSV/Excel dataset for any index through a protected web UI.
- Each run is dispatched to a Celery worker and processed asynchronously; the runs dashboard refreshes automatically while work is in progress.
- Index and variable definitions live in PostgreSQL (`index_definitions` and `index_variables`) and are read at runtime by `app/indices/registry.py`. `app/indices/configs.py` is now only the seed/fallback snapshot used by migrations and tests.
- The five indices share one methodology implemented in `app/indices/calculators.py`: polarity alignment, z-scoring, winsorisation, correlation diagnostics (KMO / Bartlett / MSA / eigenvalues), and several weighting methods (equal single and two level, PCA-only, factor-analysis-only, hybrid PCA-FA, and optional reference-based).
- Results lead with **one** index: the method recommended by that run's decision summary (normally hybrid PCA-FA), shown as a headline value plus its own trend chart. Every index has a trend, including HFCI's national series by survey round.
- The top metadata cards stay visible. Detailed diagnostics (weights, z-scores, eigenvalues, MSA, correlations, method comparison, decision summary) are hidden behind a "Show detailed results" button. All methods remain in CSV/Excel/JSON exports.
- Export any completed run as CSV, Excel (one sheet per section), or JSON.
- Email/username/password signup and login with password hashing, uniqueness validation, CSRF protection, and local-only post-login redirects.
- Excel-based exports use `openpyxl`; results and uploads persist on shared Docker volumes.

Index definitions (indicator labels, pillars, polarity, order and source) are database rows, not a bundled file. There is no UI editor yet: edit them with SQL or a small migration, and changes are picked up on the next request or Celery task. Audit/QA harnesses read the same registry through `app/indices/registry.py`.

> **Project status:** Feature-complete and validated. Automated QA (`qa_verify.py`,
> `smoke_all_indices.py`, and `pytest`) and the manual checklist in
> [`MANUAL_QA_CHECKLIST.md`](MANUAL_QA_CHECKLIST.md) all pass. See [`_PLAN.md`](_PLAN.md)
> for the full plan and status table.

## Structure

```
app/
  __init__.py          Flask app factory
  config.py            Configuration from environment variables
  extensions.py        SQLAlchemy, Flask-Login, CSRF, and the Celery instance
  models.py            User and IndexRun models
  auth.py              Signup / login / logout blueprint
  tasks.py             Celery compute_indices task
  indices/
    configs.py         Reference indicator snapshot (seed/fallback only)
    registry.py        Database-backed index and variable definitions
    calculators.py     Weighting and aggregation methodology
    presentation.py    Results-page view model (headline + hidden detail)
    exports.py         CSV / Excel / JSON serialisation
migrations/            Handwritten Alembic migrations (schema source of truth):
                       0001 users/runs, 0002 index variable registry
```

## Results page

A completed run shows a compact dashboard:

1. **Top panel** — observations, indicators, KMO, Bartlett p-value, factor counts, variance explained and missing values, plus Cronbach's alpha chips.
2. **Headline** — the single index chosen by the run's decision summary, with its latest value, change from the previous period/round and a dedicated trend chart. The recommended method is normally hybrid PCA-FA; weak KMO, a non-significant Bartlett test, or near-identical methods trigger an equal-weight guard rail.
3. **Detailed results** — collapsed by default. Click **Show detailed results** to reveal the diagnostics and comparison tables and, for HFCI, the stress-share chart.

The full multi-method series and every table remain available through the download buttons. Older saved results without a stored headline still render: the headline is inferred from the decision-summary table.

## Run locally with Docker

1. Copy `.env.example` to `.env` and set `SECRET_KEY` and `POSTGRES_PASSWORD` to local values.
2. Start the services:

   ```sh
   docker compose up --build
   ```

3. Open <http://localhost:8000> and create an account, then upload a dataset. The health endpoint is at <http://localhost:8000/health>.
4. Stop the services with `docker compose down`. Persistent database, Redis, upload, and result volumes are retained. To remove all persisted data as well, run `docker compose down --volumes`.

Docker Compose starts the `migrate` one-shot job, `web`, `worker`, `db` (PostgreSQL), and `redis`. The migration job must complete successfully before the web and worker containers start. The web and worker containers share the `uploads` and `results` volumes. Set `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` in `.env` to configure the application connections; by default, both use the Compose Redis service (`redis`) on databases 0 and 1 respectively. Flask passes these environment settings into Celery in `app/config.py`, and `celery_app.py` configures the Celery instance from that Flask configuration. For a Redis instance outside Compose, set those URLs to its reachable hostname and credentials, and adjust/remove the `redis` service dependency as appropriate.

The Redis server itself is configured in `redis/redis.conf`, is reachable only on the private Compose network, and persists queue/backend data with AOF and periodic snapshots on the `redis_data` named volume. Redis does not publish a host port.

## Run the Flask app without Docker

Python 3.12 or newer is recommended. PostgreSQL and Redis must be available, and the environment variables in `.env.example` should be configured for those services.

```sh
python -m venv .venv
# Activate the virtual environment, then:
pip install -r requirements.txt
flask --app run.py run --debug
```

In separate terminals, start the worker with:

```sh
celery -A celery_app.celery worker --loglevel=info
```

## Database schema migrations

Alembic applies the handwritten migrations in `migrations/versions/`; those scripts are the schema source of truth. Current head is `0002_variable_registry`, which creates and seeds the index/variable tables. SQLAlchemy models map to the database but do not generate, apply, or alter schema. There is no `create_all()` usage and Flask-Migrate is not installed. Compose runs `alembic upgrade head` in a dedicated one-shot `migrate` service before starting the web app and worker.

## Tests

Tests use an isolated in-memory SQLite database and can be run with `python -m pytest` after installing `requirements.txt`, or inside the web container:

```sh
docker compose exec web python -m pytest
```

To apply migrations manually outside Compose, set `DATABASE_URL` and run:

```sh
alembic upgrade head
```

Create new revisions with `alembic revision -m "describe schema change"`, then write and review the `upgrade()` and `downgrade()` operations in the generated file. **Do not use `--autogenerate`**: Alembic autogeneration is deliberately disabled in `migrations/env.py`. Check the current database revision with `alembic current`; inspect pending SQL with `alembic upgrade head --sql` where supported.

## Deployment

This host is currently deployed for IP/port access at `http://<server-ip>:8010`, with the app bound to `127.0.0.1:8000` behind Nginx and managed by the `cbn-composite-indices.service` systemd unit. See [`DEPLOYMENT.md`](DEPLOYMENT.md) for the full plan, current state, verification commands, and the DNS/TLS TODO.

To deploy or redeploy from the source checkout:

```sh
sudo ./deploy.sh
```

The script syncs the project into `/var/www/cbn-composite-indices`, creates a production `.env` if needed, builds and starts the Compose stack via systemd, and installs an Nginx reverse proxy on port 8010. It does not touch the existing Nginx sites. After deployment, run the checks in [`MANUAL_QA_CHECKLIST.md`](MANUAL_QA_CHECKLIST.md) to verify the UI, auth, all five indices, exports, and Celery processing.

## Input data formats

- **Quarterly indices (BCI, CCI, IPI, LMCI)**: a CSV/Excel file with a period column (for example `Quarter`) followed by the index's indicator columns (for example `B1`–`B18` for BCI). An optional reference column (`REF`) enables reference-based weights. Missing values in a series are linearly interpolated for gaps of up to two periods, then rows with any remaining gaps are dropped.
- **HFCI (household microdata)**: one row per household with the indicator columns (`H1`–`H18`), a `round` column, and a survey design weight column `w`.

On the upload page, use the **Need a starting file?** links to download a header-only CSV or Excel template for any index. Templates are generated from the database registry, so adding, reordering or deactivating a variable changes the template and the computation without a code change. Quarterly templates contain the period column, the indicator columns, and an optional `REF` column for reference-based weights. The HFCI template contains `hh_id`, `H1`–`H18`, `round`, and `w`.

The sample datasets and the reference methodology scripts are retained at the project root as reference material.

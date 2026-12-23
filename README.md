# TestForge

[Explore the dashboard](https://anhads3ngh.github.io/TestForge/) · [Quality gate](https://github.com/anhads3ngh/TestForge/actions)

What happens when a bank transfer succeeds in the browser but one cent disappears from the ledger? TestForge runs the same 22 checks against four versions of a small transfer service. Each version starts with synthetic accounts. The baseline must pass every check, and each deliberate regression must fail exactly the expected cases.

**Try it** — choose **Lost cent**, filter by **Failed**, then open a test to see its source. Change the defect status to track review in this browser. Export CSV includes only the visible cases.

| Scenario | Defect | Expected failures |
| --- | --- | ---: |
| Baseline | No fault injected | 0 |
| Balance limit | Reject a transfer equal to the available balance | 1 API |
| Retry conflict | Reject an identical retry instead of replaying its receipt | 1 API |
| Lost cent | Credit one cent too little on fractional amounts | 3 database, 1 browser |

## Architecture

```mermaid
flowchart TD
  A[pytest] --> B[Playwright and Chromium]
  A --> C[HTTPX]
  B --> D[FastAPI transfer service]
  C --> D
  D --> E[(PostgreSQL)]
  A -->|SQL assertions| E
  A --> F[JUnit XML]
  F --> G[report.py checks failure sets]
  G --> H[React dashboard on Pages]
```

The 14 API cases cover validation, retry semantics and concurrent withdrawals. Five SQL cases verify balances, ledger entries and transaction rollback. Three browser cases verify a successful transfer, an overdraft and a small payment. Each test creates a unique PostgreSQL schema and drops it during teardown. The simulator uses integer cents, row locks and a unique transfer reference.

## Reproduce locally

Use Python 3.12, Node 22, Docker Compose and an available port 5432. Run from the repository root in a POSIX shell. The database is a disposable local fixture. Never point these tests at production.

```sh
docker compose up -d
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
export DATABASE_URL=postgresql://postgres:fixture@localhost:5432/postgres
python -m pytest -q
python report.py
npm ci
npm run build
python smoke.py
python -m http.server 8080 --bind 127.0.0.1 --directory docs
```

Open http://127.0.0.1:8080 and use Ctrl+C to stop serving. Run `docker compose down` to stop the fixture. On Linux, install Playwright system dependencies if needed. Set `CHROMIUM` to use an existing compatible executable.

To view the included report without a database, run just `npm ci`, `npm run build` and the static server command.

## Continuous integration

GitHub Actions runs all four suites and archives their JUnit XML. Red assertions in the three fault runs are intentional. An unexpected failure, missed fault, skipped test or setup error blocks the build. A Playwright smoke test checks the production dashboard, filtering, local triage persistence, CSV download and layout widths before deployment from main.

Pages serves the recorded report produced by the build. Visitors cannot run Python or access a database through the site. The dashboard compares separate scenarios, not historical production incidents. Defect statuses are local to each browser. No real accounts, payment networks or financial data are involved.

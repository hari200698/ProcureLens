# ProcureLens | Purchase order reconciliation

Which purchases balance today but had an invoice or clearance timing issue earlier? ProcureLens reconstructs purchase order history from XES events with **dbt Core and DuckDB**. The publish command requires a successful dbt build.

## End-to-end verification

The [full Airflow run](docs/airflow-bpi.json) processed 1,595,923 real events in 101.36 seconds in a local Docker DAG test. All six tasks completed, seven models built and 34 dbt tests passed. The published dashboard data matched the native dbt output. This timing includes ingestion and publication but excludes downloading the source and building the container. It is a single local measurement.

[Reproduce the run](docs/airflow.md) or download ProcureLens-Review.html and open it locally. The run used an isolated snapshot. The delayed-event replay below was tested separately.

## Real archive results

[Interactive review](ProcureLens-Review.html) | [Source profile](docs/bpi-profile.json) | [34 passed tests](docs/bpi-results.json) | [Incremental comparison](docs/bpi-parity.json)

The native dbt build processed 1,595,923 events for 251,734 items across 76,349 documents and 1,975 vendor IDs. Of 176,170 items with matching balances, 152 also triggered a timing check. These are review candidates, not confirmed violations. The dashboard prioritizes these cases. Changes, debit memos, currency changes, subsequent invoices and unknown activity labels route to review rather than an inferred revised commitment.

After building the BPI warehouse, run python evidence.py and python verify_bpi.py from the repository root. The latter withheld 50,110 second events, then inserted them as a later batch in a disposable database. Two-way EXCEPT ALL comparisons showed zero row differences after incremental processing and again after replay for all three marts. Only the arrival batch identifier was excluded. The delayed arrivals were simulated using real events.

### Why a timing flag needs context

One item showed goods worth 59 units against 118 invoiced at two clearings. A later cancellation brought both sides back to 59. [Walk through the actual events](docs/findings.md) and [reproduce the analysis](docs/review.sql). The example uses anonymized amounts.

## Orchestration

The Airflow 3 DAG validates a staged snapshot before replacing the published report. The incremental replay test is a separate exercise. A failed reconciliation leaves the prior HTML untouched.

~~~mermaid
flowchart TD
  A[Ingest XES] --> B[Validate source]
  B --> C[Build seven dbt models]
  C --> D[Run 34 dbt tests]
  D --> E[Render report]
  E --> F[Verify and publish]
~~~

## Small example

See [Airflow orchestration](docs/airflow.md) for isolated candidate builds, retries, publication safeguards and recovery tests.

Open [Demo.html](Demo.html) locally. Select unsupported clearance / L002. An invoice clears on February 3 and goods arrive on February 4. The balance is now matched, but the historical finding remains. This small example uses synthetic data processed through dbt.

## Windows quick start

From this folder, using Python 3.12 and PowerShell:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:Path = "$PWD\.venv\Scripts;$env:Path"
python check.py
python integration.py
python run.py demo --docs
Start-Process .\state\demo\review.html
~~~

On Linux or macOS create a Python 3.12 venv, run `source .venv/bin/activate`, then `python -m pip install -r requirements.txt` and the three Python commands above. Use `dbt docs serve --profiles-dir .` after generating docs. The runner selects a database per mode using PROCURE_DB.

## Original archive

B.F. van Dongen (2019), [BPI Challenge 2019](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1), 4TU.ResearchData. [Source definitions](https://research.tue.nl/p/en/datasets/bpi-challenge-2019). The original archive is excluded. The review dashboard includes selected anonymized event histories.

Run `python run.py bpi --docs` with several GB free. The first run downloads the archive. Alternatively place the original ZIP, gzip or XES at state/bpi/BPI2019.xes. The runner checks the published counts of 1,595,923 events, 251,734 items and 76,349 documents. Use `python run.py local --file path/to/file.xes` for a separate custom input. Inspect the compiled analyses/source_profile.sql results before interpreting outcomes. Verify labels, missing values, currencies, reversal signs and category coverage.

## Warehouse

| Relation | Grain and purpose |
|---|---|
| raw_events | Case and source ordinal, preserving repeated timestamps |
| stg_events | Normalized event and policy |
| int_postings | Signed movements, avoiding receipt-to-invoice fanout |
| int_event_controls | Running balances, tie counts and timing signals at each source event |
| int_item_balances | Reconstructed history for each item touched by a batch |
| fct_order_items | Current balance classification per item |
| mart_exceptions | One finding per case and reason |
| mart_vendor_review | One company and supplier, counting each flagged item once |

See [Controls and operations](docs/controls.md) for rule definitions, incremental behavior and recovery.

## Native dbt verification

[Native benchmark](native_stress.json) | [Test results](docs/demo-results.json)

Run python native_stress.py for a separate, disposable DuckDB warehouse. The native benchmark records elapsed wall time including process startup and excluding fixture creation. All 34 tests passed on 1,040,000 synthetic events. The demo file in this package was rendered by the native build. Running preview.py replaces it with a separate SQLite example.

## Verification

- [13 supplemental tests](checks.txt) use the actual model SQL rendered with Jinja and executed on SQLite. They cover replay, rollback, timing, tolerance, metadata drift and intentional corruption.
- [Stress test](benchmark.json) repeats 16 fictional cases under unique identifiers. Reproduce with `python benchmark.py --copies 20000`. Timing includes SQLite model execution and twelve SQL checks, excluding source extraction.
- The GitHub Actions workflow includes a Docker Airflow smoke test and runs the native dbt integration test for an incremental update, replay and full refresh, followed by a demo build with documentation. It uploads dbt artifacts and the resulting HTML.
- Native dbt Core 1.10.23 and dbt-duckdb 1.10.1 passed the integration sequence and demo build. The original archive passed the full and incremental builds. The [Docker Airflow demo](docs/airflow-demo.json) passed all six stages and the published payload matched native dbt. GitHub-hosted CI remains unverified. This dbt release is deprecated. The lock file captures the tested Windows environment for reproduction only. Upgrade and revalidate before deployment. No Snowflake account is required.

# SubscriptionOps

An end-to-end ELT pipeline for turning synthetic SaaS customer, billing, and product-usage data into trusted revenue and retention metrics.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![dbt Core](https://img.shields.io/badge/dbt_Core-1.11-FF694B?logo=dbt&logoColor=white)](https://www.getdbt.com/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Apache Airflow](https://img.shields.io/badge/Apache_Airflow-3.2.2-017CEE?logo=apacheairflow&logoColor=white)](https://airflow.apache.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![CI](https://github.com/sarva-20/subscriptionOPS/actions/workflows/ci.yml/badge.svg)](https://github.com/sarva-20/subscriptionOPS/actions/workflows/ci.yml)

## What it does

SubscriptionOps generates synthetic users, subscriptions, payments, and product events, then builds analytics models for:

- Monthly recurring revenue (MRR) and active subscriptions
- Monthly active users and product activity
- Voluntary and involuntary churn
- Customer subscription summaries

It demonstrates a layered ELT workflow with Python and Faker, dbt Core, DuckDB, and Apache Airflow. A read-only Streamlit dashboard displays pipeline steps, metrics, mart data, and recorded dbt test results.

## Pipeline

```text
Python data generator
        ↓
CSV seeds ── dbt seed ──► DuckDB
                           │
                   staging views
                           ↓
                intermediate views
                           ↓
                    marts + tests
                           ↓
                 Streamlit dashboard
```

| Layer | Purpose | Example models/data |
| --- | --- | --- |
| Seeds | Synthetic operational data | `raw_users`, `raw_subscriptions`, `raw_payments`, `raw_events` |
| Staging | Source-aligned dbt views | `stg_users`, `stg_subscriptions`, `stg_payments`, `stg_events` |
| Intermediate | Reusable lifecycle and activity logic | `int_subscription_periods`, `int_user_activity_daily` |
| Marts | Business-ready tables | `dim_users`, `fct_mrr`, `fct_churn`, `fct_user_activity` |

Churn is attributed as involuntary when a subscription has a failed payment within 60 days before cancellation; otherwise it is voluntary. MRR is calculated from plan prices and subscriptions active in each month.

## Quick start

### Local pipeline

Requirements: Python 3.12 and pip.

```bash
git clone https://github.com/sarva-20/subscriptionOPS.git
cd subscriptionOPS

python3 -m venv .venv
source .venv/bin/activate
python -m pip install dbt-duckdb==1.11.0 faker

python data_generator/generate_data.py
cd dbt_project
dbt build --profiles-dir .
cd ..
```

`dbt build` loads the CSV seeds, builds the models, and runs the data quality tests. The DuckDB file is created at `dbt_project/dev.duckdb`.

### Dashboard

With the pipeline built and the virtual environment active:

```bash
python -m pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Open the local URL printed by Streamlit (typically `http://localhost:8501`). The dashboard reads the dbt marts and the latest `dbt_project/target/run_results.json`. Use the what-if simulator to preview pricing and churn changes without changing saved data. The confirmed pipeline action regenerates CSV seeds and rebuilds the local DuckDB database. To use another DuckDB file, set `SUBSCRIPTIONOPS_DB` before launching Streamlit.

### Airflow with Docker

```bash
docker compose up --build
```

Open `http://localhost:8080`, retrieve the generated credentials, and unpause and trigger the `saas_analytics_elt` DAG:

```bash
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
```

The DAG runs data generation, `dbt seed`, `dbt run`, and `dbt test` in sequence.

## Data quality

dbt tests cover unique and non-null keys, accepted values, and relationships between users, subscriptions, and payments. Custom SQL tests check subscription date validity, duplicate active subscriptions, non-negative MRR, and churn rates between 0% and 100%.

CI runs the synthetic data generator and `dbt build` on pushes and pull requests targeting `main`.

## Project layout

```text
subscriptionOPS/
├── airflow/dags/             # ELT orchestration DAG
├── data_generator/           # Synthetic CSV generation
├── dashboard/                # Streamlit app, UI, and data access
├── dbt_project/
│   ├── models/                # Staging, intermediate, and marts
│   ├── seeds/                 # Generated source CSV files
│   └── tests/                 # Business-rule SQL tests
├── .github/workflows/         # CI workflow
├── Dockerfile
└── docker-compose.yml
```

"""Data access for the SubscriptionOps dashboard."""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("SUBSCRIPTIONOPS_DB", PROJECT_ROOT / "dbt_project" / "dev.duckdb"))
RUN_RESULTS_PATH = PROJECT_ROOT / "dbt_project" / "target" / "run_results.json"


@dataclass
class DashboardData:
    latest_mrr: Any
    latest_activity: Any
    latest_churn: Any
    latest_churn_rate: Any
    active_subscribers: Any
    mrr_rows: list[tuple[Any, ...]]
    churn_rows: list[tuple[Any, ...]]
    activity_rows: list[tuple[Any, ...]]
    model_counts: list[tuple[Any, ...]]


def load_run_results() -> dict[str, Any]:
    if not RUN_RESULTS_PATH.exists():
        return {"results": []}
    with RUN_RESULTS_PATH.open() as file:
        return json.load(file)


def load_dashboard_data(duckdb: Any) -> DashboardData:
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        metrics = connection.execute(
            """
            select
                (select mrr from fct_mrr order by month desc limit 1),
                (select monthly_active_users from fct_user_activity order by month desc limit 1),
                (select coalesce(sum(churned_subscriptions), 0)
                 from fct_churn
                 where month = (select max(month) from fct_churn)),
                coalesce((
                    select sum(churned_subscriptions) * 100.0
                        / nullif(max(active_subscriptions_start_of_month), 0)
                    from fct_churn
                    where month = (select max(month) from fct_churn)
                ), 0),
                (select count(*) from dim_users where is_active_subscriber)
            """
        ).fetchone()
        mrr_rows = connection.execute(
            "select month, active_subscriptions, mrr from fct_mrr order by month desc limit 12"
        ).fetchall()
        churn_rows = connection.execute(
            """
            select month, churn_type, churned_subscriptions, churn_rate_pct
            from fct_churn
            order by month desc, churn_type
            limit 12
            """
        ).fetchall()
        activity_rows = connection.execute(
            """
            select month, monthly_active_users, total_events, avg_events_per_active_day
            from fct_user_activity
            order by month desc
            limit 12
            """
        ).fetchall()
        model_counts = connection.execute(
            """
            select 'dim_users' as model, count(*) as rows from dim_users
            union all select 'fct_mrr', count(*) from fct_mrr
            union all select 'fct_churn', count(*) from fct_churn
            union all select 'fct_user_activity', count(*) from fct_user_activity
            order by model
            """
        ).fetchall()

    return DashboardData(
        latest_mrr=metrics[0],
        latest_activity=metrics[1],
        latest_churn=metrics[2],
        latest_churn_rate=metrics[3],
        active_subscribers=metrics[4],
        mrr_rows=mrr_rows,
        churn_rows=churn_rows,
        activity_rows=activity_rows,
        model_counts=model_counts,
    )

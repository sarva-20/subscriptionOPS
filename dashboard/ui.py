"""Streamlit presentation components for the SubscriptionOps dashboard."""

from pathlib import Path
from typing import Any

import streamlit as st

if __package__:
    from .data import DashboardData
else:
    from data import DashboardData


PIPELINE_STEPS = [
    ("01", "Generate data", "Python creates users, subscriptions, events, and payments."),
    ("02", "Load seeds", "dbt loads the generated CSV files into DuckDB."),
    ("03", "Transform models", "Staging and intermediate views feed the analytics marts."),
    ("04", "Run quality checks", "dbt validates keys, relationships, dates, MRR, and churn."),
]


def render_page_header() -> None:
    st.title("SubscriptionOps")
    st.caption("A transparent view of the synthetic SaaS ELT pipeline and its trusted outputs.")


def render_pipeline_steps() -> None:
    st.markdown(
        """
        <style>
        .step-card {
            border: 1px solid #d9e2ec;
            border-radius: 12px;
            padding: 14px;
            min-height: 120px;
            background: #f8fafc;
        }
        .step-number {
            color: #2563eb;
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.08em;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.subheader("What happens to the data")
    step_columns = st.columns(len(PIPELINE_STEPS))
    for column, (number, title, description) in zip(step_columns, PIPELINE_STEPS):
        with column:
            st.markdown(
                f"""
                <div class="step-card">
                    <div class="step-number">{number}</div>
                    <strong>{title}</strong>
                    <p>{description}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_database_missing(db_path: Path) -> None:
    st.warning(f"DuckDB output not found at `{db_path}`.")
    st.info(
        "Run the pipeline first: `python3 data_generator/generate_data.py`, "
        "then `cd dbt_project && dbt build --profiles-dir .`."
    )


def render_database_error(error: Exception) -> None:
    st.error(f"Could not read the dbt output: {error}")
    st.info("Run `dbt build --profiles-dir .` from `dbt_project/` and refresh this page.")


def _format_currency(value: Any) -> str:
    return f"${float(value or 0):,.0f}"


def _render_table(headers: list[str], rows: list[tuple[Any, ...]]) -> None:
    if not rows:
        st.caption("No rows available.")
        return
    st.dataframe(
        [dict(zip(headers, row)) for row in rows],
        width="stretch",
        hide_index=True,
    )


def _render_test_status(run_results: dict[str, Any]) -> tuple[int, int, int]:
    results = run_results.get("results", [])
    passed = sum(result.get("status") == "pass" for result in results)
    failed = sum(result.get("status") == "fail" for result in results)

    if failed:
        st.error(f"{failed} dbt test(s) failed in the recorded run.")
    elif results:
        st.success("All recorded dbt tests passed.")
    else:
        st.warning("No dbt test results were found. Run `dbt test` to populate the pipeline status.")

    return passed, failed, len(results)


def render_dashboard(data: DashboardData, run_results: dict[str, Any], db_path: Path) -> None:
    metric_columns = st.columns(5)
    metric_columns[0].metric("Latest MRR", _format_currency(data.latest_mrr))
    metric_columns[1].metric("Active subscribers", data.active_subscribers)
    metric_columns[2].metric("Monthly active users", data.latest_activity or 0)
    metric_columns[3].metric("Latest churned", data.latest_churn or 0)

    passed, _, total = _render_test_status(run_results)
    metric_columns[4].metric("dbt tests passed", f"{passed}/{total}")

    st.subheader("Latest analytics")
    left, right = st.columns(2)
    with left:
        st.markdown("#### MRR by month")
        _render_table(["month", "active_subscriptions", "mrr"], data.mrr_rows)
    with right:
        st.markdown("#### Churn by month")
        _render_table(
            ["month", "churn_type", "churned_subscriptions", "churn_rate_pct"],
            data.churn_rows,
        )

    st.subheader("Usage and model lineage")
    left, right = st.columns(2)
    with left:
        st.markdown("#### User activity")
        _render_table(
            ["month", "monthly_active_users", "total_events", "avg_events_per_active_day"],
            data.activity_rows,
        )
    with right:
        st.markdown("#### dbt model row counts")
        _render_table(["model", "rows"], data.model_counts)

    with st.sidebar:
        st.header("Pipeline status")
        st.caption(f"Database: `{db_path}`")
        st.caption(f"Recorded test results: {total}")
        if st.button("Refresh dashboard"):
            st.rerun()

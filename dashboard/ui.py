"""Streamlit presentation components for the SubscriptionOps dashboard."""

import shlex
import subprocess
from pathlib import Path
from typing import Any

import streamlit as st

if __package__:
    from .data import DashboardData
    from .pipeline import PIPELINE_COMMANDS, run_pipeline_step, validate_pipeline_runtime
    from .simulation import simulate_scenario
else:
    from data import DashboardData
    from pipeline import PIPELINE_COMMANDS, run_pipeline_step, validate_pipeline_runtime
    from simulation import simulate_scenario


PIPELINE_STEPS = [
    ("01", "Generate data", "Python creates the synthetic CSV files."),
    ("02", "Load seeds", "dbt loads CSVs into DuckDB."),
    ("03", "Transform", "dbt builds staging, intermediate, and mart models."),
    ("04", "Validate", "dbt checks keys, relationships, and business rules."),
]


def render_page_header() -> None:
    st.title("SubscriptionOps")
    st.caption("A transparent view of the synthetic SaaS ELT pipeline and its trusted outputs.")


def render_pipeline_steps() -> None:
    st.subheader("What happens to the data")
    for row_start in range(0, len(PIPELINE_STEPS), 2):
        step_columns = st.columns(2)
        row_steps = PIPELINE_STEPS[row_start : row_start + 2]
        for column, (number, title, description) in zip(step_columns, row_steps):
            with column:
                with st.container(border=True):
                    st.caption(number)
                    st.markdown(f"**{title}**")
                    st.caption(description)


def render_pipeline_runner() -> None:
    with st.expander("Run a fresh pipeline simulation"):
        st.warning(
            "This regenerates the CSV seed files and rebuilds the local DuckDB database."
        )
        with st.form("run_pipeline_form"):
            confirmed = st.checkbox(
                "I understand this updates generated data and local analytics tables."
            )
            submitted = st.form_submit_button("Generate data and build analytics")

        if not submitted:
            return
        if not confirmed:
            st.error("Confirm the data update before starting the pipeline.")
            return

        try:
            validate_pipeline_runtime()
        except OSError as error:
            st.error(f"Pipeline was not started: {error}")
            return

        failed = False
        for step in PIPELINE_COMMANDS:
            with st.status(f"Running: {step.label}", expanded=True) as status:
                st.code(shlex.join(step.command), language="bash")
                try:
                    result = run_pipeline_step(step)
                except (OSError, subprocess.TimeoutExpired) as error:
                    st.error(f"Could not complete this step: {error}")
                    status.update(label=f"Failed: {step.label}", state="error")
                    failed = True
                    break

                output = "\n".join(
                    part for part in (result.stdout, result.stderr) if part
                ).strip()
                if output:
                    output_lines = output.splitlines()
                    if len(output_lines) > 120:
                        st.caption(f"Showing the final 120 of {len(output_lines)} output lines.")
                    st.code("\n".join(output_lines[-120:]), language="text")

                if result.returncode:
                    st.error(f"Step exited with code {result.returncode}.")
                    status.update(label=f"Failed: {step.label}", state="error")
                    failed = True
                    break

                status.update(label=f"Completed: {step.label}", state="complete")

        if not failed:
            st.success("Pipeline completed. Refreshing dashboard data.")
            st.rerun()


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
    results = [
        result
        for result in run_results.get("results", [])
        if result.get("unique_id", "").startswith("test.")
    ]
    passed = sum(result.get("status") == "pass" for result in results)
    failed = sum(result.get("status") in {"fail", "error"} for result in results)

    if failed:
        st.error(f"{failed} dbt test(s) failed in the recorded run.")
    elif results and passed == len(results):
        st.success("All recorded dbt tests passed.")
    elif results:
        st.warning(f"{passed} of {len(results)} recorded dbt tests passed.")
    else:
        st.warning("No dbt test results were found. Run `dbt test` to populate the pipeline status.")

    return passed, failed, len(results)


def _render_scenario_simulator(data: DashboardData) -> None:
    st.subheader("What-if simulator")
    st.caption(
        "Try pricing and churn changes against the latest recorded metrics. "
        "This preview does not modify your database."
    )
    with st.container(border=True):
        price_column, churn_column = st.columns(2)
        with price_column:
            price_increase = st.slider(
                "Average price increase",
                min_value=0,
                max_value=100,
                value=0,
                step=5,
                format="%d%%",
                help="Applied to current MRR as a simple portfolio-wide pricing assumption.",
            )
        with churn_column:
            churn_reduction = st.slider(
                "Relative churn reduction",
                min_value=0,
                max_value=100,
                value=0,
                step=5,
                format="%d%%",
                help="Reduction relative to the latest recorded monthly churn rate.",
            )
        projection = simulate_scenario(
            current_mrr=float(data.latest_mrr or 0),
            observed_churn_rate_pct=float(data.latest_churn_rate or 0),
            price_increase_pct=price_increase,
            churn_reduction_pct=churn_reduction,
        )

        st.caption(
            f"Latest recorded churn rate: {float(data.latest_churn_rate or 0):.2f}%"
        )
        projection_metrics = st.columns(2)
        projection_metrics[0].metric(
            "Baseline next-month MRR",
            _format_currency(projection.baseline_mrr),
        )
        projection_metrics[1].metric(
            "Scenario next-month MRR",
            _format_currency(projection.projected_mrr),
            delta=f"${projection.mrr_change:+,.0f}",
        )
        st.metric(
            "Scenario churn rate",
            f"{projection.projected_churn_rate_pct:.2f}%",
        )
        st.caption(
            "Estimate = current MRR × (1 + price increase) × "
            "(1 − adjusted churn rate). It assumes these settings apply "
            "for one month and is not a forecast."
        )


def render_dashboard(data: DashboardData, run_results: dict[str, Any], db_path: Path) -> None:
    primary_metrics = st.columns(3)
    primary_metrics[0].metric("Latest MRR", _format_currency(data.latest_mrr))
    primary_metrics[1].metric("Active subscribers", data.active_subscribers)
    primary_metrics[2].metric("Monthly active users", data.latest_activity or 0)

    passed, _, total = _render_test_status(run_results)
    secondary_metrics = st.columns(2)
    secondary_metrics[0].metric("Latest churned", data.latest_churn or 0)
    secondary_metrics[1].metric("dbt tests passed", f"{passed}/{total}")

    _render_scenario_simulator(data)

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
        st.caption(f"Database: `{db_path.name}`")
        st.caption(f"Recorded test results: {total}")
        if st.button("Refresh dashboard"):
            st.rerun()

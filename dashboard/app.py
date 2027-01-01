"""Streamlit entry point for the SubscriptionOps dashboard."""

import streamlit as st

if __package__:
    from .data import DB_PATH, load_dashboard_data, load_run_results
    from .ui import (
        render_dashboard,
        render_database_error,
        render_database_missing,
        render_page_header,
        render_pipeline_steps,
        render_pipeline_runner,
    )
else:
    from data import DB_PATH, load_dashboard_data, load_run_results
    from ui import (
        render_dashboard,
        render_database_error,
        render_database_missing,
        render_page_header,
        render_pipeline_steps,
        render_pipeline_runner,
    )


st.set_page_config(
    page_title="SubscriptionOps Dashboard",
    page_icon="📊",
    layout="wide",
)

render_page_header()
render_pipeline_steps()
st.divider()
render_pipeline_runner()

run_results = load_run_results()

if not DB_PATH.exists():
    render_database_missing(DB_PATH)
    st.stop()

try:
    import duckdb
except ImportError:
    st.error(
        "DuckDB is not installed. Install dashboard dependencies with "
        "`pip install -r dashboard/requirements.txt`."
    )
    st.stop()

try:
    dashboard_data = load_dashboard_data(duckdb)
except duckdb.Error as error:
    render_database_error(error)
    st.stop()

render_dashboard(dashboard_data, run_results, DB_PATH)

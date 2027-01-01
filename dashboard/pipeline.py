"""Local ELT commands that can be launched from the dashboard."""

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DBT_PROJECT_DIR = PROJECT_ROOT / "dbt_project"


@dataclass(frozen=True)
class PipelineStep:
    label: str
    command: tuple[str, ...]
    working_directory: Path


PIPELINE_COMMANDS = (
    PipelineStep(
        label="Generate synthetic CSV data",
        command=(sys.executable, str(PROJECT_ROOT / "data_generator" / "generate_data.py")),
        working_directory=PROJECT_ROOT,
    ),
    PipelineStep(
        label="Build dbt models and run tests",
        command=("dbt", "build", "--profiles-dir", "."),
        working_directory=DBT_PROJECT_DIR,
    ),
)


def _find_dbt_executable() -> str:
    executable = shutil.which("dbt")
    if executable is None:
        raise FileNotFoundError(
            "dbt was not found on PATH. Install the pipeline dependencies "
            "and activate that environment before launching the dashboard."
        )
    return executable


def validate_pipeline_runtime() -> None:
    _find_dbt_executable()


def run_pipeline_step(step: PipelineStep) -> subprocess.CompletedProcess[str]:
    command = step.command
    if command[0] == "dbt":
        command = (_find_dbt_executable(), *command[1:])

    return subprocess.run(
        command,
        cwd=step.working_directory,
        capture_output=True,
        text=True,
        timeout=900,
        check=False,
    )

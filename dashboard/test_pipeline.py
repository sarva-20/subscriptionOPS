"""Tests for dashboard-triggered pipeline validation."""

import unittest
from unittest.mock import patch

from dashboard.pipeline import validate_pipeline_runtime


class ValidatePipelineRuntimeTests(unittest.TestCase):
    @patch("dashboard.pipeline.shutil.which", return_value=None)
    def test_requires_dbt_before_pipeline_execution(self, _which):
        with self.assertRaisesRegex(FileNotFoundError, "dbt was not found"):
            validate_pipeline_runtime()

    @patch("dashboard.pipeline.shutil.which", return_value="/venv/bin/dbt")
    def test_accepts_dbt_on_path(self, _which):
        validate_pipeline_runtime()


if __name__ == "__main__":
    unittest.main()

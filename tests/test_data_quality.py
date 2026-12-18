"""Tests for src/data_quality.py data quality checks."""

from __future__ import annotations

import csv
import os
import subprocess
import sys

import pandas as pd
import pytest

# Make src importable when running pytest from the repo root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.data_quality import (  # noqa: E402
    CMD_COLUMNS,
    COMPASS_ANGLE_COLUMNS,
    NEGATIVE_FORBIDDEN,
    DataQualityReport,
    PHASES,
    validate_run,
    write_report,
)
from src.io import COLUMNS  # noqa: E402

REPO_ROOT = os.path.join(os.path.dirname(__file__), "..")
SAMPLE_RUN_CSV = os.path.join(REPO_ROOT, "examples", "sample_run.csv")


def _write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)


def _make_clean_run(tmp_path, n_rows=3):
    path = os.path.join(tmp_path, "clean_run.csv")
    header = list(COLUMNS)
    rows = []
    for i in range(n_rows):
        t = i * 0.1
        row = [
            f"{t:.2f}",
            "0.0", "-173.2051", "100.0",
            "25.0", "-1.732", "1.0",
            "12.0", "28.0", "180.0",
            "11264.0", "200.0", "2.0",
            "8.0", "0.0", "25.79", "75.92",
            "22528.0",
            "reel_out",
            "2.0", "12000.0", "30.0", "65.0",
        ]
        rows.append(row)
    _write_csv(path, header, rows)
    return path


def _make_run_with_values(tmp_path, column_overrides, n_rows=3):
    """Build a run where specific columns get specific values per row."""
    path = os.path.join(tmp_path, "variant_run.csv")
    header = list(COLUMNS)
    rows = []
    for i in range(n_rows):
        row = [
            f"{i * 0.1:.2f}",
            "0.0", "-173.2051", "100.0",
            "25.0", "-1.732", "1.0",
            "12.0", "28.0", "180.0",
            "11264.0", "200.0", "2.0",
            "8.0", "0.0", "25.79", "75.92",
            "22528.0",
            "reel_out",
            "2.0", "12000.0", "30.0", "65.0",
        ]
        for col, val in column_overrides.items():
            col_idx = header.index(col)
            row[col_idx] = val
        rows.append(row)
    _write_csv(path, header, rows)
    return path


# ---------------------------------------------------------------------------
# Clean sample
# ---------------------------------------------------------------------------
def test_clean_sample_passes(tmp_path):
    path = _make_clean_run(tmp_path)
    report = validate_run(path)
    assert report.overall == "PASS"
    assert report.n_rows == 3
    assert all(c.status == "PASS" for c in report.checks)


def test_examples_sample_run_passes():
    report = validate_run(SAMPLE_RUN_CSV)
    assert report.overall == "PASS"
    assert report.n_rows == 2


# ---------------------------------------------------------------------------
# Header issues
# ---------------------------------------------------------------------------
def test_missing_column_header_fails(tmp_path):
    path = os.path.join(tmp_path, "missing_col.csv")
    header = [c for c in COLUMNS if c != "wind_speed_mps"]
    rows = [["0.0", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
             "11264", "200", "2", "0", "0", "25.79", "75.92", "22528", "reel_out",
             "2", "12000", "30", "65"]]
    _write_csv(path, header, rows)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Header structure" and c.status == "FAIL" for c in report.checks)


def test_extra_column_header_fails(tmp_path):
    path = os.path.join(tmp_path, "extra_col.csv")
    header = list(COLUMNS) + ["extra_col"]
    rows = [["0.0", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
             "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
             "2", "12000", "30", "65", "junk"]]
    _write_csv(path, header, rows)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Header structure" and c.status == "FAIL" for c in report.checks)


def test_wrong_column_order_fails(tmp_path):
    path = os.path.join(tmp_path, "wrong_order.csv")
    header = list(COLUMNS)
    header[0], header[1] = header[1], header[0]
    rows = [["0.0", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
             "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
             "2", "12000", "30", "65"]]
    _write_csv(path, header, rows)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Header structure" and c.status == "FAIL" for c in report.checks)


def test_duplicate_header_column_fails(tmp_path):
    path = os.path.join(tmp_path, "dup_header.csv")
    header = list(COLUMNS)
    header.append("time_s")  # duplicate first column
    rows = [["0.0", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
             "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
             "2", "12000", "30", "65", "0.0"]]
    _write_csv(path, header, rows)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Duplicate header columns" and c.status == "FAIL" for c in report.checks)


# ---------------------------------------------------------------------------
# 3.4e38, NaN, inf
# ---------------------------------------------------------------------------
def test_34e38_marker_is_missing_and_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"wind_speed_mps": "3.4028235e+38"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Missing values (non-cmd)" and c.status == "FAIL" for c in report.checks)


def test_nan_is_missing_and_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"wind_speed_mps": "NaN"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Missing values (non-cmd)" and c.status == "FAIL" for c in report.checks)


def test_inf_is_missing_and_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"wind_speed_mps": "inf"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Missing values (non-cmd)" and c.status == "FAIL" for c in report.checks)


def test_abs_ge_1e30_is_missing(tmp_path):
    path = _make_run_with_values(tmp_path, {"wind_speed_mps": "-1.5e30"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Missing values (non-cmd)" and c.status == "FAIL" for c in report.checks)


# ---------------------------------------------------------------------------
# Non-numeric values
# ---------------------------------------------------------------------------
def test_non_numeric_in_numeric_column_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"wind_speed_mps": "not_a_number"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Non-numeric values" and c.status == "FAIL" for c in report.checks)


# ---------------------------------------------------------------------------
# Negative values — forbidden vs allowed
# ---------------------------------------------------------------------------
def test_forbidden_negative_wind_speed_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"wind_speed_mps": "-5.0"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Negative values (forbidden)" and c.status == "FAIL" for c in report.checks)


def test_forbidden_negative_tether_length_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"tether_length_m": "-10.0"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Negative values (forbidden)" and c.status == "FAIL" for c in report.checks)


def test_forbidden_negative_tether_force_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"tether_force_N": "-100.0"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Negative values (forbidden)" and c.status == "FAIL" for c in report.checks)


def test_allowed_negative_power_w_passes(tmp_path):
    path = _make_run_with_values(tmp_path, {"power_W": "-22528.0", "reel_speed_mps": "-2.0"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "PASS"
    assert not any(c.name == "Negative values (forbidden)" and c.status == "FAIL" for c in report.checks)


def test_allowed_negative_reel_speed_passes(tmp_path):
    path = _make_run_with_values(
        tmp_path, {"reel_speed_mps": "-2.0", "power_W": "-22528.0"}, n_rows=2
    )
    report = validate_run(path)
    assert report.overall == "PASS"


def test_allowed_negative_cmd_reel_speed_passes(tmp_path):
    path = _make_run_with_values(tmp_path, {"cmd_reel_speed_mps": "-2.0"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "PASS"


# ---------------------------------------------------------------------------
# Time checks
# ---------------------------------------------------------------------------
def test_bad_time_duplicate_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {}, n_rows=3)
    # Make row 3 time equal row 2 time
    path2 = os.path.join(tmp_path, "dup_time.csv")
    header = list(COLUMNS)
    rows = []
    for i in range(3):
        row = [
            "0.10" if i == 2 else f"{i * 0.1:.2f}",
            "0.0", "-173.2051", "100.0",
            "25.0", "-1.732", "1.0",
            "12.0", "28.0", "180.0",
            "11264.0", "200.0", "2.0",
            "8.0", "0.0", "25.79", "75.92",
            "22528.0",
            "reel_out",
            "2.0", "12000.0", "30.0", "65.0",
        ]
        rows.append(row)
    _write_csv(path2, header, rows)
    report = validate_run(path2)
    assert report.overall == "FAIL"
    assert any(c.name == "Time monotonicity" and c.status == "FAIL" for c in report.checks)


def test_bad_time_backwards_fails(tmp_path):
    path = os.path.join(tmp_path, "back_time.csv")
    header = list(COLUMNS)
    rows = [
        ["0.00", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
         "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
         "2", "12000", "30", "65"],
        ["0.05", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
         "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
         "2", "12000", "30", "65"],
    ]
    _write_csv(path, header, rows)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Time monotonicity" and c.status == "FAIL" for c in report.checks)


def test_bad_time_wrong_step_fails(tmp_path):
    path = os.path.join(tmp_path, "wrong_step.csv")
    header = list(COLUMNS)
    rows = [
        ["0.00", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
         "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
         "2", "12000", "30", "65"],
        ["0.20", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
         "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
         "2", "12000", "30", "65"],
    ]
    _write_csv(path, header, rows)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Time monotonicity" and c.status == "FAIL" for c in report.checks)


def test_time_does_not_start_at_zero_fails(tmp_path):
    path = os.path.join(tmp_path, "nonzero_start.csv")
    header = list(COLUMNS)
    rows = [
        ["1.00", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
         "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
         "2", "12000", "30", "65"],
        ["1.10", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
         "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
         "2", "12000", "30", "65"],
    ]
    _write_csv(path, header, rows)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Time monotonicity" and c.status == "FAIL" for c in report.checks)


# ---------------------------------------------------------------------------
# Phase values
# ---------------------------------------------------------------------------
def test_empty_phase_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"phase": ""}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Phase values" and c.status == "FAIL" for c in report.checks)


def test_unknown_phase_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"phase": "flying"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Phase values" and c.status == "FAIL" for c in report.checks)


def test_valid_phases_pass(tmp_path):
    for phase in PHASES:
        path = _make_run_with_values(tmp_path, {"phase": phase}, n_rows=2)
        report = validate_run(path)
        assert report.overall == "PASS", f"phase {phase!r} should pass"


# ---------------------------------------------------------------------------
# Sparse cmd_* as WARN
# ---------------------------------------------------------------------------
def test_sparse_cmd_values_warn(tmp_path):
    path = _make_run_with_values(tmp_path, {"cmd_reel_speed_mps": ""}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "WARN"
    assert any(c.name == "Missing values (cmd_*)" and c.status == "WARN" for c in report.checks)


def test_sparse_cmd_all_columns_warn(tmp_path):
    path = os.path.join(tmp_path, "sparse_cmd.csv")
    header = list(COLUMNS)
    rows = [
        ["0.00", "0", "-173.2051", "100.0", "25", "-1.732", "1", "12", "28", "180",
         "11264", "200", "2", "8", "0", "25.79", "75.92", "22528", "reel_out",
         "", "", "", ""],
        ["0.10", "2.5", "-173.3783", "100.1", "25", "-1.732", "1", "12.3", "28.1", "180",
         "11877", "200.2", "2", "8", "0", "25.79", "75.92", "23754", "reel_out",
         "2", "12000", "30", "65"],
    ]
    _write_csv(path, header, rows)
    report = validate_run(path)
    assert report.overall == "WARN"
    assert any(c.name == "Missing values (cmd_*)" and c.status == "WARN" for c in report.checks)


# ---------------------------------------------------------------------------
# Angle WARN only
# ---------------------------------------------------------------------------
def test_angle_outside_0_360_warn(tmp_path):
    path = _make_run_with_values(tmp_path, {"wind_dir_deg": "400.0"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "WARN"
    assert any(c.name == "Angle ranges" and c.status == "WARN" for c in report.checks)


def test_angle_radian_like_warn(tmp_path):
    path = _make_run_with_values(tmp_path, {"yaw_deg": "3.14"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "WARN"
    assert any(c.name == "Angle ranges" and c.status == "WARN" for c in report.checks)


# ---------------------------------------------------------------------------
# Power consistency WARN only
# ---------------------------------------------------------------------------
def test_power_mismatch_warn(tmp_path):
    # power_W = 22528, tether_force_N * reel_speed = 11264 * 2 = 22528 -> match
    # Change power_W to something very different
    path = _make_run_with_values(tmp_path, {"power_W": "999999.0"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "WARN"
    assert any(c.name == "Power consistency" and c.status == "WARN" for c in report.checks)


# ---------------------------------------------------------------------------
# Report output
# ---------------------------------------------------------------------------
def test_write_report_returns_text():
    report = DataQualityReport(file_path="test.csv", n_rows=5, n_columns=23)
    report.add_check("Header structure", "PASS", message="OK")
    report.add_check("Time monotonicity", "FAIL", count=2, example_rows=[3, 7],
                     message="duplicate time")
    text = write_report(report)
    assert "Data Quality Report" in text
    assert "test.csv" in text
    assert "Overall: FAIL" in text
    assert "Time monotonicity: FAIL (2)" in text


# ---------------------------------------------------------------------------
# Non-file / empty file
# ---------------------------------------------------------------------------
def test_nonexistent_file_fails(tmp_path):
    path = os.path.join(tmp_path, "does_not_exist.csv")
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Header structure" and c.status == "FAIL" for c in report.checks)


def test_negative_roll_is_not_a_compass_error(tmp_path):
    path = _make_run_with_values(tmp_path, {"roll_deg": "-12.0"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "PASS"


def test_cmd_elevation_radian_like_column_warns(tmp_path):
    path = _make_run_with_values(tmp_path, {"cmd_elevation_deg": "0.52"}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "WARN"
    assert any(c.name == "Angle ranges" and c.status == "WARN" for c in report.checks)


def test_phase_with_surrounding_spaces_fails(tmp_path):
    path = _make_run_with_values(tmp_path, {"phase": " reel_out "}, n_rows=2)
    report = validate_run(path)
    assert report.overall == "FAIL"
    assert any(c.name == "Phase values" and c.status == "FAIL" for c in report.checks)


def test_module_cli_runs_from_repo_root():
    result = subprocess.run(
        [sys.executable, "-m", "src.data_quality", SAMPLE_RUN_CSV],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Overall: PASS" in result.stdout

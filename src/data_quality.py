"""Data quality checks for kite flight-log runs before model training.

Report-only: never cleans, replaces, drops, or fills data.
Reuses COLUMNS and check_columns from src.io instead of duplicating the schema.

Run from the repo root:
    python -m src.data_quality examples/sample_run.csv
"""

from __future__ import annotations

import csv
import math
import numbers
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.io import COLUMNS, check_columns

NUMERIC_COLUMNS = [c for c in COLUMNS if c != "phase"]
COMPASS_ANGLE_COLUMNS = ["yaw_deg", "wind_dir_deg", "apparent_wind_dir_deg"]
ANGLE_COLUMNS = [
    "roll_deg",
    "pitch_deg",
    "yaw_deg",
    "wind_dir_deg",
    "apparent_wind_dir_deg",
    "cmd_elevation_deg",
]
NEGATIVE_FORBIDDEN = [
    "wind_speed_mps",
    "apparent_wind_speed_mps",
    "tether_length_m",
    "tether_force_N",
    "cmd_tension_N",
    "cmd_figure8_size_m",
]
CMD_COLUMNS = ["cmd_reel_speed_mps", "cmd_tension_N", "cmd_elevation_deg", "cmd_figure8_size_m"]
PHASES = ("reel_out", "transition", "reel_in")

MISSING_THRESHOLD = 1e30
TIME_STEP = 0.1
TIME_TOLERANCE = 1e-6
ANGLE_RADIAN_LIMIT = 2 * math.pi
POWER_TOLERANCE_W = 1.0
POWER_TOLERANCE_PCT = 0.01


@dataclass
class CheckResult:
    name: str
    status: str  # PASS, WARN, FAIL
    count: int = 0
    example_rows: list[int] = field(default_factory=list)
    message: str = ""


@dataclass
class DataQualityReport:
    file_path: str
    n_rows: int
    n_columns: int
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def overall(self) -> str:
        if any(c.status == "FAIL" for c in self.checks):
            return "FAIL"
        if any(c.status == "WARN" for c in self.checks):
            return "WARN"
        return "PASS"

    def add_check(self, name, status, count=0, example_rows=None, message=""):
        self.checks.append(CheckResult(name, status, count, example_rows or [], message))


def _is_missing(value) -> bool:
    """True if value is a missing/bad marker: None, NaN, inf, empty, or abs >= 1e30."""
    if value is None:
        return True
    if isinstance(value, numbers.Real) and not isinstance(value, bool):
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            return True
        if abs(number) >= MISSING_THRESHOLD:
            return True
    if isinstance(value, str):
        if value.strip() == "":
            return True
        try:
            f = float(value)
            if math.isnan(f) or math.isinf(f):
                return True
            if abs(f) >= MISSING_THRESHOLD:
                return True
        except (ValueError, TypeError):
            pass
    return False


def _to_float(value):
    """Try to convert value to float. Returns (ok, float_value)."""
    if value is None:
        return False, None
    if isinstance(value, bool):
        return False, None
    if isinstance(value, numbers.Real):
        return True, float(value)
    if isinstance(value, str):
        s = value.strip()
        if s == "":
            return False, None
        try:
            return True, float(s)
        except (ValueError, TypeError):
            return False, None
    return False, None


def validate_run(path: str | Path) -> DataQualityReport:
    """Run all data quality checks on a run CSV file. Report only, never modify."""
    path = Path(path)
    report = DataQualityReport(file_path=str(path), n_rows=0, n_columns=len(COLUMNS))

    # --- Check 0: duplicate header columns (check_columns does not catch this) ---
    dupes = []
    try:
        with path.open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.reader(fh)
            try:
                raw_header = next(reader)
            except StopIteration:
                raw_header = []
        raw_header = [h.strip() for h in raw_header]
        seen = set()
        for h in raw_header:
            if h in seen:
                dupes.append(h)
            seen.add(h)
    except OSError:
        dupes = []

    if dupes:
        report.add_check(
            "Duplicate header columns",
            "FAIL",
            count=len(dupes),
            message=f"Duplicate columns: {', '.join(dupes)}",
        )

    # --- Check 1: header structure (reuse check_columns from src.io) ---
    try:
        check_columns(str(path))
        report.add_check("Header structure", "PASS", message="All 23 columns present in correct order")
    except ValueError as exc:
        report.add_check("Header structure", "FAIL", message=str(exc))
        return report  # Cannot proceed without a valid header

    # --- Check 2: load data ---
    try:
        df = pd.read_csv(str(path))
    except Exception as exc:  # noqa: BLE001
        report.add_check("Data load", "FAIL", message=f"Failed to read CSV: {exc}")
        return report

    report.n_rows = len(df)
    report.n_columns = len(df.columns)

    # --- Check 3: non-numeric values in numeric columns ---
    non_numeric_issues = []
    for col in NUMERIC_COLUMNS:
        if col not in df.columns:
            continue
        for idx, val in df[col].items():
            ok, _ = _to_float(val)
            if not ok and not _is_missing(val):
                non_numeric_issues.append((col, idx + 2))  # +2: header row + 0-based index

    if non_numeric_issues:
        cols = sorted({c for c, _ in non_numeric_issues})
        rows = sorted({r for _, r in non_numeric_issues})[:5]
        report.add_check(
            "Non-numeric values",
            "FAIL",
            count=len(non_numeric_issues),
            example_rows=rows,
            message=f"Columns: {', '.join(cols)}",
        )
    else:
        report.add_check("Non-numeric values", "PASS")

    # --- Check 4: missing values ---
    missing_issues = []
    for col in NUMERIC_COLUMNS + ["phase"]:
        if col not in df.columns:
            continue
        for idx, val in df[col].items():
            if _is_missing(val):
                missing_issues.append((col, idx + 2))

    cmd_missing = [(c, r) for c, r in missing_issues if c in CMD_COLUMNS]
    other_missing = [(c, r) for c, r in missing_issues if c not in CMD_COLUMNS]

    if other_missing:
        cols = sorted({c for c, _ in other_missing})
        rows = sorted({r for _, r in other_missing})[:5]
        report.add_check(
            "Missing values (non-cmd)",
            "FAIL",
            count=len(other_missing),
            example_rows=rows,
            message=f"Columns: {', '.join(cols)}",
        )
    else:
        report.add_check("Missing values (non-cmd)", "PASS", count=0)

    if cmd_missing:
        cols = sorted({c for c, _ in cmd_missing})
        rows = sorted({r for _, r in cmd_missing})[:5]
        report.add_check(
            "Missing values (cmd_*)",
            "WARN",
            count=len(cmd_missing),
            example_rows=rows,
            message=f"Columns: {', '.join(cols)}",
        )
    else:
        report.add_check("Missing values (cmd_*)", "PASS", count=0)

    # --- Check 5: negative values in forbidden columns ---
    negative_forbidden_issues = []
    for col in NEGATIVE_FORBIDDEN:
        if col not in df.columns:
            continue
        for idx, val in df[col].items():
            if _is_missing(val):
                continue
            ok, fval = _to_float(val)
            if ok and fval < 0:
                negative_forbidden_issues.append((col, idx + 2, fval))

    if negative_forbidden_issues:
        cols = sorted({c for c, _, _ in negative_forbidden_issues})
        rows = sorted({r for _, r, _ in negative_forbidden_issues})[:5]
        report.add_check(
            "Negative values (forbidden)",
            "FAIL",
            count=len(negative_forbidden_issues),
            example_rows=rows,
            message=f"Columns: {', '.join(cols)}",
        )
    else:
        report.add_check("Negative values (forbidden)", "PASS")

    # --- Check 6: time_s must start at 0 and step by 0.1s ---
    time_issues = []
    if "time_s" in df.columns:
        times = df["time_s"].tolist()
        if len(times) == 0:
            time_issues.append(("No time values", 2))
        else:
            ok, t0 = _to_float(times[0])
            if not ok or _is_missing(t0):
                time_issues.append((f"time_s first value is missing/non-numeric: {times[0]!r}", 2))
            elif abs(t0 - 0.0) > TIME_TOLERANCE:
                time_issues.append((f"time_s starts at {t0}, expected 0.0", 2))

            prev = None
            for i, t in enumerate(times):
                row = i + 2
                ok, ft = _to_float(t)
                if not ok or _is_missing(ft):
                    if i > 0:
                        time_issues.append((f"time_s missing/non-numeric at row {row}", row))
                    continue
                if prev is not None:
                    diff = ft - prev
                    if abs(diff) <= TIME_TOLERANCE:
                        time_issues.append((f"time_s duplicate at row {row} (step={diff:.6f})", row))
                    elif diff < 0:
                        time_issues.append((f"time_s backwards at row {row} (step={diff:.6f})", row))
                    elif abs(diff - TIME_STEP) > TIME_TOLERANCE:
                        time_issues.append(
                            (f"time_s wrong step at row {row} (step={diff:.6f}, expected 0.1)", row)
                        )
                prev = ft

    if time_issues:
        rows = sorted({r for _, r in time_issues})[:5]
        report.add_check(
            "Time monotonicity",
            "FAIL",
            count=len(time_issues),
            example_rows=rows,
            message="; ".join(m for m, _ in time_issues[:3]),
        )
    else:
        report.add_check("Time monotonicity", "PASS")

    # --- Check 7: phase values ---
    phase_issues = []
    if "phase" in df.columns:
        for idx, val in df["phase"].items():
            row = idx + 2
            if _is_missing(val):
                phase_issues.append(("phase empty/missing", row))
            elif str(val) not in PHASES:
                phase_issues.append((f"phase unknown: {val!r}", row))

    if phase_issues:
        rows = sorted({r for _, r in phase_issues})[:5]
        report.add_check(
            "Phase values",
            "FAIL",
            count=len(phase_issues),
            example_rows=rows,
            message="; ".join(m for m, _ in phase_issues[:3]),
        )
    else:
        report.add_check("Phase values", "PASS")

    # --- Check 8: angle ranges/units (WARN only, never convert) ---
    # Compass directions must lie in [0, 360). Roll and pitch may be
    # negative, so they are not compass-checked. A single small angle can
    # be legitimate degrees, so radian suspicion is column-level: every
    # non-zero value in the column fits inside [-2*pi, 2*pi].
    angle_issues = []
    for col in ANGLE_COLUMNS:
        if col not in df.columns:
            continue
        valid_values = []
        for idx, val in df[col].items():
            if _is_missing(val):
                continue
            ok, fval = _to_float(val)
            if not ok:
                continue
            valid_values.append((idx + 2, fval))
            if col in COMPASS_ANGLE_COLUMNS and (fval < 0 or fval >= 360):
                angle_issues.append((col, idx + 2, fval, "outside [0, 360)"))
        non_zero = [(row, value) for row, value in valid_values if value != 0]
        if non_zero and all(abs(value) <= ANGLE_RADIAN_LIMIT for _, value in non_zero):
            angle_issues.extend(
                (col, row, value, "column looks radian-like") for row, value in non_zero
            )

    if angle_issues:
        cols = sorted({c for c, _, _, _ in angle_issues})
        rows = sorted({r for _, r, _, _ in angle_issues})[:5]
        report.add_check(
            "Angle ranges",
            "WARN",
            count=len(angle_issues),
            example_rows=rows,
            message=f"Columns: {', '.join(cols)}",
        )
    else:
        report.add_check("Angle ranges", "PASS", count=0)

    # --- Check 9: power consistency (WARN only) ---
    power_issues = []
    if all(c in df.columns for c in ["power_W", "tether_force_N", "reel_speed_mps"]):
        for idx in df.index:
            row = idx + 2
            try:
                pw = float(df.loc[idx, "power_W"])
                tf = float(df.loc[idx, "tether_force_N"])
                rs = float(df.loc[idx, "reel_speed_mps"])
            except (ValueError, TypeError):
                continue
            if _is_missing(pw) or _is_missing(tf) or _is_missing(rs):
                continue
            expected = tf * rs
            diff = abs(pw - expected)
            tolerance = max(POWER_TOLERANCE_W, abs(expected) * POWER_TOLERANCE_PCT)
            if diff > tolerance:
                power_issues.append((row, pw, expected, diff))

    if power_issues:
        rows = sorted({r for r, _, _, _ in power_issues})[:5]
        report.add_check(
            "Power consistency",
            "WARN",
            count=len(power_issues),
            example_rows=rows,
            message="power_W != tether_force_N * reel_speed_mps",
        )
    else:
        report.add_check("Power consistency", "PASS", count=0)

    return report


def write_report(report: DataQualityReport, path: str | Path | None = None) -> str:
    """Write a short plain-text data-quality report."""
    lines = [
        "Data Quality Report",
        f"File: {report.file_path}",
        f"Rows: {report.n_rows}",
        f"Columns: {report.n_columns}",
        "",
    ]
    for check in report.checks:
        lines.append(f"{check.name}: {check.status} ({check.count})")
        if check.example_rows:
            lines.append(f"  Example rows: {check.example_rows[:5]}")
        if check.message:
            lines.append(f"  {check.message}")
    lines.append("")
    lines.append(f"Overall: {report.overall}")
    text = "\n".join(lines) + "\n"
    if path is not None:
        Path(path).write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m src.data_quality <path-to-run.csv>")
    report = validate_run(sys.argv[1])
    print(write_report(report))

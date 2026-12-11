"""Load and check one run of simulation data.

A run is two CSV files with the same 23 columns (true values, and the noisy
sensor version) plus a metadata text file. The contract is schema/schema_v1.md.

    python src/io.py examples/sample_run.csv

    from src.io import load_run
    df = load_run("data/run001_true.csv")
"""

import csv
from pathlib import Path

COLUMNS = [
    "time_s",
    "kite_x_m",
    "kite_y_m",
    "kite_z_m",
    "vx_mps",
    "vy_mps",
    "vz_mps",
    "roll_deg",
    "pitch_deg",
    "yaw_deg",
    "tether_force_N",
    "tether_length_m",
    "reel_speed_mps",
    "wind_speed_mps",
    "wind_dir_deg",
    "apparent_wind_speed_mps",
    "apparent_wind_dir_deg",
    "power_W",
    "phase",
    "cmd_reel_speed_mps",
    "cmd_tension_N",
    "cmd_elevation_deg",
    "cmd_figure8_size_m",
]

PHASES = ("reel_out", "transition", "reel_in")


def check_columns(path):
    """Check a run's header against schema v1 and return the header list.

    Uses only the csv module, so it works before pandas is installed.
    Raises ValueError with a readable message when the header is wrong.
    """
    path = Path(path)
    if not path.is_file():
        raise ValueError("no such file: %s" % path)

    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        try:
            header = next(reader)
        except StopIteration:
            raise ValueError("%s is empty, expected a header row" % path) from None

    header = [name.strip() for name in header]

    missing = [name for name in COLUMNS if name not in header]
    if missing:
        raise ValueError(
            "%s is missing %d required column(s): %s"
            % (path, len(missing), ", ".join(missing))
        )

    extra = [name for name in header if name not in COLUMNS]
    if extra:
        raise ValueError(
            "%s has %d column(s) that are not in schema v1: %s. "
            "Adding a column needs a new schema version and a heads-up to both teams."
            % (path, len(extra), ", ".join(extra))
        )

    if header != COLUMNS:
        for position, (expected, found) in enumerate(zip(COLUMNS, header), start=1):
            if expected != found:
                raise ValueError(
                    "%s has the right columns in the wrong order: column %d should "
                    "be %r but is %r. Keep the order from schema/schema_v1.md."
                    % (path, position, expected, found)
                )

    return header


def load_run(path):
    """Load one run into a pandas DataFrame, checking the header first."""
    check_columns(path)

    import pandas as pd

    frame = pd.read_csv(path)

    bad = sorted(
        {
            str(value)
            for value in frame["phase"].dropna().unique()
            if str(value) not in PHASES
        }
    )
    if bad:
        raise ValueError(
            "%s has unknown phase value(s): %s (allowed: %s)"
            % (path, ", ".join(bad), ", ".join(PHASES))
        )

    return frame


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: python src/io.py <path-to-run.csv>")

    checked = check_columns(sys.argv[1])
    print("OK: %s has all %d columns in schema v1 order." % (sys.argv[1], len(checked)))

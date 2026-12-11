#!/usr/bin/env python3
"""Create the starter repo for the Mars kitesail AI team.

HOW TO USE THIS FILE
--------------------
Save this file as setup_repo.py, put it in an empty folder, then run:

    python setup_repo.py

It creates the folder skeleton and the starter files, then prints the git
commands to run next. It never overwrites an existing file, so running it
twice is safe.

Standard library only, Python 3.8+.
"""

import os
from pathlib import Path

FOLDERS = ["data", "notebooks", "src", "schema", "results", "docs", "examples"]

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

HEADER = ",".join(COLUMNS)

GITIGNORE = """\
# data is never committed
data/
results/

# python
.venv/
__pycache__/
*.pyc
.ipynb_checkpoints/
"""

REQUIREMENTS = """\
numpy>=1.26
pandas>=2.1
matplotlib>=3.8
scikit-learn>=1.4
jupyter>=1.0
"""

README = """\
# Mars kitesail, AI team repo

Skeleton repo for the AI team on the Mars kitesail graduation project: a kite
that flies on Mars and generates electricity.

Our job is the data and the models around the flight, not the flight itself:

- wind estimation from the sensor data
- power prediction, the surrogate model that stands in for the simulator
- parameter optimization, dry run and advisory only

The GNC team owns the controller. We never command a flying kite. Our outputs
are estimates and recommendations they can choose to use.

## Folder map

| Path | What goes there |
| --- | --- |
| `data/` | Simulated runs, one folder per batch. Never committed. |
| `notebooks/` | Exploration and figures. Keep them runnable top to bottom. |
| `src/` | Shared code: loading, checking, models. |
| `schema/` | The data contract between the teams. |
| `results/` | Model outputs, metrics, figures. Never committed. |
| `docs/` | Meeting notes and write-ups. |
| `examples/` | A tiny valid run so the loader can be tested. |

`examples/sample_run.csv` is two rows 0.1 s apart. Position moves in a straight
line between rows while `tether_length_m` is measured along the tether, so the
distance from the origin comes out about 2 cm off the tether length. The two
numbers that must always tie out exactly are `power_W` = `tether_force_N` x
`reel_speed_mps`, and the radial part of the velocity equal to
`reel_speed_mps`.

## Set up

    python -m venv .venv
    # Windows:        .venv\\Scripts\\activate
    # macOS / Linux:  source .venv/bin/activate
    pip install -r requirements.txt

## Load a run

    from src.io import load_run
    df = load_run("data/run001_true.csv")

`load_run` checks the header against `schema/schema_v1.md` first and raises a
readable error if a column is missing, extra or out of order. To check a file
without pandas installed:

    python src/io.py examples/sample_run.csv

## The one rule

Data is never committed. `data/` and `results/` are in `.gitignore`. Runs get
shared as files or links between us, not through git. If you are about to
commit something large and binary, stop.
"""

SCHEMA = """\
# Run data schema, v1

The contract between the GNC team, who produce the runs, and the AI team, who
learn from them. Both teams work to this file. If it changes, the version
changes and both teams hear about it before any file is sent.

## Files per run

Every run produces three files with the same base name:

- `<run>_true.csv`: true values from the simulator
- `<run>_sensor.csv`: the same flight as the sensors report it, with noise
- `<run>_meta.txt`: run settings, seed, simulator version, date, kite area, kite mass

The two CSV files have the same columns in the same order. Only the values
differ.

## Header row

23 columns, exact spelling, exact order:

    time_s,kite_x_m,kite_y_m,kite_z_m,vx_mps,vy_mps,vz_mps,roll_deg,pitch_deg,yaw_deg,tether_force_N,tether_length_m,reel_speed_mps,wind_speed_mps,wind_dir_deg,apparent_wind_speed_mps,apparent_wind_dir_deg,power_W,phase,cmd_reel_speed_mps,cmd_tension_N,cmd_elevation_deg,cmd_figure8_size_m

| # | Column | Unit | Meaning |
| --- | --- | --- | --- |
| 1 | time_s | s | Time from the start of the run |
| 2 | kite_x_m | m | Kite position, east |
| 3 | kite_y_m | m | Kite position, north |
| 4 | kite_z_m | m | Kite position, up |
| 5 | vx_mps | m/s | Kite velocity, east |
| 6 | vy_mps | m/s | Kite velocity, north |
| 7 | vz_mps | m/s | Kite velocity, up |
| 8 | roll_deg | deg | Kite roll |
| 9 | pitch_deg | deg | Kite pitch |
| 10 | yaw_deg | deg | Kite yaw, compass degrees |
| 11 | tether_force_N | N | Tension in the tether |
| 12 | tether_length_m | m | Tether paid out |
| 13 | reel_speed_mps | m/s | Reel speed, positive while paying out |
| 14 | wind_speed_mps | m/s | True wind speed at the kite |
| 15 | wind_dir_deg | deg | Compass direction the wind comes from |
| 16 | apparent_wind_speed_mps | m/s | Air speed relative to the kite |
| 17 | apparent_wind_dir_deg | deg | Compass direction the apparent wind comes from |
| 18 | power_W | W | Power at the reel, force times reel speed |
| 19 | phase | text | reel_out, transition or reel_in |
| 20 | cmd_reel_speed_mps | m/s | Commanded reel speed |
| 21 | cmd_tension_N | N | Commanded tether tension |
| 22 | cmd_elevation_deg | deg | Commanded elevation angle |
| 23 | cmd_figure8_size_m | m | Commanded figure-eight size |

## Rules

1. One row per sample, at 10 Hz. `time_s` starts at 0 and steps by 0.1 s.
2. Coordinates: x east, y north, z up, in metres, origin at the ground anchor.
3. `wind_dir_deg` is the direction the wind comes from, in compass degrees
   (0 = from north, 90 = from east). `apparent_wind_dir_deg` uses the same
   convention.
4. `phase` is exactly one of `reel_out`, `transition`, `reel_in`.
5. Every run produces two CSV files with identical columns: the true values,
   and the noisy sensor version.
6. Every run produces one metadata text file with the run settings, the seed,
   the simulator version, the date, the kite area and the kite mass.
7. Missing values stay as empty cells. Columns are never dropped or reordered
   to work around a gap.
8. Any change to the columns bumps the version to v2, and both teams are told
   before a file is sent.
"""

IO_PY = '''\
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
'''

SAMPLE_CSV = HEADER + "\n" + "\n".join(
    [
        "0.00,0.0000,-173.2051,100.0000,25.000,-1.732,1.000,12.00,28.00,"
        "180.00,11264.00,200.00,2.00,8.00,0.00,25.79,75.92,22528.00,"
        "reel_out,2.00,12000.00,30.00,65.00",
        "0.10,2.5000,-173.3783,100.1000,25.000,-1.732,1.000,12.30,28.10,"
        "180.00,11877.00,200.20,2.00,8.00,0.00,25.79,75.92,23754.00,"
        "reel_out,2.00,12000.00,30.00,65.00",
    ]
) + "\n"

NOTES = """\
# Meeting notes
<!-- one entry per meeting: date, who was there, decisions, next actions -->
"""

FILES = [
    (".gitignore", GITIGNORE),
    ("README.md", README),
    ("requirements.txt", REQUIREMENTS),
    ("schema/schema_v1.md", SCHEMA),
    ("src/io.py", IO_PY),
    ("examples/sample_run.csv", SAMPLE_CSV),
    ("docs/notes.md", NOTES),
    ("notebooks/.gitkeep", ""),
]


def write_text(path, text):
    """Write text with plain \\n line endings, creating parent folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def main():
    here = Path(".")
    created = []
    kept = []

    for folder in FOLDERS:
        target = here / folder
        if target.exists():
            kept.append(folder + "/")
        else:
            target.mkdir(parents=True)
            created.append(folder + "/")

    for name, text in FILES:
        target = here / name
        if target.exists():
            kept.append(name)
        else:
            write_text(target, text)
            created.append(name)

    if created:
        print("Created in %s" % os.getcwd())
        for name in created:
            print("  + %s" % name)
    else:
        print("Nothing to create in %s, it is all there already." % os.getcwd())
    if kept:
        print("Left alone, already there:")
        for name in kept:
            print("  = %s" % name)

    print()
    print("=" * 68)
    print("Skeleton ready. Next commands, in order:")
    print("=" * 68)
    print()
    for line in [
        "git init -b main",
        "git add .",
        'git commit -m "skeleton"',
        "",
        "# create a PRIVATE repo named mars-kitesail-ai at https://github.com/new",
        "# no README, no .gitignore: this folder already has both",
        "",
        "git remote add origin <url>",
        "git push -u origin main",
        "",
        "# invite Yousef: repo Settings -> Collaborators -> Add people",
    ]:
        print("    " + line if line else "")
    print()
    print("data/ and results/ stay out of git on purpose.")
    print()


if __name__ == "__main__":
    main()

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
    # Windows:        .venv\Scripts\activate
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

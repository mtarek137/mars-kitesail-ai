# Notebooks

Numbered in the order the work was done. Each notebook builds on the one before it.

| # | Notebook | What it does | Status | Key result |
|---|----------|--------------|--------|------------|
| 01 | `01_python_runs.ipynb` | First notebook: example runs as dictionaries, printed in a loop | Done | Runs and prints 3 runs |
| 02 | `02_sample_run_analysis.ipynb` | Loads `examples/sample_run.csv`, checks it against schema_v1, verifies the power equation, summarises and plots it | Done | Schema matches, power equation exact (max diff 0.0) |
| 03 | `03_synthetic_baseline.ipynb` | Generates 6 synthetic runs, splits train/test by run, compares mean, linear, and physics-informed baselines for power prediction | Done (synthetic) | MAE 44,043 W (mean) -> 41,472 W (linear) -> 3,065 W (wind^2 x phase), R2 0.993 |

## Rules

- Synthetic results prove the pipeline works. They are not results about the real kite.
- Real conclusions wait for the real flight log or the GNC simulator.
- Data files are never committed to this repo. Notebooks, code, and documented results only.
- Every experiment gets a row in the run log with its error numbers.

## Next

- 04: clean and explore the real 2023 flight log (waiting on the file).
- 05: power-prediction baseline on real data, split by flight/cycle.
- 06: wind estimation baseline.

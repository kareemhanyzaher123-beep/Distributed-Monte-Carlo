# Debugging record — actual incident

**Symptom:** On the local Docker cluster, `python plot_metrics.py --help` and `python report.py --help` failed. The screenshot shows `FileNotFoundError: [Errno 2] No such file or directory: '--help'`.

**Evidence:** `evidence/report_error.png` shows the traceback in plot_metrics.py at the CSV open call. The original scripts take the first positional argument as a path, so `--help` was interpreted as a filename.

**Immediate fix used on the PC:**
```powershell
docker compose exec node1 python report.py results/benchmark.csv
docker compose exec node1 python plot_metrics.py results/benchmark.csv
```
**Verification:** `evidence/report_success.png` shows the new benchmark HTML and both SVG plots. This resolves the observed failure without altering numerical results.

**Permanent improvement:** The supplied replacement scripts use argparse, preserve default/positional CSV behavior, and provide `--help`. Tests in this package were run against the original authoring ZIP's serial CSV, not the user's unavailable benchmark CSV. See PATCH_TESTS.txt.

**Separate open investigation:** 6 ranks were slower than 3 for all measured sample counts. On the course cluster, repeat 3/6 rank runs under identical settings, inspect rank mapping and CPU availability, then compare with explicit binding and sufficient slots. Record actual evidence before claiming a root cause or fix.

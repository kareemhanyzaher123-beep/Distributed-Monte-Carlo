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

---

# Investigation 2 — `integral` differs in the last digits, `hits` never does

**Symptom:** in `results/benchmark.csv` the `integral` column for the same input shows tiny differences between rank counts (for 100M samples: `0.3333389023880026` for serial/1 rank, `…0257` for 2 ranks, `…025` for 3, `…024` for 6), while `hits` is identical in every row.

**Hypothesis:** `hits` is an integer count, so any partition adds up exactly. `sum(x²)` is a floating-point sum, and floating-point addition is not associative, so grouping the same chunks differently (different rank counts) changes the rounding.

**Test:** `python investigate_float.py` splits the same chunks across 1, 2, 3, 4, 6, 8, 12 ranks using the project's own kernel (`simulation.partial`) and compares to the serial run. Output on the project machine, inside the Docker cluster (10M samples, seed 42):

```
ranks hits equal  sum_x2 bit-identical  abs diff of sum  abs diff of integral
    1       True                  True        0.000e+00             0.000e+00
    2       True                 False        4.657e-10             4.657e-17
    3       True                 False        9.313e-10             9.313e-17
    4       True                 False        4.657e-10             4.657e-17
    6       True                 False        4.657e-10             4.657e-17
    8       True                 False        4.657e-10             4.657e-17
   12       True                 False        4.657e-10             4.657e-17
```

**Conclusion:** confirmed. Hits match exactly for every rank count; the integral differs by about 1e-16, which is about 4 orders of magnitude below the 1e-12 tolerance used by `benchmark.py`. This is expected floating-point behaviour, not a parallelization bug, and it is why correctness is checked exactly on integers and with a tolerance on floats.

---

# Investigation 3 — why 6 ranks are slower than 3

**Symptom (`results/benchmark.csv`, 100M samples):** 3 ranks 0.3197 s (2.46x), 6 ranks 0.4525 s (1.74x). The same pattern appears at 10M samples.

**Machine (from `investigate_scaling.py`):** 12th Gen Intel Core i5-12400F, 12 usable CPUs inside the containers, no container CPU quota (`cgroup cpu.max = max`). All 3 containers run on this one PC.

**Hypotheses and what the measurements say**

| # | Hypothesis | Test | Result |
|---|---|---|---|
| 1 | Fewer usable cores than ranks | CPU count and cgroup quota | **Refuted**: 12 usable CPUs, no quota |
| 2 | Load imbalance between ranks | slowest/fastest rank time (`--per-rank`) | **Refuted** for the unbound runs: ratio 1.00 to 1.13 |
| 3 | The launch method hurts (`--host node1,node2,node3` gives 1 slot per node, so more than 3 ranks needs `--oversubscribe`) | Same runs with `--hostfile /app/hosts` (2 slots per node, no oversubscribe needed) | **Confirmed for 4 ranks**: 0.6353 s with `--oversubscribe` vs 0.3241 s with the hostfile. It does not explain 5 and 6 ranks. |
| 4 | Core binding | `--bind-to core` vs `--bind-to none`, plus `--report-bindings` | **Confirmed harmful**: with `--bind-to core`, 3 ranks take 0.6277 s instead of 0.3146 s and the slowest/fastest ratio rises to between 1.23 and 2.25 for 3 or more ranks. `--report-bindings` shows ranks 0, 1 and 2, which run in three different containers, all bound to `core 0 [hwt 0-1]`. Each container sees all 12 CPUs and counts from core 0, so they land on the same physical core. |
| 5 | The slowdown comes from the machine, not from MPI | `investigate_contention.py`: the same kernel in k plain Python processes, no MPI | **Confirmed**: see below |

**Decisive comparison (100M samples, median of 3, `--hostfile /app/hosts --map-by node --bind-to none`, no `--oversubscribe`):**

| processes | MPI time (s) | MPI speedup | plain processes, no MPI (s) | plain speedup |
|---:|---:|---:|---:|---:|
| 1 | 0.7995 | 0.98 | 0.7973 | 1.00 |
| 2 | 0.4377 | 1.78 | 0.4364 | 1.83 |
| 3 | 0.3146 | 2.48 | 0.3205 | 2.49 |
| 4 | 0.3241 | 2.41 | 0.2975 | 2.68 |
| 5 | 0.4135 | 1.89 | 0.3638 | 2.19 |
| 6 | 0.4903 | 1.59 | 0.4882 | 1.63 |

(The MPI serial reference in that run was 0.7801 s. The speedup columns use each experiment's own 1-process baseline: 0.7801 s for MPI and 0.7973 s for the plain processes.)

**Root cause (what the evidence supports):** the plain processes show the same curve as MPI: speedup rises to 3 or 4 processes, then falls, and at 6 processes the two are almost identical (0.4882 s vs 0.4903 s). So the slowdown beyond 3 to 4 processes is not caused by MPI, by `Reduce`, by the chunk assignment or by the Docker network. It comes from the machine this runs on: more processes running the kernel at once do not get more throughput, even though 12 logical CPUs are visible. This is a property of the test environment (Docker Desktop VM on one PC), not a defect in the program. **Not established:** which hardware or VM factor is responsible (shared physical cores / hyper-threading, CPU frequency under load, memory bandwidth, or how the Docker VM maps its CPUs to the host). That would need further measurements, for example with fewer background programs running or a different Docker CPU allocation.

**What changed because of this investigation**
- Use `mpirun --hostfile /app/hosts --map-by node --bind-to none` for runs on this cluster. Do not use `--bind-to core` here, and avoid `--oversubscribe` with 1 slot per node.
- The best configuration on this machine is 3 to 4 processes, which supports the conclusion in FINAL_REPORT.md that 3 processes is the best observed point. The numbers in `results/benchmark.csv` were measured earlier with `--oversubscribe --host node1,node2,node3`; the 3-rank result (0.3197 s) is consistent with the new one (0.3146 s). Re-run the benchmark with the launcher above if you want every row measured the same way.
- The scripts and raw CSVs are in `investigate_scaling.py`, `investigate_contention.py` and `results/investigation/`.

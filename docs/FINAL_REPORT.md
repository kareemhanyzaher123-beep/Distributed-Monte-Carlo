# Distributed Monte Carlo — final report

SCx61 Project 6 | Team: Kareem Hany Zaher, Gouda Ahmed, Hatem Anwar, Ahmed Nashed, Bassam Yasser, Basem Tarek.

## Objective
Estimate π and the integral of x² over [0,1] (reference 1/3) using random samples. Compare serial computation with MPI across a local Docker cluster (three containers at first, four containers after the requirement change). Applications include numerical integration when analytic solutions are difficult.

## Method
Generate uniform (x,y) in [0,1]²; a hit satisfies x²+y² ≤ 1. π̂ = 4 hits/N. The integral estimate is the mean of x². Fixed chunks of 100,000 samples use SeedSequence([seed, chunk_id]); rank r handles chunk IDs r, r+size, etc. MPI Reduce sums hits, sample counts and integral contributions; rank 0 reports results. The final partial chunk is handled without dropping samples.

## Validation and environment
Python 3.11, NumPy, mpi4py/Open MPI, Docker Desktop Linux containers on one Windows PC. Seed 42; three repetitions per benchmark configuration; median kernel time, excluding startup/import and initial synchronization. Exact hit and sample-count equality; integral equality within 1e-12 tolerance. 22 unit tests passed on the user's PC (0.46 s); the suite now has 39 tests including real mpirun runs, all passing inside the Docker cluster (9.44 s), and all 15 benchmark rows reported Oracle PASS. Evidence screenshots accompany this report. The timings below are rounded transcriptions of the user's screenshots, not a replacement for the original results/benchmark.csv.

**Session A (earlier run on 3 containers, `results/benchmark_3node.csv`):**

| Mode | 1M (ms) | 10M (ms) | 100M (ms) |
|---|---:|---:|---:|
| Serial | 18.46 | 91.69 | 786.84 |
| MPI 1 | 19.46 | 83.94 | 739.38 |
| MPI 2 | 23.24 | 51.76 | 418.01 |
| MPI 3 | 15.83 | 41.96 | 319.72 |
| MPI 6 | 29.14 | 61.75 | 452.49 |

At 100M, MPI 3 gives 2.46× speedup, ~82% efficiency, and ~59.4% time reduction. Six processes are slower than three; resource contention and communication overhead are hypotheses, not verified causes. The best observed configuration is three processes on this machine, not a universal optimum.

## Benchmark sessions on the 4-container cluster
The cluster was later extended to four containers (`node1` to `node4`, 2 slots each) as required. Ranks were verified to run on all four hosts. Results of all sessions at 100M samples:

| Session | Cluster | Serial (s) | 2 ranks (s) | 3 ranks (s) | 4 ranks (s) | 6 ranks (s) | Best speedup | Data |
|---|---|---:|---:|---:|---:|---:|---:|---|
| A (earlier) | 3 containers | 0.787 | 0.418 | 0.320 | n/a | 0.452 | 2.46× (3 ranks) | `results/benchmark_3node.csv` |
| B | 4 containers | 0.825 | 0.511 | 0.408 | 0.370 | 0.703 | 2.23× (4 ranks) | overwritten, values noted from the console |
| C | 4 containers | 0.894 | 0.502 | 0.513 | 0.741 | 0.747 | 1.78× (2 ranks) | `results/benchmark.csv` |
| D (5 repeats) | 4 containers | 0.857 | 0.551 | 0.429 | 0.600 | n/a | 2.00× (3 ranks) | `results/benchmark_idle.csv` |

All sessions: 100M samples, seed 42, median time, every row Oracle PASS and identical hit counts. The same command gave 4 ranks 0.370 s in session B, 0.741 s in session C and 0.600 s in session D, and even the serial time varied from 0.787 s to 0.894 s (14%). Background load on the PC was not controlled during these runs (a video call and other programs were open in at least one of them), but the cause was not isolated. The reliable result is therefore a range, **about 1.2× to 2.5× speedup with the best point at 3 to 4 processes**, and the exact figure depends on the machine state at measurement time.

| Samples | Estimated π | Absolute π error |
|---|---:|---:|
| 1M | 3.141924 | 0.0003313464 |
| 10M | 3.1414072 | 0.0001854536 |
| 100M | 3.14167884 | 0.0000861864 |

At 100M, integral ≈ 0.33333890. Error generally scales as O(N^-1/2) in statistical terms; individual runs are not guaranteed to improve monotonically.

## Issues found and investigations
See DEBUGGING.md for full evidence. Three findings:
1. **Reporting CLI:** `report.py --help` treated `--help` as a CSV path. Fixed with argparse. This is a reporting issue, not an MPI defect.
2. **Integral differs in the last digits across rank counts (about 1e-16) while hits are identical.** Measured with `investigate_float.py`: floating-point addition is not associative, so regrouping chunks changes rounding. Not a bug; the benchmark tolerance is 1e-12.
3. **Six ranks slower than three.** Tests on the project machine (i5-12400F, 12 CPUs visible, no container quota): ranks were balanced (slowest/fastest 1.0 to 1.13); `--bind-to core` bound ranks from different containers to the same physical core (3 ranks 0.628 s vs 0.315 s with `--bind-to none`); `--oversubscribe` with one slot per node slowed 4 ranks (0.635 s vs 0.324 s with the hostfile). With the proper launcher, plain Python processes without MPI show the same curve as MPI (6 processes 0.4882 s, 6 ranks 0.4903 s), so the slowdown beyond 3 to 4 processes comes from the machine, not MPI. Which hardware or VM factor causes it was not isolated.

Recommended launcher on this cluster: `mpirun --hostfile /app/hosts --map-by node --bind-to none`.

## Additional verification
The test suite now also launches real `mpirun` jobs (1, 2, 3, 6 ranks; 1 to 1,000,003 samples) and requires identical hit counts and integrals within 1e-12 versus the serial program. `investigate_float.py` shows why the integral differs by about 1e-16 across rank counts while hits are identical (see DEBUGGING.md, Investigation 2).

## Remaining verification
The course cluster is mandatory in the assignment. No physical/course cluster results have been supplied; local Docker containers do not establish physical multi-machine execution. Follow COURSE_CLUSTER.md, preserve separate output files, and update the report/slides with measured results. Cloud is optional and not deployed. Add team names. Hardware of the test machine: Intel Core i5-12400F, 12 logical CPUs visible to Docker.

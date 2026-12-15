# Distributed Monte Carlo Estimation of π and ∫x² with MPI

**2.46× faster at 10⁸ samples on 3 MPI ranks (3 Docker nodes), with hit counts identical to the serial program for every rank count.**

---

## 1. Team

SCx61 Distributed Computing — Project 6 — Faculty of Computers and Information, Benha University

Members: Kareem Hany Zaher, Gouda Ahmed, Hatem Anwar, Ahmed Nashed, Bassam Yasser, Basem Tarek
(roles and contribution split: see [CONTRIBUTIONS.md](CONTRIBUTIONS.md))

---

## 2. Demo

- Demo video: *(link to be added)*
- Run it yourself: [Quick Start](#5-quick-start)

---

## 3. The Problem

Monte Carlo methods estimate quantities that are hard to compute analytically (here π and the integral of x² over [0, 1], whose exact value is 1/3). Small statistical error needs a very large number of independent random samples (N ≥ 10⁸), which is slow on one core. Samples are independent, so the work can be split across MPI processes, as long as no random stream is duplicated and the final answer does not depend on how many processes are used.

---

## 4. Architecture

```mermaid
flowchart TD
  subgraph Docker Host
    subgraph clusternet
      R0["node1: rank 0"]
      R1["node2: rank 1"]
      R2["node3: rank 2"]
    end
  end
  R1 -->|"MPI reduce (hits, sum x², count)"| R0
  R2 -->|"MPI reduce (hits, sum x², count)"| R0
  R0 --> OUT["rank 0: π, integral, timing"]
```

- **Chunks:** the samples are split into fixed chunks of 100,000. Chunk `i` uses its own random stream, `SeedSequence([seed, i])`, so the set of samples never depends on the number of processes.
- **Distribution:** rank `r` of `size` processes handles chunks `r, r + size, r + 2·size, …` (`simulation.py`).
- **Aggregation:** `MPI reduce` with `SUM` collects hits, the sum of x² and the sample count on rank 0; rank 0 reports π̂ = 4·hits/N and ∫x² ≈ mean(x²).
- **Serial baseline:** `sequential.py` runs the same kernel on one process. It is the oracle that every MPI result is compared with.
- **Cluster:** three Debian containers (`node1` to `node3`) with passwordless SSH, defined in `compose.yaml` and `hosts`.

---

## 5. Quick Start

Docker Desktop must be running.

```
docker compose build node1
docker compose up -d --no-build
docker compose exec node1 python -m pytest -q
docker compose exec node1 python sequential.py --samples 10000000 --seed 42
docker compose exec node1 mpirun --allow-run-as-root --hostfile /app/hosts --map-by node --bind-to none -np 3 python distributed.py --samples 10000000 --seed 42
docker compose stop
```

Full demo commands: [CHECKPOINT.txt](CHECKPOINT.txt). Benchmark: `docker compose exec node1 python benchmark.py --samples 1000000 10000000 100000000 --processes 1 2 3 6 --repeats 3 --seed 42`, then `python report.py results/benchmark.csv` and `python plot_metrics.py results/benchmark.csv`.

---

## 6. Results

Measured on 100,000,000 samples, seed 42, median of 3 runs, kernel time (excludes process start-up). Machine: Intel Core i5-12400F, 12 logical CPUs visible to Docker, 3 containers on one PC. Source: [results/benchmark.csv](results/benchmark.csv).

| Mode | Processes | Median time (s) | Speedup | Efficiency | Oracle |
|---|---:|---:|---:|---:|---|
| Serial | 1 | 0.7868 | 1.00× | 100% | reference |
| MPI | 1 | 0.7394 | 1.06× | 106% | PASS |
| MPI | 2 | 0.4180 | 1.88× | 94.1% | PASS |
| MPI | 3 | 0.3197 | **2.46×** | 82.0% | PASS |
| MPI | 6 | 0.4525 | 1.74× | 29.0% | PASS |

Estimated π at 100M samples: 3.14167884 (absolute error 8.6·10⁻⁵). Integral of x²: 0.33333890 (exact 1/3).

![MPI speedup](results/MPI_speedup.svg)
![Estimation error](results/Estimation_error.svg)

Speedup stops growing after 3 to 4 processes. Tests in [DEBUGGING.md](DEBUGGING.md) show this is a limit of the test machine, not of MPI (see section 8).

---

## 7. Correctness

- Hit counts are compared exactly with the serial program; the integral is compared with a 10⁻¹² tolerance.
- **39 tests:** 22 partition tests (1 to 700,003 samples, 1 to 8 ranks) and 17 end-to-end tests that launch real `mpirun` jobs with 1, 2, 3 and 6 ranks and compare to `sequential.py`. All pass inside the Docker cluster.
- Every row of the benchmark reports Oracle PASS.

---

## 8. What We Found

Full evidence and commands in [DEBUGGING.md](DEBUGGING.md).

1. **Reporting scripts:** `report.py --help` treated `--help` as a file name. Fixed with `argparse`.
2. **Integral differs by about 10⁻¹⁶ between rank counts while hits are identical.** Floating-point addition is not associative, so regrouping chunks changes rounding. Measured with `investigate_float.py`. Not a bug.
3. **Six ranks were slower than three.** Ranks were balanced (slowest/fastest 1.0 to 1.13) and 12 CPUs were available. `--bind-to core` bound ranks from different containers to the same physical core (3 ranks: 0.628 s instead of 0.315 s), and `--oversubscribe` with one slot per node slowed 4 ranks (0.635 s instead of 0.324 s). With the right launcher, plain Python processes **without MPI** show the same curve as MPI (6 processes 0.4882 s, 6 ranks 0.4903 s), so the slowdown beyond 3 to 4 processes comes from the machine. Which hardware or VM factor causes it was not isolated.

Recommended launcher on this cluster: `mpirun --hostfile /app/hosts --map-by node --bind-to none`.

---

## 9. Limitations and Next Steps

- All runs are on three containers on **one physical PC**. Speedup here comes from that PC's cores, not from separate machines.
- **Not done yet:** verification on the physical course cluster ([COURSE_CLUSTER.md](COURSE_CLUSTER.md) has the steps).
- `results/benchmark.csv` was measured with `--oversubscribe --host node1,node2,node3`; the investigation used `--hostfile`. The 3-rank results agree (0.3197 s and 0.3146 s).
- Next: run on real nodes, and find which machine factor limits scaling beyond 4 processes.

---

## 10. Tech Stack

Python 3.11, NumPy 2.2.6, mpi4py 4.1.1, Open MPI (Debian bookworm package), pytest 8.4.2, Docker and Docker Compose. A GitHub Actions workflow runs the tests (`.github/workflows/ci.yml`).

## 11. Documentation

[FINAL_REPORT.md](FINAL_REPORT.md) · [DEBUGGING.md](DEBUGGING.md) · [CONTRIBUTIONS.md](CONTRIBUTIONS.md) · [AI_LOG.md](AI_LOG.md) · [COURSE_CLUSTER.md](COURSE_CLUSTER.md) · [HTML report](results/benchmark.html)

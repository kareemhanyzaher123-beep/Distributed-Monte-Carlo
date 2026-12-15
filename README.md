


Uploading Distributed-Monte-Carlo-Demo.mp4…

# Distributed Monte Carlo Estimation of π and ∫x² with MPI

**2.46× faster at 10⁸ samples on 3 MPI ranks (4 Docker nodes), with hit counts identical to the serial program for every rank count.**

---

## 1. Team

SCx61 Distributed Computing — Project 6 — Faculty of Computers and Information, Benha University

Members: Kareem Hany Zaher, Gouda Ahmed, Hatem Anwar, Ahmed Nashed, Bassam Yasser, Basem Tarek
(roles and contribution split: see [CONTRIBUTIONS.md](CONTRIBUTIONS.md))

---

## 2. Demo

- **Demo video (46 s):** [docs/Distributed-Monte-Carlo-Demo.mp4]([docs/Distributed-Monte-Carlo-Demo.mp4](https://github.com/user-attachments/assets/1025d597-99c0-4f53-9d86-e8663c752382)) (open it on GitHub to play it). It shows the 39 tests passing, serial and 4-rank MPI giving identical hit counts, and the 100M-sample benchmark with `oracle: PASS` in every row.
  This recording was made on a Linux VM with Open MPI 4.1.6 and 2 CPU cores, **not** on the 4-container Docker cluster.
- Docker cluster recording: *(link to be added)*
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
      R3["node4: rank 3"]
    end
  end
  R1 -->|"MPI reduce (hits, sum x², count)"| R0
  R2 -->|"MPI reduce (hits, sum x², count)"| R0
  R3 -->|"MPI reduce (hits, sum x², count)"| R0
  R0 --> OUT["rank 0: π, integral, timing"]
```

- **Chunks:** the samples are split into fixed chunks of 100,000. Chunk `i` uses its own random stream, `SeedSequence([seed, i])`, so the set of samples never depends on the number of processes.
- **Distribution:** rank `r` of `size` processes handles chunks `r, r + size, r + 2·size, …` (`simulation.py`).
- **Aggregation:** `MPI reduce` with `SUM` collects hits, the sum of x² and the sample count on rank 0; rank 0 reports π̂ = 4·hits/N and ∫x² ≈ mean(x²).
- **Serial baseline:** `sequential.py` runs the same kernel on one process. It is the oracle that every MPI result is compared with.
- **Cluster:** four Debian containers (`node1` to `node4`, 2 slots each) with passwordless SSH, defined in `compose.yaml` and `hosts`.

---

## 5. Quick Start

Docker Desktop must be running.

```
docker compose build node1
docker compose up -d --no-build
docker compose exec node1 python -m pytest -q
docker compose exec node1 python sequential.py --samples 10000000 --seed 42
docker compose exec node1 mpirun --allow-run-as-root --hostfile /app/hosts --map-by node --bind-to none -np 4 python distributed.py --samples 10000000 --seed 42
docker compose stop
```

Full demo commands: [CHECKPOINT.txt](docs/CHECKPOINT.txt). Benchmark: `docker compose exec node1 python benchmark.py --samples 1000000 10000000 100000000 --processes 1 2 3 4 6 --repeats 3 --seed 42`, then `python report.py results/benchmark.csv` and `python plot_metrics.py results/benchmark.csv`.

---

## 6. Results

Cluster: **4 Docker containers** (`node1` to `node4`) on one PC (Intel Core i5-12400F, 12 logical CPUs visible to Docker). 100,000,000 samples, seed 42, median of 3 runs (5 in session D), kernel time (excludes process start-up).

Four benchmark sessions on the same PC (100M samples):

| Session | Cluster | Serial (s) | 2 ranks (s) | 3 ranks (s) | 4 ranks (s) | 6 ranks (s) | Best speedup | Data |
|---|---|---:|---:|---:|---:|---:|---:|---|
| A (earlier) | 3 containers | 0.787 | 0.418 | 0.320 | n/a | 0.452 | 2.46× (3 ranks) | `results/benchmark_3node.csv` |
| B | 4 containers | 0.825 | 0.511 | 0.408 | 0.370 | 0.703 | 2.23× (4 ranks) | overwritten, values noted from the console |
| C | 4 containers | 0.894 | 0.502 | 0.513 | 0.741 | 0.747 | 1.78× (2 ranks) | `results/benchmark.csv` |
| D (5 repeats) | 4 containers | 0.857 | 0.551 | 0.429 | 0.600 | n/a | 2.00× (3 ranks) | `results/benchmark_idle.csv` |

All sessions: 100M samples, seed 42, median time, every row Oracle PASS and identical hit counts. The same command gave 4 ranks 0.370 s in session B, 0.741 s in session C and 0.600 s in session D, and even the serial time varied from 0.787 s to 0.894 s (14%). Background load on the PC was not controlled during these runs (a video call and other programs were open in at least one of them), but the cause was not isolated. The reliable result is therefore a range, **about 1.2× to 2.5× speedup with the best point at 3 to 4 processes**, and the exact figure depends on the machine state at measurement time.

Full 4-container run (session C, 3 repeats), from [results/benchmark.csv](results/benchmark.csv):

| Mode | Processes | Median time (s) | Speedup | Efficiency | Oracle |
|---|---:|---:|---:|---:|---|
| Serial | 1 | 0.8939 | 1.00× | 100% | reference |
| MPI | 1 | 0.8400 | 1.06× | 106% | PASS |
| MPI | 2 | 0.5016 | 1.78× | 89.1% | PASS |
| MPI | 3 | 0.5130 | 1.74× | 58.1% | PASS |
| MPI | 4 | 0.7409 | 1.21× | 30.2% | PASS |
| MPI | 6 | 0.7467 | 1.20× | 20.0% | PASS |

Estimated π at 100M samples: 3.14167884 (absolute error 8.6·10⁻⁵). Integral of x²: 0.33333890 (exact 1/3). The charts below are generated from session C.

![MPI speedup](results/MPI_speedup.svg)
![Estimation error](results/Estimation_error.svg)

Speedup stops growing after 2 to 4 processes. Tests in [DEBUGGING.md](docs/DEBUGGING.md) show that plain Python processes without MPI show the same behaviour on this PC (see section 8).

---

## 7. Correctness

- Hit counts are compared exactly with the serial program; the integral is compared with a 10⁻¹² tolerance.
- **39 tests:** 22 partition tests (1 to 700,003 samples, 1 to 8 ranks) and 17 end-to-end tests that launch real `mpirun` jobs with 1, 2, 3 and 6 ranks and compare to `sequential.py`. All pass inside the Docker cluster.
- Every row of the benchmark reports Oracle PASS.

---

## 8. What We Found

Full evidence and commands in [DEBUGGING.md](docs/DEBUGGING.md).

1. **Reporting scripts:** `report.py --help` treated `--help` as a file name. Fixed with `argparse`.
2. **Integral differs by about 10⁻¹⁶ between rank counts while hits are identical.** Floating-point addition is not associative, so regrouping chunks changes rounding. Measured with `investigate_float.py`. Not a bug.
3. **Six ranks were slower than three.** Ranks were balanced (slowest/fastest 1.0 to 1.13) and 12 CPUs were available. `--bind-to core` bound ranks from different containers to the same physical core (3 ranks: 0.628 s instead of 0.315 s), and `--oversubscribe` with one slot per node slowed 4 ranks (0.635 s instead of 0.324 s). With the right launcher, plain Python processes **without MPI** show the same curve as MPI (6 processes 0.4882 s, 6 ranks 0.4903 s), so the slowdown beyond 3 to 4 processes comes from the machine. Which hardware or VM factor causes it was not isolated.

Recommended launcher on this cluster: `mpirun --hostfile /app/hosts --map-by node --bind-to none`.

---

## 9. Limitations and Next Steps

- All runs are on containers (3 in session A, 4 in sessions B to D) on **one physical PC**. Speedup here comes from that PC's cores, not from separate machines.
- **Not done yet:** verification on the physical course cluster ([COURSE_CLUSTER.md](docs/COURSE_CLUSTER.md) has the steps).
- `results/benchmark.csv` was measured in session A with `--oversubscribe --host node1,node2,node3`; the investigation used `--hostfile`. Sessions B to D use the hostfile launcher.
- Next: run on real nodes, and find which machine factor limits scaling beyond 4 processes.

---

## 10. Tech Stack

Python 3.11, NumPy 2.2.6, mpi4py 4.1.1, Open MPI (Debian bookworm package), pytest 8.4.2, Docker and Docker Compose. A GitHub Actions workflow runs the tests (`.github/workflows/ci.yml`).

## 11. Documentation

[FINAL_REPORT.md](docs/FINAL_REPORT.md) · [DEBUGGING.md](docs/DEBUGGING.md) · [CONTRIBUTIONS.md](CONTRIBUTIONS.md) · [AI_LOG.md](AI_LOG.md) · [COURSE_CLUSTER.md](docs/COURSE_CLUSTER.md) · [HTML report](results/benchmark.html)


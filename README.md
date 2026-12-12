# SCx61 — Distributed Monte Carlo Estimation of π and Integrals

Project 6. Python / NumPy / MPI (mpi4py). The same deterministic sample chunks are computed by the sequential oracle and distributed ranks. The root reduces hit counts, integral sums and sample counts. π = 4 × hits / N; integral of x² from 0 to 1 ≈ sum(x²)/N; reference = 1/3.

## Windows / Docker Desktop (Linux containers)

Open PowerShell in this folder. Ensure Docker Desktop is running and has at least 3 CPU cores, preferably 6, and enough memory. First build requires network access. Docker configuration is supplied but has NOT been runtime-verified in the authoring environment.

```powershell
docker compose build node1
docker compose up -d --no-build
docker compose ps
docker compose exec node1 ssh node2 hostname
docker compose exec node1 ssh node3 hostname
docker compose exec node1 mpiexec --hostfile /app/hosts --map-by node --bind-to none -n 3 hostname
```
The last command should list node1, node2, node3 (order can vary). If SSH fails, inspect `docker compose logs` and `docker compose exec node1 ssh -v node2 hostname`. Do not proceed until it works. All containers use the same locally built image (including a lab-only shared SSH key); no SSH port is published. Do not deploy this lab image publicly or reuse its keys on real machines.

```powershell
docker compose exec node1 python -m pytest -q
docker compose exec node1 python sequential.py --samples 10000000
docker compose exec node1 mpiexec --hostfile /app/hosts --map-by node --bind-to none -n 3 python distributed.py --samples 10000000
docker compose exec node1 python benchmark.py --samples 1000000 10000000 50000000 --processes 1 2 3 4 6 --repeats 3
docker compose exec node1 python report.py
docker compose exec node1 python plot_metrics.py
```
Open `results/benchmark.html` in a browser. CSV and HTML are saved to the host folder. Stop using `docker compose down`. Copy the entire folder to another machine and repeat these commands. No need to rewrite code. Avoid concurrent workloads while benchmarking.

## Actual course cluster (physical machines)
Docker on one PC simulates three networked nodes; it does not prove execution on three physical PCs. Follow instructor's cluster access policy. Install matching Python, NumPy, mpi4py and compatible Open MPI on all machines; mpi4py must use the installed MPI runtime. Use an identical project path on each node (or shared filesystem), authorized passwordless SSH if required, and a hostfile listing real hostnames and available slots. From project directory on the coordinator, use `mpiexec --hostfile hosts.real --map-by node --bind-to none -n 3 python distributed.py --samples 10000000`. Run benchmark with `--launcher 'mpiexec --hostfile hosts.real --map-by node --bind-to none'`. Confirm actual hostnames in JSON output. Do not use the Docker shared SSH key on physical machines.

## Design and validation
Each fixed-size chunk (100,000 points, last chunk may be smaller) uses NumPy SeedSequence([seed, chunk_id]). Rank r computes chunk IDs r, r+size, ... . This makes the sample set independent of MPI size, avoids sending massive arrays, and handles remainders. Integer hits and sample counts must match exactly; floating-point sums can differ by roundoff and are checked with 1e-12 tolerance. Both versions use the same vectorized kernel. Rank 0 prints JSON; hosts identify execution nodes. Memory usage is bounded per rank.

Timing: serial kernel + estimates; MPI kernel + reductions (maximum rank elapsed time). Excludes process launch/import and initial synchronization; report this limitation. Benchmark uses median of 3 runs by default. Speedup = T_serial/T_parallel; efficiency = speedup/P. MPI might be slower for small inputs or shared CPU resources. Test with multiple sample counts; errors are absolute errors, not percentages.

## Evidence and limitations
- `results/test_output.txt`: 22 actual passing tests on the authoring environment (NumPy 2.3.5), including simulated rank partitions, remainder and accuracy. These are NOT MPI integration tests.
- `results/local_serial.csv` and `.html`: actual sequential measurements on the authoring environment, not the course cluster.
- Neither Docker nor mpiexec was available in the authoring environment; mpi4py-mpich installation was attempted but no matching distribution was available. MPI runtime, Docker and physical cluster remain unverified. No distributed benchmark values are supplied.
- Actual project issue: record an issue you encounter during your own run, with command, output, investigation, fix, and rerun. The authoring environment dependency issue is documented, but it is not claimed as a resolved cluster bug. The tests cover potential partition issues; do not claim they were historical failures unless observed.

## Submission checklist
- [ ] Run MPI on required course cluster and record hostnames.
- [ ] Obtain matching results and measured performance for different process counts.
- [ ] Plot sample count versus error and process count versus speedup (see `plot_metrics.py`).
- [ ] Record a real encountered problem, evidence, fix and verification.
- [ ] Add team names and actual hardware/environment details.
- [ ] Optional cloud deployment (not included).

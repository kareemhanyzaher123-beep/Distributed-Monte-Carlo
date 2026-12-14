# Distributed Monte Carlo Simulation

## Project Overview

A distributed computing project for estimating Pi and
numerical integrals using the Monte Carlo method.

The project compares sequential and distributed execution
using MPI to evaluate correctness and performance.

## Technologies

- Python
- NumPy
- MPI (mpi4py)
- Docker
- Docker Compose
- Pytest

## Features

- Sequential Monte Carlo simulation.
- Distributed computation using MPI.
- Three-node local Docker cluster.
- Deterministic random sample generation.
- Correctness validation against sequential execution.
- Performance benchmarking.
- Automatic HTML reports and SVG charts.

## Performance Results

The following results were measured locally using
100 million samples and three Docker nodes.

| Metric | Result |
|---|---|
| Total Samples | 100,000,000 |
| Docker Nodes | 3 |
| Sequential Time | 0.78684 s |
| Distributed Time | 0.31972 s |
| Speedup | 2.46x |
| Parallel Efficiency | 82.03% |
| Estimated Pi | 3.14167884 |
| Unit Tests | 22/22 Passed |
| Oracle Validation | PASS |

## Performance Charts

### MPI Speedup

![MPI Speedup](results/MPI_speedup.svg)

### Estimation Error

![Estimation Error](results/Estimation_error.svg)

## How to Run

Make sure Docker Desktop is running.

### Build and Start

    docker compose build node1
    docker compose up -d --no-build
    docker compose ps

### Run Tests

    docker compose exec node1 python -m pytest -q

### Sequential Execution

    docker compose exec node1 python sequential.py --samples 10000000 --seed 42

### Distributed Execution

    docker compose exec node1 mpirun --allow-run-as-root --host node1,node2,node3 -np 3 python distributed.py --samples 10000000 --seed 42

### Stop the Cluster

    docker compose stop

## Documentation

- [Final Report](FINAL_REPORT.md)
- [Debugging and Fixes](DEBUGGING.md)
- [Benchmark Results](results/benchmark.csv)
- [HTML Report](results/benchmark.html)
- [Presentation](MonteCarlo_Presentation.pptx)
- [Checkpoint Commands](CHECKPOINT.txt)
- [Course Cluster Guide](COURSE_CLUSTER.md)

## Project Status

- [x] Sequential implementation
- [x] Distributed MPI implementation
- [x] Local Docker cluster
- [x] Unit testing
- [x] Correctness validation
- [x] Performance benchmarking
- [x] Performance visualization
- [x] Debugging and fix verification
- [x] Final report
- [x] Presentation
- [ ] Physical course cluster verification

## Limitations

The distributed experiments were successfully performed
on three Docker containers running on one physical machine.

Execution on the physical university cluster has not
yet been verified.

## Conclusion

The distributed implementation produced matching results
and achieved a measured speedup of 2.46x using three
MPI processes in the local test environment.
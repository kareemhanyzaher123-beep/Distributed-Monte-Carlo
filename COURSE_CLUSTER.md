# Course cluster run — required, not yet verified

Ask the instructor for the authorized hostnames, access method and scheduler/launcher (if any). Do not copy the Docker image's shared SSH key to real machines. On a course cluster with Open MPI and authorized SSH, ensure Python/NumPy/mpi4py and identical project paths are available on each node (or a shared filesystem). Use the actual hosts and allocated slots. If a scheduler is required, follow its launch instructions instead of SSH/hostfile.

Example Linux coordinator commands (replace hosts.real entries with real hosts and allocated slots; request at least six slots before running six ranks):
```bash
python -m pytest -q
mpiexec --hostfile hosts.real --map-by node -n 3 hostname
python sequential.py --samples 10000000 --seed 42
mpiexec --hostfile hosts.real --map-by node -n 3 python distributed.py --samples 10000000 --seed 42
mkdir -p results/course_cluster
python benchmark.py --samples 1000000 10000000 100000000 --processes 1 2 3 6 --repeats 3 --seed 42 --launcher 'mpiexec --hostfile hosts.real --map-by node' --output results/course_cluster/benchmark.csv
python report.py results/course_cluster/benchmark.csv
python plot_metrics.py results/course_cluster/benchmark.csv
```
Check the hostnames, Oracle PASS, and physical-node allocation. Save hardware details, timings, commands, and screenshots. Update FINAL_REPORT.md and presentation with those results separately from local Docker results. Do not label the existing local timings as course cluster timings.

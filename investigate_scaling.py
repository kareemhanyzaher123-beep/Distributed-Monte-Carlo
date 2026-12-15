"""Investigate why more MPI ranks can be slower (e.g. 6 ranks slower than 3).

Run it where the benchmark was run (inside the Docker cluster):
  docker compose exec node1 python investigate_scaling.py --samples 100000000 --ranks 1 2 3 4 5 6

It prints the CPU facts needed to interpret the result, then for every rank count measures
  - median wall time of the MPI kernel,
  - per-rank kernel times (max/min ratio = load imbalance),
  - the same with and without --oversubscribe (only matters when ranks > available slots/cores).
Output is also saved to results/investigation/scaling.csv. It reports numbers only; the
conclusion has to be written from what these numbers show on the machine that ran them.
"""
import argparse, csv, os, shlex, statistics, subprocess, sys
from pathlib import Path
import json


def cpu_facts():
    facts = {'os.cpu_count': os.cpu_count()}
    if hasattr(os, 'sched_getaffinity'):
        facts['usable_cpus(affinity)'] = len(os.sched_getaffinity(0))
    try:
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.startswith('model name'):
                facts['cpu_model'] = line.split(':', 1)[1].strip(); break
    except OSError:
        pass
    for path in ('/sys/fs/cgroup/cpu.max',):   # container CPU quota, if any
        try:
            facts['cgroup_cpu.max'] = Path(path).read_text().strip()
        except OSError:
            pass
    return facts


def run(cmd):
    out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
    return json.loads(out.strip().splitlines()[-1])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--samples', type=int, default=100_000_000)
    p.add_argument('--ranks', nargs='+', type=int, default=[1, 2, 3, 4, 5, 6])
    p.add_argument('--repeats', type=int, default=3)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--launcher', default='mpirun --allow-run-as-root',
                   help='base launcher; add --host/--hostfile here for the Docker cluster')
    p.add_argument('--output', default='results/investigation/scaling.csv')
    a = p.parse_args()

    print('Machine facts:'); [print(f'  {k}: {v}') for k, v in cpu_facts().items()]
    serial = statistics.median(run([sys.executable, 'sequential.py', '--samples', str(a.samples), '--seed', str(a.seed)])['seconds'] for _ in range(a.repeats))
    print(f'serial median: {serial:.4f}s\n')
    print(f'{"ranks":>5} {"oversub":>8} {"median(s)":>10} {"speedup":>8} {"eff%":>6} {"slowest/fastest rank":>21}')
    rows = []
    for k in a.ranks:
        for over in (False, True):
            cmd = shlex.split(a.launcher) + (['--oversubscribe'] if over else []) + ['-n', str(k), sys.executable, 'distributed.py', '--samples', str(a.samples), '--seed', str(a.seed), '--per-rank']
            try:
                runs = [run(cmd) for _ in range(a.repeats)]
            except subprocess.CalledProcessError:
                print(f'{k:>5} {str(over):>8}   refused by mpirun (not enough slots without --oversubscribe)'); continue
            med = statistics.median(r['seconds'] for r in runs)
            rs = runs[len(runs) // 2]['rank_seconds']
            imb = max(rs) / max(min(rs), 1e-12)
            rows.append(dict(ranks=k, oversubscribe=over, median_s=med, speedup=serial / med, efficiency_pct=100 * serial / med / k,
                             slowest_over_fastest_rank=imb, rank_seconds=';'.join(f'{t:.4f}' for t in rs)))
            print(f'{k:>5} {str(over):>8} {med:>10.4f} {serial / med:>8.2f} {100 * serial / med / k:>6.1f} {imb:>21.2f}')
    out = Path(a.output); out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f'\nsaved {out}')


if __name__ == '__main__':
    main()

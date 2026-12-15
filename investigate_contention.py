"""Is the slowdown caused by MPI, or by the machine itself?

Runs the same kernel in k plain Python processes (no MPI, no network, no Reduce), all released
together by a barrier, and reports the time of the slowest one. If this also gets slower as k
grows (ideal time = serial/k), the limit is the CPU/VM (shared cores, SMT, frequency, memory),
not MPI. Run inside one container:
  docker compose exec node1 python investigate_contention.py --samples 100000000 --procs 1 2 3 4 5 6
"""
import argparse, multiprocessing as mp, statistics, time
from simulation import partial


def worker(samples, seed, rank, size, barrier, q):
    barrier.wait()
    t = time.perf_counter()
    partial(samples, seed, rank, size)
    q.put(time.perf_counter() - t)


def run(samples, seed, k):
    barrier, q = mp.Barrier(k), mp.Queue()
    ps = [mp.Process(target=worker, args=(samples, seed, r, k, barrier, q)) for r in range(k)]
    [p.start() for p in ps]
    times = [q.get() for _ in ps]
    [p.join() for p in ps]
    return max(times), min(times)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--samples', type=int, default=100_000_000)
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--procs', nargs='+', type=int, default=[1, 2, 3, 4, 5, 6])
    ap.add_argument('--repeats', type=int, default=3)
    a = ap.parse_args()
    base = None
    print(f'{"procs":>5} {"slowest(s)":>11} {"speedup":>8} {"eff%":>6} {"ideal(s)":>9}')
    for k in a.procs:
        runs = [run(a.samples, a.seed, k) for _ in range(a.repeats)]
        t = statistics.median(r[0] for r in runs)
        base = base or t
        print(f'{k:>5} {t:>11.4f} {base / t:>8.2f} {100 * base / t / k:>6.1f} {base / k:>9.4f}')

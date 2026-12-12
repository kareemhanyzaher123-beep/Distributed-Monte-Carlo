import argparse, csv, json, math, os, shlex, statistics, subprocess, sys
from pathlib import Path

def run(cmd, n, seed):
    out = subprocess.check_output(cmd + ['--samples', str(n), '--seed', str(seed)], text=True)
    return json.loads(out.strip().splitlines()[-1])

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--samples', nargs='+', type=int, default=[1_000_000, 10_000_000, 50_000_000])
    p.add_argument('--processes', nargs='+', type=int, default=[1,2,4,6])
    p.add_argument('--repeats', type=int, default=3)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--launcher', default='mpiexec --hostfile /app/hosts --map-by node --bind-to none')
    p.add_argument('--serial-only', action='store_true')
    p.add_argument('--output', default='results/benchmark.csv')
    a = p.parse_args()
    if a.repeats < 1 or min(a.samples+a.processes) < 1: p.error('positive values required')
    rows=[]
    for n in a.samples:
        serial = [run([sys.executable,'sequential.py'], n,a.seed) for _ in range(a.repeats)]
        base = statistics.median(r['seconds'] for r in serial)
        def add(runs, mode, processes):
            r=runs[0]; t=statistics.median(x['seconds'] for x in runs)
            assert all(x['hits']==serial[0]['hits'] and x['samples']==n and math.isclose(x['integral'],serial[0]['integral'],rel_tol=1e-12,abs_tol=1e-12) for x in runs), 'Oracle mismatch'
            row=dict(samples=n, mode=mode, processes=processes, seconds=t, speedup=base/t, efficiency=base/t/processes, pi=r['pi'], integral=r['integral'], pi_error=r['pi_error'], integral_error=r['integral_error'], hits=r['hits'], hosts=';'.join(sorted(set(r.get('hosts',[])))), repeats=a.repeats, oracle='PASS')
            rows.append(row); print(row, flush=True)
        add(serial,'serial',1)
        if not a.serial_only:
            for k in a.processes:
                runs=[run(shlex.split(a.launcher)+['-n',str(k),sys.executable,'distributed.py'],n,a.seed) for _ in range(a.repeats)]
                add(runs,'mpi',k)
    path=Path(a.output); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

if __name__=='__main__': main()

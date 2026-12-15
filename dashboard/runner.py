"""Safe fixed-command adapter for the existing Monte Carlo CLI."""
import json
import math
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = threading.Lock()
MPI = ['mpirun', '--allow-run-as-root', '--hostfile', '/app/hosts', '--map-by', 'node', '--bind-to', 'none']


def execute(args, timeout=120):
    completed = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout, check=True)
    return json.loads(completed.stdout.strip().splitlines()[-1])


def compare(samples, seed, ranks):
    if not all(type(v) is int for v in (samples, seed, ranks)) or not (1 <= samples <= 100_000_000 and 0 <= seed <= 2**32-1 and 1 <= ranks <= 8):
        raise ValueError('Invalid simulation settings')
    if not LOCK.acquire(blocking=False):
        raise RuntimeError('Another simulation is running; try again when it finishes.')
    try:
        args = ['--samples', str(samples), '--seed', str(seed)]
        serial = execute([sys.executable, 'sequential.py', *args])
        parallel = execute([*MPI, '-np', str(ranks), sys.executable, 'distributed.py', *args, '--per-rank'])
        passed = (serial['samples'] == parallel['samples'] == samples and serial['hits'] == parallel['hits'] and parallel['processes'] == ranks and math.isclose(serial['integral'], parallel['integral'], rel_tol=1e-12, abs_tol=1e-12))
        return serial, parallel, passed
    finally:
        LOCK.release()


def probe():
    if not LOCK.acquire(blocking=False):
        raise RuntimeError('A simulation is running.')
    try:
        out = subprocess.run([*MPI, '-np', '4', 'hostname'], cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        return sorted(set(out.stdout.strip().splitlines()))
    finally:
        LOCK.release()

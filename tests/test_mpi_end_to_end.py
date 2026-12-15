"""End-to-end check: a real `mpirun` execution must match the serial oracle.

The unit tests in test_simulation.py only prove that the chunk partition adds up.
This test launches actual MPI processes, so it also covers mpi4py, Reduce and the
rank/size wiring in distributed.py. It is skipped when mpirun is not installed.
"""
import json, math, os, shutil, subprocess, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
MPIRUN = shutil.which('mpirun') or shutil.which('mpiexec')
pytestmark = pytest.mark.skipif(MPIRUN is None, reason='mpirun not installed')


def run_json(cmd):
    out = subprocess.check_output(cmd, text=True, cwd=ROOT, timeout=120)
    return json.loads(out.strip().splitlines()[-1])


def launcher(n):
    cmd = [MPIRUN, '--oversubscribe', '-n', str(n)]
    if hasattr(os, 'geteuid') and os.geteuid() == 0:  # Docker containers run as root
        cmd.insert(1, '--allow-run-as-root')
    return cmd + [sys.executable, 'distributed.py']


@pytest.mark.parametrize('samples', [1, 99_999, 100_001, 1_000_003])
@pytest.mark.parametrize('ranks', [1, 2, 3, 6])
def test_mpi_matches_serial(samples, ranks):
    serial = run_json([sys.executable, 'sequential.py', '--samples', str(samples), '--seed', '42'])
    mpi = run_json(launcher(ranks) + ['--samples', str(samples), '--seed', '42'])
    assert mpi['processes'] == ranks
    assert mpi['samples'] == serial['samples'] == samples
    assert mpi['hits'] == serial['hits']                      # exact, integer
    assert math.isclose(mpi['integral'], serial['integral'], rel_tol=1e-12, abs_tol=1e-12)


def test_per_rank_report_has_one_time_per_rank():
    r = run_json(launcher(3) + ['--samples', '1000000', '--seed', '42', '--per-rank'])
    assert len(r['rank_seconds']) == 3 and all(t >= 0 for t in r['rank_seconds'])

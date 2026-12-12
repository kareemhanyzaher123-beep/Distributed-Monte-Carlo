import argparse, json, socket
from mpi4py import MPI
from simulation import partial, estimates

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--samples', type=int, default=10_000_000)
    p.add_argument('--seed', type=int, default=42)
    a = p.parse_args()
    if a.samples <= 0 or a.seed < 0: p.error('positive samples and nonnegative seed required')
    comm = MPI.COMM_WORLD
    rank, size = comm.Get_rank(), comm.Get_size()
    hosts = comm.gather(socket.gethostname(), root=0)
    comm.Barrier()
    start = MPI.Wtime()
    h, s, n = partial(a.samples, a.seed, rank, size)
    hits = comm.reduce(h, op=MPI.SUM, root=0)
    sums = comm.reduce(s, op=MPI.SUM, root=0)
    count = comm.reduce(n, op=MPI.SUM, root=0)
    elapsed = comm.reduce(MPI.Wtime()-start, op=MPI.MAX, root=0)
    if rank == 0:
        result = estimates(hits, sums, count)
        result.update(seconds=elapsed, processes=size, mode='mpi', hosts=hosts)
        print(json.dumps(result), flush=True)

if __name__ == '__main__': main()

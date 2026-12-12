"""Shared deterministic Monte Carlo kernel. Each chunk has its own RNG stream."""
import numpy as np

CHUNK = 100_000

def chunk_ids(samples):
    if samples <= 0:
        raise ValueError('samples must be positive')
    return range((samples + CHUNK - 1) // CHUNK)

def partial(samples, seed, rank=0, size=1):
    hits = 0
    sums = 0.0
    count = 0
    for i in chunk_ids(samples)[rank::size]:
        n = min(CHUNK, samples - i * CHUNK)
        rng = np.random.default_rng(np.random.SeedSequence([seed, i]))
        xy = rng.random((n, 2))
        x, y = xy.T
        hits += int(np.count_nonzero(x*x + y*y <= 1))
        sums += float(np.sum(x*x, dtype=np.float64))
        count += n
    return hits, sums, count

def estimates(hits, sums, count):
    pi = 4 * hits / count
    integral = sums / count  # integral of x² over [0, 1]
    return dict(samples=count, hits=hits, pi=pi, integral=integral,
                pi_error=abs(pi-np.pi), integral_error=abs(integral-1/3))

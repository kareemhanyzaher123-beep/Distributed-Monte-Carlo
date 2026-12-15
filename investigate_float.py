"""Why does `integral` differ in the last digits between rank counts while `hits` match exactly?

hits is an integer count, so any partition gives the same sum. `integral` adds floating
point numbers, and floating point addition is not associative: changing how the chunks are
grouped changes the rounding. This script measures that difference with the project's own kernel.
"""
import argparse
from simulation import partial, estimates

ap = argparse.ArgumentParser()
ap.add_argument('--samples', type=int, default=10_000_000)
ap.add_argument('--seed', type=int, default=42)
ap.add_argument('--ranks', nargs='+', type=int, default=[1, 2, 3, 4, 6, 8, 12])
a = ap.parse_args()

ref_h, ref_s, ref_n = partial(a.samples, a.seed)
print(f'samples={a.samples:,} seed={a.seed}  serial hits={ref_h} sum_x2={ref_s!r}')
print(f'{"ranks":>5} {"hits equal":>10} {"sum_x2 bit-identical":>21} {"abs diff of sum":>16} {"abs diff of integral":>21}')
worst = 0.0
for k in a.ranks:
    parts = [partial(a.samples, a.seed, r, k) for r in range(k)]
    h = sum(p[0] for p in parts); s = 0.0
    for p in parts: s += p[1]
    d = abs(s - ref_s); worst = max(worst, d / a.samples)
    print(f'{k:>5} {str(h == ref_h):>10} {str(s == ref_s):>21} {d:>16.3e} {d / a.samples:>21.3e}')
print(f'worst integral difference: {worst:.3e} (benchmark tolerance is 1e-12)')

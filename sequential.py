import argparse, json, time
from simulation import partial, estimates

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--samples', type=int, default=10_000_000)
    p.add_argument('--seed', type=int, default=42)
    a = p.parse_args()
    if a.samples <= 0 or a.seed < 0: p.error("positive samples and nonnegative seed required")
    start = time.perf_counter()
    result = estimates(*partial(a.samples, a.seed))
    result.update(seconds=time.perf_counter()-start, processes=1, mode='serial')
    print(json.dumps(result))

if __name__ == '__main__': main()

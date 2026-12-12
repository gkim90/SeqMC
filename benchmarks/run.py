"""Measure full calls on pre-built inputs. All timings are medians in ms."""
from itertools import combinations
from random import Random
from statistics import median
from timeit import repeat
from seqmc import Graph, seq_mc2sat


def generate(n, m, seed):
    rng = Random(seed)
    g = Graph(range(n), (e for e in combinations(range(n), 2) if rng.random() < 2/n))
    return g.marginalize(range(n-m)), g.marginalize(range(m, n))


def run():
    print("case,vertices,exclusive_per_side,solutions,python_ms,cpp_ms,cpp_4_ms,speedup")
    sample = (Graph([1,2,3,5,6,8], [(1,2),(1,3),(2,3),(2,6),(3,5),(3,6),(5,6),(5,8),(6,8)]),
              Graph([1,2,4,6,7,8], [(1,2),(1,4),(1,6),(1,7),(2,4),(4,6),(4,7),(6,7),(6,8),(7,8)]))
    cases = [("sample", 8, 2, sample)]
    for n,m,seed in [(12,3,17), (16,4,29), (20,4,71), (32,3,43), (14,5,11)]:
        cases.append((f"seed{seed}", n, m, generate(n,m,seed)))
    for name,n,m,pair in cases:
        expected = seq_mc2sat(*pair, backend="python")
        times = []
        for engine, workers in (("python",1), ("cpp",1), ("cpp",4)):
            def solve():
                return seq_mc2sat(*pair, backend=engine, workers=workers)
            if solve() != expected:
                raise RuntimeError(f"Different solutions for {name}")
            count = 20 if n == 8 else (1 if n == 14 else 3)
            times.append(1000 * median(repeat(solve, number=count, repeat=5))/count)
        print(name, n, m, len(expected), *(round(t,4) for t in times),
              round(times[0]/times[1],2), sep=",", flush=True)


if __name__ == "__main__":
    run()

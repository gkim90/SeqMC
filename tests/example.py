"""Run the eight-vertex example from Markovian Combination Sample.R."""
from seqmc import Graph, seq_mc2sat

first = Graph([1, 2, 3, 5, 6, 8], [
    (1, 2), (1, 3), (2, 3), (2, 6), (3, 5), (3, 6), (5, 6), (5, 8), (6, 8)
])
second = Graph([1, 2, 4, 6, 7, 8], [
    (1, 2), (1, 4), (1, 6), (1, 7), (2, 4), (4, 6), (4, 7), (6, 7), (6, 8), (7, 8)
])

if __name__ == "__main__":
    solutions = seq_mc2sat(first, second)
    print(f"Maximal CMS count: {len(solutions)}")
    for i, g in enumerate(solutions, 1):
        print(f"CMS {i}:", sorted(g.edges))

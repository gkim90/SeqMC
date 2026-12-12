"""Sequential Markovian combination with a C++20 backend."""
from .reference import Graph, seq_mc2sat as _reference
from . import _native

__all__ = ["Graph", "seq_mc2sat"]
__version__ = "0.1.0"


def seq_mc2sat(first: Graph, second: Graph, *, backend: str = "auto",
               workers: int = 1) -> list[Graph]:
    """Return all maximal combinations. Use backend='python' for the reference."""
    if backend not in ("auto", "cpp", "python"):
        raise ValueError("backend must be auto, cpp or python")
    if type(workers) is not int or not 1 <= workers <= 64:
        raise ValueError("workers must be an integer between 1 and 64")
    nodes = first.nodes | second.nodes
    if backend == "python" or (backend == "auto" and len(nodes) > 64):
        return _reference(first, second)
    if len(nodes) > 64:
        raise ValueError("The C++ backend supports at most 64 distinct vertices")
    labels = sorted(nodes)
    ids = {v: i for i, v in enumerate(labels)}

    def pack(graph):
        mask = sum(1 << ids[x] for x in graph.nodes)
        rows = [0] * len(labels)
        for x, y in graph.edges:
            rows[ids[x]] |= 1 << ids[y]
            rows[ids[y]] |= 1 << ids[x]
        return mask, rows

    graphs = []
    for rows in _native.solve(*pack(first), *pack(second), workers):
        edges = []
        for i, row in enumerate(rows):
            row &= (1 << i) - 1
            while row:
                bit = row & -row
                edges.append((labels[bit.bit_length() - 1], labels[i]))
                row ^= bit
        graphs.append(Graph(nodes, edges))
    return sorted(graphs, key=lambda g: (-len(g.edges), sorted(g.edges)))

"""Sequential Markovian combination for finite simple undirected graphs."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from typing import Iterable

Node = int | str
Edge = tuple[Node, Node]


def _pair(x, y):
    return (x, y) if x < y else (y, x)


@dataclass(frozen=True, slots=True, init=False)
class Graph:
    """Immutable graph. Use all integer or all string labels, including isolates."""
    nodes: frozenset[Node]
    edges: frozenset[Edge]

    def __init__(self, nodes: Iterable[Node], edges: Iterable[Edge] = ()):
        v = frozenset(nodes)
        if not all(type(x) is int for x in v) and not all(type(x) is str for x in v):
            raise TypeError("Use integer labels or string labels consistently")
        e = set()
        for x, y in edges:
            if x == y or x not in v or y not in v or type(x) not in (str,int) or type(y) not in (str,int):
                raise ValueError(f"Invalid edge {x!r}, {y!r}")
            e.add(_pair(x, y))
        object.__setattr__(self, "nodes", v)
        object.__setattr__(self, "edges", frozenset(e))

    @classmethod
    def from_matrix(cls, labels, matrix):
        """Import a symmetric binary adjacency matrix in the given label order."""
        v = list(labels)
        n = len(v)
        if len(set(v)) != n or len(matrix) != n or any(len(row) != n for row in matrix):
            raise ValueError("Expected distinct labels and a matching square matrix")
        if any(matrix[i][i] != 0 for i in range(n)):
            raise ValueError("Diagonal must be zero")
        edges = []
        for i, j in combinations(range(n), 2):
            val = matrix[i][j]
            if val not in (0, 1) or val != matrix[j][i]:
                raise ValueError("Expected a symmetric binary matrix")
            if val:
                edges.append((v[i], v[j]))
        return cls(v, edges)

    def to_matrix(self, labels=None):
        v = sorted(self.nodes) if labels is None else list(labels)
        if len(v) != len(self.nodes) or set(v) != self.nodes:
            raise ValueError("Specify each vertex once")
        return [[int(_pair(x, y) in self.edges) for y in v] for x in v]

    def marginalize(self, keep: Iterable[Node]) -> Graph:
        """Complete the external neighborhood of each eliminated component."""
        keep = frozenset(keep)
        if not keep <= self.nodes:
            raise ValueError("Unknown vertex in projection")
        if keep == self.nodes:
            return self
        unseen = set(self.nodes - keep)
        adj = {x: set() for x in unseen}
        edges = set()
        for x, y in self.edges:
            if x in keep and y in keep:
                edges.add((x, y))
            if x in unseen:
                adj[x].add(y)
            if y in unseen:
                adj[y].add(x)
        while unseen:
            todo = [unseen.pop()]
            boundary = set()
            while todo:
                for y in adj[todo.pop()]:
                    if y in unseen:
                        unseen.remove(y)
                        todo.append(y)
                    elif y in keep:
                        boundary.add(y)
            edges.update(combinations(sorted(boundary), 2))
        return Graph(keep, edges)


def _maximal(graphs):
    kept = []
    for g in sorted(set(graphs), key=lambda h: (-len(h.edges), sorted(h.edges))):
        if not any(g.edges <= other.edges for other in kept):
            kept.append(g)
    return kept


def _matches(g, first, second):
    return (g.marginalize(first.nodes) == first and
            g.marginalize(second.nodes) == second)


def _removable(g, first, second):
    # Any edge missing from a smaller feasible projection can be removed
    # individually by monotonicity. Joint removals still need a final check.
    return frozenset(e for e in g.edges
                     if _matches(Graph(g.nodes, g.edges - {e}), first, second))


def _models(size, clauses):
    """Enumerate maximal true sets of a 2-CNF by implication propagation.

    Literals are signed, 1-based indices. A repeated literal is a unit clause.
    True-first traversal visits any strict superset before its subsets.
    """
    implications = {i: [] for i in range(-size, size+1) if i}
    units = []
    for a, b in clauses:
        if a == b:
            units.append(a)
        else:
            implications[-a].append(b)
            implications[-b].append(a)
    stack = [(set(), units)]
    emitted = []
    while stack:
        fixed, queue = stack.pop()
        while queue:
            lit = queue.pop()
            if -lit in fixed:
                break
            if lit not in fixed:
                fixed.add(lit)
                queue.extend(implications[lit])
        else:
            upper = frozenset(i for i in range(1, size+1) if -i not in fixed)
            if any(upper <= old for old in emitted):
                continue
            # Positive clauses hold in the upper assignment. If a negative
            # clause fails, at least one of its two variables must be false.
            for a, b in clauses:
                if a < 0 and b < 0 and -a in upper and -b in upper:
                    stack.append((fixed.copy(), [a]))
                    stack.append((fixed, [-a]))
                    break
            else:
                emitted.append(upper)
                yield upper


def _combine(left, right, optional_left, optional_right):
    """Combine two parents differing by one vertex on each side."""
    nodes = left.nodes | right.nodes
    pairs = list(combinations(sorted(nodes), 2))
    ids = {e: i for i, e in enumerate(pairs, 1)}
    clauses = []
    for g, optional in ((left, optional_left), (right, optional_right)):
        z, = nodes - g.nodes
        for x, y in combinations(sorted(g.nodes), 2):
            e = ids[x, y]
            u, v = ids[_pair(x, z)], ids[_pair(y, z)]
            # Projected edge = e OR (u AND v).
            if (x, y) not in g.edges:
                clauses.extend(((-e, -e), (-u, -v)))
            elif (x, y) not in optional:
                clauses.extend(((e, u), (e, v)))
    for edge in left.edges & right.edges:
        e = ids[edge]
        clauses.append((e, e))
    for model in _models(len(pairs), clauses):
        yield Graph(nodes, (pairs[i-1] for i in model))


def seq_mc2sat(first: Graph, second: Graph) -> list[Graph]:
    """Return all edge-maximal joint graphs, or [] for incompatible inputs."""
    if first.nodes and second.nodes and type(next(iter(first.nodes))) is not type(next(iter(second.nodes))):
        raise TypeError("Both inputs must use the same label type")
    if len(first.nodes) > len(second.nodes):
        first, second = second, first
    common = first.nodes & second.nodes
    if first.marginalize(common) != second.marginalize(common):
        return []
    if first.nodes <= second.nodes:
        return [second]

    def prefixes(g):
        extra = sorted(g.nodes - common)
        return [g.marginalize(common.union(extra[:i])) for i in range(1, len(extra)+1)]

    # Each cell stores maximal solutions for a pair of prefixes, together
    # with their individually removable edges. Only two rows are needed.
    cols = prefixes(second)
    previous = [[(g, frozenset())] for g in cols]
    for f in prefixes(first):
        row = []
        left = [(f, frozenset())]
        for h, above in zip(cols, previous):
            candidates = set()
            for (p, rp), (q, rq) in product(left, above):
                for g in _combine(p, q, rp, rq):
                    if _matches(g, f, h):
                        candidates.add(g)
            if not candidates:
                return []
            best = _maximal(candidates)
            if f == first and h == second:
                return best
            left = [(g, _removable(g, f, h)) for g in best]
            row.append(left)
        previous = row
    raise AssertionError("Expected at least one prefix pair")

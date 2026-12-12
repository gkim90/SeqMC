# SeqMC

[![DOI](https://img.shields.io/badge/DOI-10.1016%2Fj.ijar.2026.109717-blue)](https://doi.org/10.1016/j.ijar.2026.109717)
[한국어](README.ko.md)

SeqMC enumerates **all edge-maximal combinations of two undirected graphs**.
The graphs can contain different variables. Each result reproduces both inputs
when projected onto their respective vertex sets by Markovian marginalization.
An empty list means the inputs are incompatible.

This Python package implements a sequential 2-SAT approach inspired by
[Kim, Lee and Kim (2026)](https://doi.org/10.1016/j.ijar.2026.109717).
It uses a C++20 extension and includes a Python reference solver. The implementation
uses two directions of intermediate results and checks removable edges by
individual deletion. The timings here are specific to this implementation.

## Install

With CPython 3.12 on 64-bit Windows, install the wheel from
[Releases](https://github.com/gkim90/SeqMC/releases) in a virtual environment.

```sh
python -m pip install https://github.com/gkim90/SeqMC/releases/download/v0.1.0/seqmc-0.1.0-cp312-cp312-win_amd64.whl
```

To build from source, use Python 3.10+ with a C++20 compiler and CMake 3.18+.
Pip installs the Python build dependencies in an isolated environment.

```sh
git clone https://github.com/gkim90/SeqMC.git
cd SeqMC
python -m pip install .
```

## Example

```python
from seqmc import Graph, seq_mc2sat

a = Graph([1, 2, 3], [(1, 2), (2, 3)])
b = Graph.from_matrix([2, 3, 4], [[0, 1, 1], [1, 0, 0], [1, 0, 0]])

for joint in seq_mc2sat(a, b):
    print(sorted(joint.edges))
    assert joint.marginalize(a.nodes) == a
    assert joint.marginalize(b.nodes) == b
```

The example yields `[(1, 2), (1, 4), (2, 3), (2, 4)]`. See
[the eight-vertex example](tests/example.py) for a pair with two solutions.

- Use either integer labels throughout or string labels throughout. List isolated vertices explicitly.
- `Graph.from_matrix(labels, matrix)` takes a symmetric binary matrix with zero diagonal.
  Use `joint.to_matrix(labels)` to select the output order.
- `seq_mc2sat(a, b, backend="auto", workers=1)` uses native 64-bit adjacency masks
  for up to 64 distinct vertices across the two inputs. Larger unions use the Python solver.
  Specify `"cpp"` to enforce the limit or `"python"` to run the reference implementation.
- The native solver releases the GIL. Try `workers=4` for many independent parent pairs.
  Thread overhead can dominate small instances. All solutions are stored in memory,
  and the number of solutions can grow exponentially.

## Verify and benchmark

From an installed checkout, run the following commands.

```sh
python -m unittest discover -s tests -v
python tests/verify.py
python benchmarks/run.py
```

The bundled fixture compares the native output with 8,970 independently enumerated
cases. The original R implementation returned lists for 8,967 of them. Three nested
or equal vertex-set cases use the independent enumeration as the reference.
The [benchmark data](benchmarks/windows-cp312.csv) cover six fixed inputs on
Windows x64. The script checks equality before timing each backend.

## Citation

Gang-hoo Kim, Namgil Lee and Sung-Ho Kim (2026).
[A sequential approach for combining model structures of undirected graphical models](https://doi.org/10.1016/j.ijar.2026.109717).
*International Journal of Approximate Reasoning*, **196**, 109717.
See [CITATION.cff](CITATION.cff) for structured citation metadata.

## License

The package code is available under the [MIT License](LICENSE).
The [LLVM](src/seqmc/LLVM-LICENSE.txt) and [pybind11](src/seqmc/pybind11-LICENSE.txt)
notices cover their respective components.

The test workflow template is in docs/github-actions-test.yml. Automatic GitHub Actions testing is not enabled in this release.

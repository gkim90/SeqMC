# SeqMC 0.1.0

SeqMC는 두 무방향 그래프를 각각의 정점 집합으로 주변화했을 때 입력이 복원되는 모든 극대 결합 그래프를 열거한다. 간선을 더 추가할 수 없는 해를 모두 반환한다. 호환되지 않으면 빈 리스트를 반환한다.

## 설치와 실행

Windows x64 및 CPython 3.12에서는 [Releases](https://github.com/gkim90/SeqMC/releases)에서 wheel을 내려받은 폴더에서 첫 명령을 실행한다. 예제와 검증은 저장소 루트에서 실행한다. 실행 시 외부 Python 패키지가 필요하지 않다.

```powershell
python -m pip install ./seqmc-0.1.0-cp312-cp312-win_amd64.whl
python tests/example.py
```

기존 python/seqmc.py가 있는 디렉터리에서 import하면 해당 파일이 설치된 패키지보다 먼저 로드될 수 있다. 패키지 디렉터리에서 실행하고 python -c "import seqmc; print(seqmc.__file__)"로 경로를 확인한다.

```python
from seqmc import Graph, seq_mc2sat

a = Graph([1, 2, 3], [(1, 2), (2, 3)])
b = Graph.from_matrix([2, 3, 4], [[0, 1, 1], [1, 0, 0], [1, 0, 0]])
for g in seq_mc2sat(a, b):
    print(sorted(g.edges))
    print(g.to_matrix([1, 2, 3, 4]))
    assert g.marginalize(a.nodes) == a
    assert g.marginalize(b.nodes) == b
```

## API

- Graph(nodes, edges)에서 정점 이름은 양쪽 모두 정수 또는 모두 문자열이어야 한다. 정점 목록에 고립 정점도 넣는다. 행렬은 대칭 이진 행렬이며 대각선은 0이다.
- seq_mc2sat(a, b, backend="auto", workers=1)는 Graph 리스트를 반환한다. 입력의 합집합이 64정점 이하면 C++을 사용하고 초과하면 Python으로 전환한다. "cpp"는 64정점 초과 시 예외를 발생시킨다. "python"은 참조 구현을 사용한다.
- workers는 1부터 64까지이며 C++에만 적용된다. 한 단계에서 서로 다른 부모 조합을 C++ 표준 스레드로 병렬 처리한다. 작은 문제에서는 스레드 생성 비용 때문에 기본값 1이 유리할 수 있다. 네이티브 계산 중 Python GIL을 해제한다.
- 정점 수와 별개로 해와 중간 후보가 많으면 시간과 메모리가 급증한다. 결과 전체를 메모리에 저장한다. 큰 문제를 실행할 때는 작은 입력부터 확인한다.

## 구현

두 방향에서 정점을 하나씩 추가하는 Python 기준 구현의 절차를 따른다. C++은 64비트 정수 한 개로 각 정점의 이웃을 나타낸다. 주변화 과정에서 제거하는 정점의 이웃을 완전 연결한다. 두 부모의 공통 정점 사이의 간선을 교집합으로 고정한 뒤 두 비공통 정점에 닿는 간선만 2-SAT 변수로 만든다. 단위 절을 전파한 뒤 아직 충돌하는 간선 쌍을 분기한다. 현재 가능한 모든 간선을 넣어도 기존 해의 부분집합이면 탐색을 끝낸다. 두 주변 그래프가 모두 일치하는지 확인한 뒤 극대해만 보관한다. 각 간선의 개별 삭제 가능성을 다음 단계에 전달한다. 이 일반 절차에는 Rev. 1 정리 5의 특수한 후보 수 상한을 적용하지 않는다.

## 소스 빌드와 검증

Python 3.10 이상, C++20 컴파일러, CMake 3.18 이상을 사용한다. 빌드에는 scikit-build-core와 pybind11이 필요하다. Windows x64에서 LLVM-MinGW, Ninja, Python 3.12 환경으로 검증했다. 다른 운영체제나 Python 버전은 해당 환경에서 소스 빌드가 필요하다.

```powershell
python -m pip install .
python -B -m unittest discover -s tests -v
python -B tests/verify.py
python -B benchmarks/run.py
```

배포 파일을 다시 만들 때는 python -m pip install build 후 python -m build를 실행한다. tests/comparison.tsv.gz는 독립 전수 탐색과 기존 R 결과를 담은 검증 자료다. tests/verify.py는 전수 탐색 기준 8,970건과 원본 R 결과를 대조한다. 원본이 리스트 대신 행렬을 반환한 동일·포함 집합 3건은 전수 탐색 기준으로 판정한다. benchmarks/run.py는 입력 생성 시간을 제외한 전체 API 호출 시간을 5회 반복 측정하고 중앙값을 ms로 표시한다. speedup은 Python 중앙값을 C++ 단일 스레드 중앙값으로 나눈 값이다.

## 논문 인용

Gang-hoo Kim, Namgil Lee, Sung-Ho Kim (2026). [A sequential approach for combining model structures of undirected graphical models](https://doi.org/10.1016/j.ijar.2026.109717). *International Journal of Approximate Reasoning*, 196, 109717.

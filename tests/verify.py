"""Compare Python with the independent oracle and original R results."""
import csv
import gzip
from collections import Counter
from pathlib import Path
from seqmc import Graph, seq_mc2sat

DATA = Path(__file__).with_name("comparison.tsv.gz")


def labels(case):
    if case.isdigit():
        m, n, k = map(int, case)
        v = "123456789"[:m+n+k]
        return v[:m+k], v[m:]
    return {
        "K33": ("1234567", "1234568"),
        "sample": ("123568", "124678"),
        "reverse": ("124678", "123568"),
        "contained": ("123568", "1235"),
        "equal": ("123568", "123568"),
        "incompatible_equal": ("123568", "123568"),
    }[case]


def graph(nodes, code):
    return Graph(nodes, zip(code[1::2], code[2::2]))


def encode(g):
    return "-" + "".join(x+y for x, y in sorted(g.edges))


def main():
    counts = Counter()
    errors = []
    with gzip.open(DATA,"rt",encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            case = row["case"]
            v, w = labels(case)
            f, h = graph(v, row["G1"]), graph(w, row["G2"])
            result = seq_mc2sat(f, h, backend="cpp")
            key = "|".join(sorted(map(encode, result))) or "empty"
            counts[case] += 1
            if key != row["expected"]:
                errors.append((case, row["G1"], row["G2"], key, row["expected"]))
            if key == row["actual"]:
                counts["R match"] += 1
            elif row["actual"] != "ERROR non-list":
                raise AssertionError((row, key))
    total = sum(counts.values()) - counts["R match"]
    print(f"Oracle: {total-len(errors)}/{total} | R: {counts['R match']}/{total}")
    if errors or total != 8970 or counts["R match"] != 8967:
        raise AssertionError((counts, errors[:5]))


if __name__ == "__main__":
    main()

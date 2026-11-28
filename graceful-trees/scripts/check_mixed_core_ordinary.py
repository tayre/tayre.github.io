"""Construct and independently check ordinary central-extreme G(1,l) labelings.

Finite checks validate the implementation. The universal statement for l>=3
uses the written interval proof in docs/mixed-core-ordinary-center.md.
No solver, random seed, third-party package, or Lean proof is used here.
"""

import argparse
import hashlib
import json
import math
import platform
import time
from pathlib import Path


def construct(parameter_l):
    if type(parameter_l) is not int or parameter_l < 3:
        raise ValueError("The construction requires an integer l>=3")
    ell = parameter_l
    labels = [4 * ell + 11, 0]
    edges = [[0, 1]]
    branches = [
        (0, 1, [4 * ell + 10, 4 * ell + 7]),
        (0, 4, [4 * ell + 9, 8, 4 * ell + 4]),
        (
            1,
            2,
            [3, 4 * ell + 6] + list(range(9, ell + 8)) + list(range(3 * ell + 3, 4 * ell + 2)),
        ),
        (
            1,
            4 * ell + 8,
            [5, 6, 7, 4 * ell + 2, 4 * ell + 3, 4 * ell + 5] + list(range(ell + 8, 3 * ell + 3)),
        ),
    ]
    for center, support_label, leaf_labels in branches:
        support = len(labels)
        labels.append(support_label)
        edges.append([center, support])
        for label in leaf_labels:
            edges.append([support, len(labels)])
            labels.append(label)
    return {"parameter_l": ell, "input": {"n": len(labels), "edges": edges}, "labels": labels}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(record, *, zero_center=1):
    """Check the submitted graph and witness without calling the constructor."""
    ell = record["parameter_l"]
    _require(type(ell) is int and ell >= 3, "Invalid parameter")
    n = 4 * ell + 12
    _require(type(record["input"]["n"]) is int and record["input"]["n"] == n, "Wrong order")
    _require(type(zero_center) is int and zero_center in (0, 1), "Invalid zero center")
    edges = []
    for edge in record["input"]["edges"]:
        _require(isinstance(edge, list) and len(edge) == 2, "Malformed edge")
        a, b = edge
        _require(
            type(a) is int and type(b) is int and 0 <= a < n and 0 <= b < n and a != b,
            "Invalid edge endpoints",
        )
        edges.append(tuple(sorted(edge)))
    # Reconstruct the numbered graph from its branch sizes, not its formula.
    expected = {(0, 1), (0, 2), (0, 5), (1, 9), (1, 10 + 2 * ell)}
    expected.update((2, leaf) for leaf in (3, 4))
    expected.update((5, leaf) for leaf in (6, 7, 8))
    expected.update((9, leaf) for leaf in range(10, 10 + 2 * ell))
    expected.update((10 + 2 * ell, leaf) for leaf in range(11 + 2 * ell, n))
    _require(
        len(edges) == len(set(edges)) == n - 1 and set(edges) == expected, "Wrong family graph"
    )
    adjacency = [set() for _ in range(n)]
    for a, b in edges:
        adjacency[a].add(b)
        adjacency[b].add(a)
    parts = {1: 0}
    queue = [1]
    for a in queue:
        for b in adjacency[a]:
            if b not in parts:
                parts[b] = 1 - parts[a]
                queue.append(b)
            _require(parts[a] != parts[b], "Graph is not bipartite")
    _require(len(parts) == n, "Graph is disconnected")
    # A connected simple graph with n-1 edges is a tree.
    labels = record["labels"]
    _require(
        isinstance(labels, list) and len(labels) == n and all(type(x) is int for x in labels),
        "Invalid labels",
    )
    _require(sorted(labels) == list(range(n)), "Vertex labels are not the required permutation")
    differences = [abs(labels[a] - labels[b]) for a, b in edges]
    _require(
        sorted(differences) == list(range(1, n)),
        "Edge differences are not the required permutation",
    )
    _require(
        labels[zero_center] == 0 and labels[1 - zero_center] == n - 1, "Wrong central extremes"
    )
    left = [labels[v] for v in range(n) if parts[v] == 0]
    right = [labels[v] for v in range(n) if parts[v] == 1]
    alpha = max(left) < min(right) or max(right) < min(left)
    return {
        "parameter_l": ell,
        "n": n,
        "tree_valid": True,
        "graceful": True,
        "zero_center": zero_center,
        "central_edge_maximum": True,
        "alpha": alpha,
        "differences": differences,
    }


def finite_checks(seconds=10.0):
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("seconds must be finite and positive")
    started = time.monotonic()
    checks, samples = [], []
    parameters = [3, 4, 5, 6, 7, 8, 100, 1000]
    for ell in parameters:
        if time.monotonic() - started >= seconds:
            raise TimeoutError("Finite validation budget exhausted; no negative conclusion")
        record = construct(ell)
        for root in (1, 0):
            witness = (
                record
                if root == 1
                else {**record, "labels": [record["input"]["n"] - 1 - x for x in record["labels"]]}
            )
            result = verify(witness, zero_center=root)
            _require(not result["alpha"], "Expected an interleaved ordinary witness")
            result.pop("differences")
            checks.append(result)
        if ell in (3, 5):
            samples.append({**record, "verification": verify(record)})
    if time.monotonic() - started >= seconds:
        raise TimeoutError("Finite validation budget exhausted; no negative conclusion")
    return {
        "schema_version": 1,
        "claim": "For every integer l>=3, G(1,l) admits a graceful labeling with d=0 and c=4l+11; complement gives c=0.",
        "proof": "docs/mixed-core-ordinary-center.md; written interval proof, not finite extrapolation",
        "novelty_claimed": False,
        "lean_verified": False,
        "universal_proof_machine_verified": False,
        "solver_used": False,
        "seed": None,
        "parameters": parameters,
        "checks": checks,
        "samples": samples,
        "python": platform.python_version(),
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "cooperative_budget_seconds": seconds,
        "elapsed_seconds": time.monotonic() - started,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=10)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error("Refusing to overwrite existing evidence")
    result = finite_checks(args.seconds)
    if args.output is not None:
        with args.output.open("x") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
    print(
        json.dumps(
            {
                "verified_witnesses": len(result["checks"]),
                "parameters": result["parameters"],
                "lean_verified": False,
            }
        )
    )


if __name__ == "__main__":
    main()

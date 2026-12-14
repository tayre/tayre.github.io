"""Construct and independently check the G(2,l) central-extreme consequence.

For l>=2, apply three standard leaf-pair transfers to the recorded G(1,l+1)
construction. Finite checks validate transcription; the universal argument is
in docs/mixed-core-ordinary-center-two.md. No solver or Lean proof is used.
"""

import argparse
import hashlib
import importlib.util
import json
import math
import platform
import time
from pathlib import Path

SOURCE_PATH = Path(__file__).with_name("check_mixed_core_ordinary.py")
SPEC = importlib.util.spec_from_file_location("ordinary_source", SOURCE_PATH)
SOURCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SOURCE)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def construct(parameter_l):
    if type(parameter_l) is not int or parameter_l < 2:
        raise ValueError("The construction requires an integer l>=2")
    source = SOURCE.construct(parameter_l + 1)
    labels = source["labels"][:]
    q = len(labels) - 1
    edges = [edge[:] for edge in source["input"]["edges"]]
    vertex_for_label = {label: vertex for vertex, label in enumerate(labels)}
    trace = []
    for origin_label, target_label, pair in (
        (q - 3, 1, [6, q - 8]),
        (q - 3, 4, [7, q - 6]),
        (2, q - 3, [9, q - 10]),
    ):
        origin, target = vertex_for_label[origin_label], vertex_for_label[target_label]
        leaves = [vertex_for_label[label] for label in pair]
        for leaf in leaves:
            edges.remove([origin, leaf])
            edges.append([target, leaf])
        trace.append({"from": origin, "to": target, "leaves": leaves})
    return {
        "parameter_l": parameter_l,
        "input": {"n": len(labels), "edges": edges},
        "labels": labels,
        "source": source,
        "transfers": trace,
    }


def _check_graph_and_labels(graph, labels):
    """No constructor calls: check simple tree, label set and edge differences."""
    n = graph["n"]
    _require(type(n) is int and n >= 2, "Invalid order")
    edges = []
    for edge in graph["edges"]:
        _require(isinstance(edge, list) and len(edge) == 2, "Malformed edge")
        a, b = edge
        _require(
            type(a) is int and type(b) is int and 0 <= a < n and 0 <= b < n and a != b,
            "Invalid endpoints",
        )
        edges.append(tuple(sorted(edge)))
    _require(len(edges) == len(set(edges)) == n - 1, "Graph is not simple with n-1 edges")
    adjacency = [set() for _ in range(n)]
    for a, b in edges:
        adjacency[a].add(b)
        adjacency[b].add(a)
    visited = {0}
    queue = [0]
    for vertex in queue:
        for neighbor in adjacency[vertex]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    _require(len(visited) == n, "Graph is disconnected")
    # A connected simple graph with n-1 edges is a tree.
    _require(
        isinstance(labels, list) and len(labels) == n and all(type(x) is int for x in labels),
        "Invalid labels",
    )
    _require(sorted(labels) == list(range(n)), "Vertex labels are not the required permutation")
    differences = [abs(labels[a] - labels[b]) for a, b in edges]
    _require(sorted(differences) == list(range(1, n)), "Edge differences are not 1..n-1")
    return adjacency, differences


def _branch_counts(adjacency):
    """Recover the two-center four-branch shape from adjacency, not label formulas."""
    _require(1 in adjacency[0], "Missing central edge")
    counts = []
    accounted = {0, 1}
    for center in (0, 1):
        supports = adjacency[center] - {1 - center}
        _require(len(supports) == 2, "Wrong number of supports")
        side = []
        for support in supports:
            _require(support not in accounted, "Repeated support")
            accounted.add(support)
            leaves = adjacency[support] - {center}
            for leaf in leaves:
                _require(leaf not in accounted and len(adjacency[leaf]) == 1, "Invalid branch leaf")
                accounted.add(leaf)
            side.append(len(leaves))
        counts.extend(sorted(side))
    _require(len(accounted) == len(adjacency), "Vertices outside the claimed family")
    return counts


def verify(record, *, zero_center=1):
    """Independently check a final witness, ignoring its claimed construction trace."""
    ell = record["parameter_l"]
    _require(type(ell) is int and ell >= 2, "Invalid parameter")
    _require(record["input"]["n"] == 4 * ell + 16, "Wrong family order")
    _require(type(zero_center) is int and zero_center in (0, 1), "Invalid zero center")
    adjacency, differences = _check_graph_and_labels(record["input"], record["labels"])
    counts = _branch_counts(adjacency)
    _require(counts == [4, 5, 2 * ell, 2 * ell + 1], "Wrong family branch counts")
    _require(
        record["labels"][zero_center] == 0 and record["labels"][1 - zero_center] == 4 * ell + 15,
        "Wrong central extremes",
    )
    return {
        "parameter_l": ell,
        "n": len(adjacency),
        "tree_valid": True,
        "branch_leaf_counts": counts,
        "graceful": True,
        "zero_center": zero_center,
        "central_edge_maximum": True,
        "differences": differences,
    }


def verify_transfers(record):
    """Replay the submitted operations, checking hypotheses and each intermediate tree.

    This routine does not call either constructor. The source witness and final
    graph must agree with the trace; a fabricated trace is not proof evidence.
    """
    ell = record["parameter_l"]
    verify(record)
    source = record["source"]
    _require(source["parameter_l"] == ell + 1, "Wrong source parameter")
    _require(source["labels"] == record["labels"], "Transfer changed labels")
    graph = {"n": source["input"]["n"], "edges": [edge[:] for edge in source["input"]["edges"]]}
    labels = source["labels"]
    adjacency, _ = _check_graph_and_labels(graph, labels)
    _require(graph["n"] == record["input"]["n"], "Source order mismatch")
    _require(_branch_counts(adjacency) == [2, 3, 2 * ell + 2, 2 * ell + 3], "Wrong source family")
    _require(len(record["transfers"]) == 3, "Expected three transfers")
    checks = []
    for move in record["transfers"]:
        origin, target, leaves = move["from"], move["to"], move["leaves"]
        vertices = [origin, target, *leaves]
        _require(
            len(leaves) == 2
            and all(type(v) is int and 0 <= v < graph["n"] for v in vertices)
            and len(set(vertices)) == 4,
            "Invalid transfer vertices",
        )
        _require(
            all(adjacency[leaf] == {origin} for leaf in leaves), "Transfer requires pendant leaves"
        )
        _require(
            sum(labels[v] for v in leaves) == labels[origin] + labels[target], "Pair sum mismatch"
        )
        before = [abs(labels[origin] - labels[leaf]) for leaf in leaves]
        after = [abs(labels[target] - labels[leaf]) for leaf in leaves]
        _require(after == before[::-1], "Transfer did not exchange differences")
        edge_set = {tuple(sorted(edge)) for edge in graph["edges"]}
        for leaf in leaves:
            edge_set.remove(tuple(sorted((origin, leaf))))
            edge_set.add(tuple(sorted((target, leaf))))
        graph["edges"] = [list(edge) for edge in sorted(edge_set)]
        adjacency, _ = _check_graph_and_labels(graph, labels)
        checks.append(
            {
                "from_label": labels[origin],
                "to_label": labels[target],
                "leaf_labels": [labels[leaf] for leaf in leaves],
                "old_differences": before,
                "new_differences": after,
                "tree_valid": True,
                "graceful": True,
            }
        )
    _require(
        {tuple(sorted(edge)) for edge in graph["edges"]}
        == {tuple(sorted(edge)) for edge in record["input"]["edges"]},
        "Trace does not produce final graph",
    )
    return checks


def finite_checks(seconds=10.0):
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("seconds must be finite and positive")
    started = time.monotonic()
    parameters = [2, 3, 4, 5, 10, 100, 1000]
    checks, samples, transfer_checks = [], [], []
    for ell in parameters:
        if time.monotonic() - started >= seconds:
            raise TimeoutError("Finite validation budget exhausted; no negative conclusion")
        record = construct(ell)
        moves = verify_transfers(record)
        transfer_checks.append({"parameter_l": ell, "steps": moves})
        for root in (1, 0):
            witness = (
                record
                if root == 1
                else {**record, "labels": [record["input"]["n"] - 1 - x for x in record["labels"]]}
            )
            result = verify(witness, zero_center=root)
            result.pop("differences")
            checks.append(result)
        if ell in (2, 3):
            samples.append(
                {**record, "verification": verify(record), "transfer_verification": moves}
            )
    if time.monotonic() - started >= seconds:
        raise TimeoutError("Finite validation budget exhausted; no negative conclusion")
    return {
        "schema_version": 1,
        "claim": "For every integer l>=2, G(2,l) with branch counts (4,5;2l,2l+1) has a graceful labeling with c=4l+15,d=0; complementation swaps the central extremes.",
        "proof": "docs/mixed-core-ordinary-center-two.md; written deduction using standard leaf-pair transfers, not finite extrapolation",
        "classification": "Consequence of the recorded G(1,l+1) construction and a standard transfer lemma; no novelty claim",
        "novelty_claimed": False,
        "lean_verified": False,
        "universal_proof_machine_verified": False,
        "solver_used": False,
        "seed": None,
        "parameters": parameters,
        "checks": checks,
        "transfer_checks": transfer_checks,
        "samples": samples,
        "python": platform.python_version(),
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_constructor_sha256": hashlib.sha256(SOURCE_PATH.read_bytes()).hexdigest(),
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
            {"verified_witnesses": len(result["checks"]), "parameters": result["parameters"]}
        )
    )


if __name__ == "__main__":
    main()

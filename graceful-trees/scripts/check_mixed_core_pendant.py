"""Check the known-construction pendant-maximum consequence for G(1,l).

This standard-library program builds a diameter-four seed, moves two whole
components, and attaches a star. Finite checks validate transcription; the
all-parameter proof is in docs/mixed-core-pendant.md. No solver or Lean is used.
"""

import argparse
import hashlib
import json
import math
import platform
import time
from pathlib import Path


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def construct(parameter_l):
    """Return the full input, witness, source, operation and matching certificates."""
    if type(parameter_l) is not int or parameter_l < 1:
        raise ValueError("The construction requires an integer l>=1")
    ell = parameter_l
    q0 = 2 * ell + 8
    edges = [[0, 1], [0, 2], [0, 3]]
    labels = [0, 1, q0, q0 - 1]
    leaf_values = [
        [2 * ell + 6, ell + 3],
        [2, ell + 4, ell + 5],
        list(range(3, ell + 3)) + list(range(ell + 6, 2 * ell + 6)),
    ]
    leaves = {}
    for support, values in enumerate(leaf_values, 1):
        leaves[support] = list(range(len(labels), len(labels) + len(values)))
        edges.extend([support, v] for v in leaves[support])
        labels.extend(values)
    source = {"input": {"n": len(labels), "edges": [e[:] for e in edges]}, "labels": labels[:]}
    c = len(labels)
    labels.append(q0 + 1)
    edges.append([0, c])
    for support in (1, 2):
        edges.remove([0, support])
        edges.append([c, support])
    t = 2 * ell + 1
    m = len(edges)
    support_d = len(labels)
    edges.append([0, support_d])
    leaves[support_d] = list(range(support_d + 1, support_d + t + 1))
    edges.extend([support_d, v] for v in leaves[support_d])
    labels = [x + t for x in labels] + [m + t + 1] + list(range(t))
    roles = {"c": c, "d": 0, "A": 1, "B": 2, "C": 3, "D": support_d}
    return {
        "parameter_l": ell,
        "input": {"n": len(labels), "edges": edges},
        "labels": labels,
        "roles": roles,
        "source": source,
        "component_move": {"from": 0, "to": c, "roots": [1, 2]},
        "matching": [[c, 0]] + [[v, leaves[v][0]] for v in (1, 2, 3, support_d)],
        "vertex_cover": [c, 1, 2, 3, support_d],
    }


def _check_graph_and_labels(graph, labels):
    """Check the actual graph and witness without invoking a constructor."""
    n = graph["n"]
    _require(type(n) is int and n >= 2, "Invalid graph order")
    _require(isinstance(graph["edges"], list), "Invalid edge list")
    edges = []
    for edge in graph["edges"]:
        _require(isinstance(edge, list) and len(edge) == 2, "Malformed edge")
        u, v = edge
        _require(
            type(u) is int and type(v) is int and 0 <= u < n and 0 <= v < n and u != v,
            "Invalid edge endpoints",
        )
        edges.append(tuple(sorted(edge)))
    _require(len(edges) == len(set(edges)) == n - 1, "Graph must be simple with n-1 edges")
    adjacency = [set() for _ in range(n)]
    for u, v in edges:
        adjacency[u].add(v)
        adjacency[v].add(u)
    seen, queue = {0}, [0]
    for u in queue:
        for v in adjacency[u] - seen:
            seen.add(v)
            queue.append(v)
    _require(len(seen) == n, "Graph is disconnected")
    # Connectivity and n-1 distinct edges independently establish treehood.
    _require(
        isinstance(labels, list) and len(labels) == n and all(type(x) is int for x in labels),
        "Invalid vertex labels",
    )
    _require(sorted(labels) == list(range(n)), "Vertex labels are not 0..n-1 exactly once")
    differences = [abs(labels[u] - labels[v]) for u, v in edges]
    _require(
        sorted(differences) == list(range(1, n)), "Edge differences are not 1..n-1 exactly once"
    )
    return adjacency, edges


def _check_branches(adjacency, centers, branches):
    """Recover branch sizes from adjacency and account for every vertex."""
    accounted = set(centers)
    counts = []
    for center, supports in branches:
        _require(
            adjacency[center] == set(supports) | (set(centers) - {center}), "Wrong core adjacency"
        )
        for support, expected in supports.items():
            _require(support not in accounted, "Repeated branch support")
            accounted.add(support)
            leaves = adjacency[support] - {center}
            _require(len(leaves) == expected, "Wrong branch leaf counts")
            for leaf in leaves:
                _require(
                    leaf not in accounted and adjacency[leaf] == {support}, "Invalid branch leaf"
                )
                accounted.add(leaf)
            counts.append(len(leaves))
    _require(len(accounted) == len(adjacency), "Vertices outside the claimed family")
    return counts


def verify(record):
    """Check the final positive witness, family, pendant edge and matching bound."""
    ell = record["parameter_l"]
    _require(type(ell) is int and ell >= 1, "Invalid family parameter")
    n = record["input"]["n"]
    _require(n == 4 * ell + 12, "Wrong family order")
    adjacency, edges = _check_graph_and_labels(record["input"], record["labels"])
    roles = record["roles"]
    _require(set(roles) == {"c", "d", "A", "B", "C", "D"}, "Invalid role names")
    _require(
        all(type(v) is int and 0 <= v < n for v in roles.values())
        and len(set(roles.values())) == 6,
        "Invalid role vertices",
    )
    c, d, a, b, cc, dd = (roles[k] for k in ("c", "d", "A", "B", "C", "D"))
    counts = _check_branches(
        adjacency, [c, d], [(c, {a: 2, b: 3}), (d, {cc: 2 * ell, dd: 2 * ell + 1})]
    )
    labels = record["labels"]
    maximum_edge = next((u, v) for u, v in edges if abs(labels[u] - labels[v]) == n - 1)
    _require(any(len(adjacency[v]) == 1 for v in maximum_edge), "Maximum edge is not pendant")
    matching, cover = record["matching"], record["vertex_cover"]
    _require(isinstance(matching, list) and len(matching) == 5, "Invalid matching size")
    matched = set()
    for edge in matching:
        _require(isinstance(edge, list) and len(edge) == 2, "Malformed matching edge")
        _require(all(type(v) is int and 0 <= v < n for v in edge), "Invalid matching vertices")
        _require(
            tuple(sorted(edge)) in set(edges) and not matched.intersection(edge),
            "Invalid matching certificate",
        )
        matched.update(edge)
    _require(
        isinstance(cover, list)
        and len(cover) == 5
        and all(type(v) is int and 0 <= v < n for v in cover)
        and len(set(cover)) == 5,
        "Invalid vertex cover",
    )
    _require(all(u in cover or v in cover for u, v in edges), "Uncovered edge")
    # A matching and vertex cover of the same size certify the maximum matching.
    return {
        "parameter_l": ell,
        "n": n,
        "tree_valid": True,
        "branch_leaf_counts": counts,
        "graceful": True,
        "maximum_edge": list(maximum_edge),
        "pendant_maximum": True,
        "matching_number": 5,
        "matching_deficiency": n - 10,
        "non_caterpillar_lobster": True,
    }


def verify_stages(record):
    """Replay and check submitted construction evidence independently."""
    verify(record)
    ell, roles = record["parameter_l"], record["roles"]
    source = record["source"]
    graph = {"n": source["input"]["n"], "edges": [e[:] for e in source["input"]["edges"]]}
    labels = source["labels"][:]
    adjacency, _ = _check_graph_and_labels(graph, labels)
    d, a, b, cc, c, dd = (roles[k] for k in ("d", "A", "B", "C", "c", "D"))
    _require(
        graph["n"] == 2 * ell + 9 and c == graph["n"] and dd == c + 1,
        "Wrong stage vertex identities",
    )
    _check_branches(adjacency, [d], [(d, {a: 2, b: 3, cc: 2 * ell})])
    _require(labels[d] == 0, "Seed root must be zero")
    graph["edges"].append([d, c])
    labels.append(graph["n"])
    graph["n"] += 1
    adjacency, _ = _check_graph_and_labels(graph, labels)
    move = record["component_move"]
    _require(move == {"from": d, "to": c, "roots": [a, b]}, "Wrong component move")
    _require(labels[a] + labels[b] == labels[d] + labels[c], "Component root sum mismatch")
    # The source shape was checked: each moved component is one support and its
    # leaves, and cannot contain the newly appended receiving vertex c.
    before = [abs(labels[d] - labels[v]) for v in (a, b)]
    for v in (a, b):
        pair = next(e for e in graph["edges"] if set(e) == {d, v})
        graph["edges"].remove(pair)
        graph["edges"].append([c, v])
    adjacency, _ = _check_graph_and_labels(graph, labels)
    after = [abs(labels[c] - labels[v]) for v in (a, b)]
    _require(after == before[::-1], "Component move did not exchange differences")
    _check_branches(adjacency, [c, d], [(c, {a: 2, b: 3}), (d, {cc: 2 * ell})])
    t, m = 2 * ell + 1, len(graph["edges"])
    graph["edges"].append([d, dd])
    graph["edges"].extend([dd, v] for v in range(dd + 1, dd + t + 1))
    labels = [x + t for x in labels] + [m + t + 1] + list(range(t))
    graph["n"] = len(labels)
    _check_graph_and_labels(graph, labels)
    _require(labels == record["labels"], "Star attachment labels disagree")
    _require(
        {tuple(sorted(e)) for e in graph["edges"]}
        == {tuple(sorted(e)) for e in record["input"]["edges"]},
        "Construction trace disagrees with final graph",
    )
    return {
        "seed_checked": True,
        "added_vertex_checked": True,
        "component_move_checked": True,
        "star_attachment_checked": True,
        "old_attachment_differences": before,
        "new_attachment_differences": after,
        "checked_stages": 4,
    }


def finite_checks(seconds=10.0):
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("seconds must be finite and positive")
    started = time.monotonic()
    parameters = [1, 2, 3, 4, 5, 10, 100, 1000]
    checks, samples, stages = [], [], []
    for ell in parameters:
        if time.monotonic() - started >= seconds:
            raise TimeoutError("Validation budget exhausted; no negative conclusion")
        record = construct(ell)
        stage_check = verify_stages(record)
        stages.append({"parameter_l": ell, **stage_check})
        for complemented in (False, True):
            labels = record["labels"]
            if complemented:
                labels = [len(labels) - 1 - x for x in labels]
            checks.append({**verify({**record, "labels": labels}), "complemented": complemented})
        if ell in (1, 5):
            samples.append(
                {**record, "verification": verify(record), "stage_verification": stage_check}
            )
    if time.monotonic() - started >= seconds:
        raise TimeoutError("Validation budget exhausted; no negative conclusion")
    return {
        "schema_version": 1,
        "claim_id": "g1-l-ge1-pendant-maximum-known-consequence-v1",
        "claim": "For every integer l>=1, the tree with branch leaf counts (2,3;2l,2l+1) has a graceful labeling with a pendant maximum edge.",
        "classification": "Consequence of established component transfers and star amalgamation; no novelty claim",
        "proof": "docs/mixed-core-pendant.md; written all-parameter proof, not finite extrapolation",
        "novelty_claimed": False,
        "lean_verified": False,
        "universal_proof_machine_verified": False,
        "solver_used": False,
        "seed": None,
        "parameters": parameters,
        "checks": checks,
        "stages": stages,
        "samples": samples,
        "verified_final_witnesses": len(checks),
        "verified_construction_stages": sum(row["checked_stages"] for row in stages),
        "largest_order": 4 * max(parameters) + 12,
        "python_version": platform.python_version(),
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "budget_seconds": seconds,
        "elapsed_seconds": time.monotonic() - started,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        parser.error("Refusing to overwrite existing evidence")
    evidence = finite_checks(args.seconds)
    if args.output:
        with args.output.open("x") as stream:
            json.dump(evidence, stream, indent=2, sort_keys=True)
            stream.write("\n")
    print(
        json.dumps(
            {
                key: evidence[key]
                for key in (
                    "verified_final_witnesses",
                    "verified_construction_stages",
                    "largest_order",
                )
            }
        )
    )


if __name__ == "__main__":
    main()

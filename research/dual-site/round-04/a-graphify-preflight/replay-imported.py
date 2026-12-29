#!/usr/bin/env python3
"""Replay the bounded imported-edge scenarios with the installed Graphify.
This does not extract Unravel source or test a compiler. No network calls.
"""
import argparse
import dataclasses
import json
import socket
from pathlib import Path

def deny(*_args, **_kwargs):
    raise RuntimeError("NETWORK_DISABLED")

socket.socket.connect = deny
socket.socket.connect_ex = deny
socket.create_connection = deny
socket.getaddrinfo = deny

import networkx as nx
from graphify.affected import affected_nodes

def reference(edges, seed, depth):
    seen, frontier = {seed}, {seed}
    for _ in range(depth):
        frontier = {src for src, dst in edges if dst in frontier} - seen
        if not frontier:
            break
        seen.update(frontier)
    return seen - {seed}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    snap = json.loads(args.snapshot.read_text(encoding="utf-8"))
    failures = 0
    for row in snap["scenarios"]:
        edges = [tuple(edge) for edge in row["synthetic_edges"]]
        expected_edges = [tuple(edge) for edge in row["expected_edges"]]
        g = nx.MultiDiGraph()
        g.add_nodes_from({x for edge in edges + expected_edges for x in edge})
        g.add_node(row["seed"])
        for caller, callee in edges:
            g.add_edge(caller, callee, relation="calls", provenance="synthetic_imported")
        seed = row["seed"]
        actual = {x.node_id for x in affected_nodes(g, seed, relations=["calls"], depth=13)}
        shallow = {x.node_id for x in affected_nodes(g, seed, relations=["calls"], depth=2)}
        expected = reference(expected_edges, seed, 13)
        ok = (actual == reference(edges, seed, 13) ==
              {x["node_id"] for x in row["actual_depth13"]} and
              shallow == reference(edges, seed, 2) ==
              {x["node_id"] for x in row["actual_default2"]} and
              expected == set(row["expected_full_affected"]))
        failures += not ok
        print(json.dumps({"scenario": row["scenario"], "receipt_reproduced": ok,
                          "expected": len(expected), "actual": len(actual),
                          "missing": len(expected - actual), "spurious": len(actual - expected)}))
    raise SystemExit(1 if failures else 0)

if __name__ == "__main__":
    main()

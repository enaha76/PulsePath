"""
algorithms.py — Graph Algorithms for Docker Service Analysis
==============================================================
DFS-based cycle detection and Dijkstra-based critical path analysis.
"""

import heapq
from collections import defaultdict


# ═══════════════════════════════════════════════════════════════════════════
#  ALGORITHM 1 — DFS Cycle Detection (3-color)
#  Complexity: O(n + p) where n = nodes, p = edges (adjacency list)
# ═══════════════════════════════════════════════════════════════════════════

WHITE, GREY, BLACK = 0, 1, 2


def detect_cycles_dfs(graph):
    """
    Detect all cycles in a directed graph using 3-color DFS.

    The idea (from course slides p.40):
      - WHITE (0) = not yet visited
      - GREY  (1) = currently being visited (in the recursion stack)
      - BLACK (2) = fully processed

    When DFS visits a node that is GREY, a **back-edge** is found → CYCLE.

    Parameters
    ----------
    graph : networkx.DiGraph

    Returns
    -------
    list of lists  — each sub-list is a cycle (list of node names)
    """
    color = {node: WHITE for node in graph.nodes()}
    cycles = []
    rec_stack = []  # explicit recursion stack for cycle reconstruction

    def _dfs(u):
        color[u] = GREY
        rec_stack.append(u)
        for v in graph.successors(u):
            if color[v] == GREY:
                # ── Back-edge found → extract cycle from stack ──
                idx = rec_stack.index(v)
                cycle = list(rec_stack[idx:])
                cycles.append(cycle)
            elif color[v] == WHITE:
                _dfs(v)
        rec_stack.pop()
        color[u] = BLACK

    for node in graph.nodes():
        if color[node] == WHITE:
            _dfs(node)

    return cycles


def get_cycle_edges(cycles):
    """
    Convert cycle node lists into edge tuples for highlighting.

    Returns
    -------
    list of (source, target) tuples
    """
    edges = []
    for cycle in cycles:
        for i in range(len(cycle) - 1):
            edges.append((cycle[i], cycle[i + 1]))
        # Close the cycle
        edges.append((cycle[-1], cycle[0]))
    return edges


# ═══════════════════════════════════════════════════════════════════════════
#  ALGORITHM 2 — Dijkstra (Critical / Longest Path)
#  Complexity: O(p log n) with priority queue (binary heap)
# ═══════════════════════════════════════════════════════════════════════════

def find_critical_path_dijkstra(graph, source):
    """
    Find the LONGEST (slowest) path from source.

    In a Directed Acyclic Graph (DAG), the longest path can be found in O(n+p)
    by sorting nodes topologically and relaxing edges.

    Since the graph has been fixed (cycles removed), we can safely find
    the longest path.

    Parameters
    ----------
    graph : networkx.DiGraph  (must be acyclic for correct results)
    source : str  — starting node name

    Returns
    -------
    tuple (path: list[str], total_latency: float)
        path = ordered list of nodes in the critical path
        total_latency = sum of weights along the path (ms)
    """
    import networkx as nx

    # Validate DAG just to be safe (should be acyclic after fix)
    try:
        topo_order = list(nx.topological_sort(graph))
    except nx.NetworkXUnfeasible:
        # Fallback if there's still a cycle somehow
        return [], 0

    # ── Longest Path via Topological Sort Relaxation ──
    dist = {n: float("-inf") for n in graph.nodes()}
    dist[source] = 0
    prev = {n: None for n in graph.nodes()}

    # Initialize all top-level entry nodes if we want global critical path,
    # but since we are given a `source`, we only process nodes reachable from it.

    for u in topo_order:
        if dist[u] != float("-inf"):
            for v in graph.successors(u):
                w = graph[u][v].get("weight", 0)
                if dist[u] + w > dist[v]:
                    dist[v] = dist[u] + w
                    prev[v] = u

    # ── Find the farthest reachable node ──
    farthest = max(dist.keys(), key=lambda k: dist[k])

    if dist[farthest] == float("-inf"):
        return [], 0  # no paths found

    # ── Reconstruct path ──
    path = []
    node = farthest
    while node is not None:
        path.append(node)
        node = prev.get(node)
    path.reverse()

    total_latency = dist[farthest]

    return path, total_latency


def remove_cycle_edge(graph, cycle):
    """
    Remove the last edge of a cycle to break it.

    Parameters
    ----------
    graph : networkx.DiGraph
    cycle : list of node names forming. the cycle

    Returns
    -------
    tuple (source, target) — the removed edge
    """
    if len(cycle) < 2:
        return None
    src, dst = cycle[-1], cycle[0]
    if graph.has_edge(src, dst):
        graph.remove_edge(src, dst)
    return (src, dst)

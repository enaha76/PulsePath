"""Quick test for algorithms."""
import copy
from graph_builder import build_graph
from algorithms import detect_cycles_dfs, find_critical_path_dijkstra, remove_cycle_edge, get_cycle_edges

print("=" * 50)
print("TEST 1: Build Graph")
G = build_graph()
print(f"  Nodes: {list(G.nodes())}")
print(f"  n={G.number_of_nodes()}, p={G.number_of_edges()}")

print()
print("=" * 50)
print("TEST 2: DFS Cycle Detection")
cycles = detect_cycles_dfs(G)
print(f"  Cycles found: {len(cycles)}")
for i, c in enumerate(cycles):
    print(f"  Cycle {i+1}: {' -> '.join(c)} -> {c[0]}")
assert len(cycles) > 0, "Should detect the deliberate cycle"

print()
print("=" * 50)
print("TEST 3: Fix Cycles + Dijkstra")
G2 = copy.deepcopy(G)
for cycle in detect_cycles_dfs(G2):
    removed = remove_cycle_edge(G2, cycle)
    print(f"  Removed edge: {removed}")

remaining = detect_cycles_dfs(G2)
print(f"  Cycles after fix: {len(remaining)}")
assert len(remaining) == 0, "All cycles should be removed"

path, latency = find_critical_path_dijkstra(G2, "nginx")
print(f"  Critical path: {' -> '.join(path)}")
print(f"  Total latency: {latency} ms")
assert len(path) > 1, "Path should have multiple nodes"
assert latency > 0, "Latency should be positive"

print()
print("=" * 50)
print("ALL TESTS PASSED ✅")

"""
graph_builder.py — Docker Service Graph Construction
=====================================================
Reads the service topology (default or live) and builds a NetworkX DiGraph.
Nodes = Docker containers, Edges = service dependencies, Weights = latency (ms).
"""

import networkx as nx
import requests

# ---------------------------------------------------------------------------
# Service endpoints (mapped to host ports from docker-compose.yml)
# ---------------------------------------------------------------------------
SERVICES = {
    "nginx":    {"port": 5001, "host": "localhost"},
    "auth":     {"port": 5002, "host": "localhost"},
    "api":      {"port": 5003, "host": "localhost"},
    "redis":    {"port": 6379, "host": "localhost"},
    "database": {"port": 5005, "host": "localhost"},
}

# ---------------------------------------------------------------------------
# Default topology — edges (source, target, weight_ms)
# Includes a DELIBERATE CYCLE: api → auth → api
# ---------------------------------------------------------------------------
DEFAULT_TOPOLOGY = [
    ("nginx",    "auth",     10),
    ("nginx",    "api",      10),
    ("auth",     "api",      50),     # auth calls api
    ("api",      "auth",     30),     # api calls auth ← CYCLE
    ("api",      "redis",    30),
    ("api",      "database", 30),
    ("auth",     "database", 50),
]


def build_graph(topology=None):
    """
    Build a weighted directed graph from a topology list.

    Parameters
    ----------
    topology : list of (source, target, weight) tuples, optional
        Defaults to DEFAULT_TOPOLOGY which includes a deliberate cycle.

    Returns
    -------
    networkx.DiGraph
    """
    if topology is None:
        topology = DEFAULT_TOPOLOGY

    G = nx.DiGraph()

    # Add all service nodes
    for service in SERVICES:
        G.add_node(service)

    # Add weighted edges
    for src, dst, weight in topology:
        G.add_edge(src, dst, weight=weight)

    return G


def get_live_latency(service_name):
    """
    Ping a running container's /health endpoint and return measured latency.

    Returns
    -------
    dict  {"status": "healthy"|"down", "latency_ms": float}
    """
    info = SERVICES.get(service_name)
    if not info:
        return {"status": "unknown", "latency_ms": 0}

    # Redis doesn't have an HTTP health endpoint
    if service_name == "redis":
        try:
            import socket
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(2)
            start = __import__("time").time()
            s.connect((info["host"], info["port"]))
            s.sendall(b"PING\r\n")
            resp = s.recv(64)
            elapsed = (__import__("time").time() - start) * 1000
            s.close()
            if b"PONG" in resp:
                return {"status": "healthy", "latency_ms": round(elapsed, 2)}
        except Exception:
            pass
        return {"status": "down", "latency_ms": 0}

    # HTTP services
    url = f"http://{info['host']}:{info['port']}/health"
    try:
        resp = requests.get(url, timeout=3)
        if resp.status_code == 200:
            data = resp.json()
            return {"status": "healthy", "latency_ms": data.get("latency_ms", 0)}
    except Exception:
        pass
    return {"status": "down", "latency_ms": 0}


def build_live_graph():
    """
    Build a graph using real measured latencies from running containers.
    Falls back to default weights for services that are down.

    Returns
    -------
    tuple (networkx.DiGraph, dict of service_name → status_info)
    """
    statuses = {}
    for name in SERVICES:
        statuses[name] = get_live_latency(name)

    # Use default topology structure but replace weights with live data
    topology = []
    for src, dst, default_weight in DEFAULT_TOPOLOGY:
        live = statuses.get(src, {})
        weight = live.get("latency_ms", default_weight) if live.get("status") == "healthy" else default_weight
        topology.append((src, dst, weight))

    G = build_graph(topology)
    return G, statuses

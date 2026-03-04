"""
app.py — Docker Service Graph Analyzer Dashboard
==================================================
Interactive Streamlit dashboard with Pyvis visualization.
DFS cycle detection + Dijkstra critical path analysis on live Docker services.
"""

import streamlit as st
import streamlit.components.v1 as components
import copy
from pyvis.network import Network
from graph_builder import build_graph, build_live_graph, SERVICES, DEFAULT_TOPOLOGY
from algorithms import detect_cycles_dfs, get_cycle_edges, find_critical_path_dijkstra, remove_cycle_edge

# ═══════════════════════════════════════════════════════════════════════════
#  Page Config
# ═══════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Docker Service Graph Analyzer",
    page_icon="🐳",
    layout="wide",
)

# ═══════════════════════════════════════════════════════════════════════════
#  Custom CSS
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
    }
    .status-healthy {
        color: #00c853;
        font-weight: bold;
    }
    .status-down {
        color: #ff1744;
        font-weight: bold;
    }
    .metric-card {
        background: linear-gradient(135deg, #1e1e2e, #2d2d44);
        border-radius: 12px;
        padding: 1.2rem;
        margin: 0.5rem 0;
        border: 1px solid #3d3d5c;
    }
    .complexity-box {
        background: #1a1a2e;
        border-left: 4px solid #00b4d8;
        padding: 1rem;
        border-radius: 0 8px 8px 0;
        margin: 0.5rem 0;
        font-family: monospace;
    }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
#  Session State Init
# ═══════════════════════════════════════════════════════════════════════════
if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "statuses" not in st.session_state:
    st.session_state.statuses = {s: {"status": "unknown", "latency_ms": 0} for s in SERVICES}
if "cycles" not in st.session_state:
    st.session_state.cycles = []
if "cycle_edges" not in st.session_state:
    st.session_state.cycle_edges = []
if "critical_path" not in st.session_state:
    st.session_state.critical_path = []
if "critical_latency" not in st.session_state:
    st.session_state.critical_latency = 0
if "mode" not in st.session_state:
    st.session_state.mode = "default"  # "default", "cycles", "fixed", "critical"


# ═══════════════════════════════════════════════════════════════════════════
#  Visualization
# ═══════════════════════════════════════════════════════════════════════════

NODE_COLORS = {
    "nginx":    "#00b4d8",
    "auth":     "#e63946",
    "api":      "#f4a261",
    "redis":    "#2a9d8f",
    "database": "#e9c46a",
}

NODE_ICONS = {
    "nginx":    "🌐",
    "auth":     "🔐",
    "api":      "⚡",
    "redis":    "💾",
    "database": "🗄️",
}


def render_graph(graph, cycle_edges=None, critical_path=None):
    """Render the graph using Pyvis and return the HTML."""
    net = Network(
        height="520px",
        width="100%",
        directed=True,
        bgcolor="#0e1117",
        font_color="#ffffff",
    )
    net.barnes_hut(
        gravity=-3000,
        central_gravity=0.3,
        spring_length=200,
        spring_strength=0.05,
    )

    # Critical path edges for lookup
    cp_edges = set()
    if critical_path and len(critical_path) > 1:
        for i in range(len(critical_path) - 1):
            cp_edges.add((critical_path[i], critical_path[i + 1]))

    # Cycle edges for lookup
    ce_set = set(cycle_edges) if cycle_edges else set()

    # ── Add nodes ──
    for node in graph.nodes():
        status = st.session_state.statuses.get(node, {})
        is_down = status.get("status") == "down"
        icon = NODE_ICONS.get(node, "📦")
        color = "#555555" if is_down else NODE_COLORS.get(node, "#888888")

        in_critical = critical_path and node in critical_path
        if in_critical:
            border_color = "#ff6b00"
            border_width = 4
        else:
            border_color = color
            border_width = 2

        label = f"{icon} {node}"
        title = f"<b>{node.upper()}</b><br>"
        if status.get("status") == "healthy":
            title += f"Status: ✅ Healthy<br>Latency: {status.get('latency_ms', '?')} ms"
        elif is_down:
            title += "Status: ❌ Down"
        else:
            title += "Status: ❓ Unknown"

        net.add_node(
            node,
            label=label,
            color={"background": color, "border": border_color},
            borderWidth=border_width,
            size=35,
            title=title,
            font={"size": 16, "face": "monospace"},
        )

    # ── Add edges ──
    for src, dst, data in graph.edges(data=True):
        weight = data.get("weight", 0)

        if (src, dst) in ce_set:
            edge_color = "#ff1744"
            edge_width = 4
            dashes = True
            label = f"🔴 {weight}ms"
        elif (src, dst) in cp_edges:
            edge_color = "#ff6b00"
            edge_width = 4
            dashes = False
            label = f"🟠 {weight}ms"
        else:
            edge_color = "#555555"
            edge_width = 2
            dashes = False
            label = f"{weight}ms"

        net.add_edge(
            src, dst,
            label=label,
            color=edge_color,
            width=edge_width,
            dashes=dashes,
            arrows={"to": {"enabled": True, "scaleFactor": 1.2}},
            font={"size": 12, "color": "#aaaaaa", "align": "top"},
        )

    # Generate HTML
    html = net.generate_html()
    # Fix Pyvis iframe issue in Streamlit
    html = html.replace("'", '"')
    return html


# ═══════════════════════════════════════════════════════════════════════════
#  Header
# ═══════════════════════════════════════════════════════════════════════════

st.markdown("# 🐳 Docker Service Graph Analyzer")
st.markdown("*Dependency & Latency Analysis using Graph Theory*")
st.markdown("---")

# ═══════════════════════════════════════════════════════════════════════════
#  Sidebar — Container Status
# ═══════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## 📡 Container Status")

    if st.button("🔄 Refresh Live Data", use_container_width=True):
        with st.spinner("Pinging containers..."):
            g, statuses = build_live_graph()
            st.session_state.graph = g
            st.session_state.statuses = statuses
            st.session_state.mode = "default"
            st.session_state.cycles = []
            st.session_state.cycle_edges = []
            st.session_state.critical_path = []
            st.session_state.critical_latency = 0

    st.markdown("---")

    for service, info in st.session_state.statuses.items():
        icon = NODE_ICONS.get(service, "📦")
        status = info.get("status", "unknown")
        latency = info.get("latency_ms", "?")
        if status == "healthy":
            st.markdown(f"{icon} **{service}** — 🟢 `{latency}ms`")
        elif status == "down":
            st.markdown(f"{icon} **{service}** — 🔴 Down")
        else:
            st.markdown(f"{icon} **{service}** — ⚪ Unknown")

    st.markdown("---")
    st.markdown("## 📊 Graph Info")
    G = st.session_state.graph
    st.markdown(f"**Nodes (n):** {G.number_of_nodes()}")
    st.markdown(f"**Edges (p):** {G.number_of_edges()}")
    st.markdown(f"**Directed:** Yes")

    st.markdown("---")
    st.markdown("## 📐 Modeling")
    st.markdown("""
    ```
    G = (S, A)
    S = {containers}
    A = {dependencies}
    W: A → ℝ⁺ (latency)
    ```
    """)

# ═══════════════════════════════════════════════════════════════════════════
#  Main Area — Algorithm Controls + Graph
# ═══════════════════════════════════════════════════════════════════════════

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🔍 Check Cycles (DFS)", use_container_width=True, type="primary"):
        G = st.session_state.graph
        cycles = detect_cycles_dfs(G)
        st.session_state.cycles = cycles
        st.session_state.cycle_edges = get_cycle_edges(cycles)
        st.session_state.mode = "cycles"
        st.session_state.critical_path = []
        st.session_state.critical_latency = 0

with col2:
    if st.button("🔧 Fix & Analyze", use_container_width=True):
        G = st.session_state.graph
        cycles = detect_cycles_dfs(G)
        for cycle in cycles:
            remove_cycle_edge(G, cycle)
        st.session_state.graph = G
        st.session_state.cycles = []
        st.session_state.cycle_edges = []
        st.session_state.mode = "fixed"
        st.session_state.critical_path = []
        st.session_state.critical_latency = 0

with col3:
    if st.button("⚡ Find Slow Path (Dijkstra)", use_container_width=True, type="secondary"):
        G = st.session_state.graph
        # Make sure no cycles
        cycles = detect_cycles_dfs(G)
        if cycles:
            st.session_state.mode = "cycles"
            st.session_state.cycles = cycles
            st.session_state.cycle_edges = get_cycle_edges(cycles)
        else:
            path, latency = find_critical_path_dijkstra(G, "nginx")
            st.session_state.critical_path = path
            st.session_state.critical_latency = latency
            st.session_state.mode = "critical"
            st.session_state.cycles = []
            st.session_state.cycle_edges = []

# ── Status Messages ──
mode = st.session_state.mode

if mode == "cycles":
    n_cycles = len(st.session_state.cycles)
    if n_cycles > 0:
        st.error(f"🔴 **{n_cycles} cycle(s) detected!** Circular dependencies found in the architecture.")
        for i, cycle in enumerate(st.session_state.cycles):
            st.markdown(f"  **Cycle {i+1}:** `{'` → `'.join(cycle)}` → `{cycle[0]}`")
    else:
        st.success("✅ **No cycles detected.** The architecture is safe.")

elif mode == "fixed":
    st.success("✅ **Cycles removed!** The graph has been fixed. You can now run Dijkstra.")

elif mode == "critical":
    path = st.session_state.critical_path
    latency = st.session_state.critical_latency
    st.warning(f"🟠 **Critical Path Found!** Total latency: **{latency:.1f} ms**")
    st.markdown(f"  **Path:** `{'` → `'.join(path)}`")

# ── Render Graph ──
st.markdown("---")
html = render_graph(
    st.session_state.graph,
    cycle_edges=st.session_state.cycle_edges if mode == "cycles" else None,
    critical_path=st.session_state.critical_path if mode == "critical" else None,
)
components.html(html, height=540, scrolling=False)

# ═══════════════════════════════════════════════════════════════════════════
#  Algorithm Details (Expandable)
# ═══════════════════════════════════════════════════════════════════════════

st.markdown("---")
st.markdown("## 📚 Algorithm Details")

col_a, col_b = st.columns(2)

with col_a:
    with st.expander("🔍 DFS Cycle Detection — O(n + p)", expanded=False):
        st.markdown("""
        ### 3-Color DFS Algorithm

        The algorithm assigns one of three colors to each node:

        | Color | Meaning |
        |-------|---------|
        | ⬜ WHITE | Not yet visited |
        | 🔲 GREY  | Currently in recursion stack |
        | ⬛ BLACK | Fully processed |

        **Cycle Detection Rule:**
        > When DFS encounters a node that is **GREY**, a back-edge exists → **cycle detected**.

        **Complexity:**
        - **Time:** O(n + p) — each node and edge visited once
        - **Space:** O(n) — color array + recursion stack
        - Uses **adjacency list** representation (NetworkX DiGraph)

        ```python
        def dfs(u):
            color[u] = GREY
            for v in adj[u]:
                if color[v] == GREY:  # ← back-edge!
                    cycle_found()
                elif color[v] == WHITE:
                    dfs(v)
            color[u] = BLACK
        ```
        """)

with col_b:
    with st.expander("⚡ Dijkstra Critical Path — O(p log n)", expanded=False):
        st.markdown("""
        ### Modified Dijkstra for Longest Path

        Standard Dijkstra finds the **shortest** path. We negate all weights
        to find the **longest** (slowest) path — the critical latency chain.

        **Strategy:**
        1. Negate all edge weights: `w' = -w`
        2. Run standard Dijkstra with min-heap
        3. Negate distances back to get actual latency

        **Complexity:**
        - **Time:** O(p log n) — using binary heap priority queue
        - **Space:** O(n + p) — distance array + adjacency list

        **Result:** The path with maximum total latency = the bottleneck
        that engineers should optimize first.

        ```python
        # Priority queue with negated weights
        heappush(heap, (-weight, node))
        # Farthest node = most negative distance
        critical = min(dist, key=dist.get)
        ```
        """)

# ═══════════════════════════════════════════════════════════════════════════
#  Footer
# ═══════════════════════════════════════════════════════════════════════════

st.markdown("---")
st.markdown(
    "<p style='text-align: center; color: #666;'>"
    "Docker Service Graph Analyzer — Graph Theory Project "
    "| DFS O(n+p) | Dijkstra O(p log n) | NetworkX + Pyvis + Streamlit"
    "</p>",
    unsafe_allow_html=True,
)

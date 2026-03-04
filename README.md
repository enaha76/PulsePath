# 🐳 Docker Service Graph Analyzer

*Dependency & Latency Analysis using Graph Theory*

An interactive Streamlit dashboard built with **Python**, **NetworkX**, and **Pyvis** to visualize and analyze live Docker service topologies. It automatically builds a directed graph of your running containers, measures real-time latency, and applies graph algorithms to diagnose architectural bottlenecks and flaws.

## 🚀 Features

*   **Live Service Monitoring:** Automatically pings running Docker containers (Nginx, Auth, API, Database, Redis) to retrieve health statuses and live latency metrics.
*   **Interactive Visualization:** Renders the service dependency graph interactively in the browser using Pyvis.
*   **🔍 Cycle Detection (DFS):** Uses a 3-Color Depth-First Search algorithm `O(n + p)` to identify circular dependencies in your microservices architecture.
*   **⚡ Critical Path Analysis (Dijkstra):** Uses a modified Dijkstra algorithm `O(p log n)` to find the longest path (maximum total latency), pinpointing the exact chain of services acting as the primary performance bottleneck.
*   **Fix & Analyze Workflow:** Detect cycles, remove problematic edges (like `API -> Auth`), and subsequently analyze the clean graph for latency bottlenecks.

## 🛠️ Technology Stack

*   **Frontend/Dashboard:** Streamlit, Streamlit Components
*   **Graph Theory / Algorithms:** NetworkX
*   **Visualization:** Pyvis
*   **Infrastructure:** Docker, Docker Compose
*   **Backend Services:** Python (Flask), Redis

## 📋 Prerequisites

*   [Docker](https://docs.docker.com/get-docker/) & [Docker Compose](https://docs.docker.com/compose/install/)
*   Python 3.8+

## ⚙️ Getting Started

1. **Start the Docker Services**
   Bring up the live services network (nginx, api, auth, database, redis):
   ```bash
   docker-compose up -d --build
   ```

2. **Set up the Python Environment**
   Create a virtual environment and install the required dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Run the Analyzer Dashboard**
   Launch the Streamlit app:
   ```bash
   streamlit run app.py
   ```

4. **Explore the Graph**
   *   Open your browser to `http://localhost:8501`.
   *   Click **Refresh Live Data** to pull live latency metrics from the containers.
   *   Use **Check Cycles (DFS)** to find out if your services have circular dependencies.
   *   Use **Fix & Analyze** to remove circular dependencies and prepare for latency analysis.
   *   Use **Find Slow Path (Dijkstra)** to highlight the critical latency path in your cluster.

## 📐 Graph Modeling

The architecture is modeled formally as a directed, weighted graph:
*   `G = (S, A)`
*   `S = {containers}` (Nodes)
*   `A = {dependencies}` (Directed Edges)
*   `W: A → ℝ⁺` (Edge Weights = measured service latency in milliseconds)

## 🛑 Stopping the Application

To tear down the Docker environment when you're done:
```bash
docker-compose down
```

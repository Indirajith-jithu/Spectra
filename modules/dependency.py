import networkx as nx
from typing import Optional


def build_dependency_graph(analysis: dict) -> nx.DiGraph:
    """
    Build a directed graph where edges point FROM dependency TO dependent.
    i.e. if B depends on A: A → B
    """
    G = nx.DiGraph()
    endpoints = analysis.get("endpoints", [])

    # Add all nodes first
    for ep in endpoints:
        key = f"{ep['method']}:{ep['path']}"
        G.add_node(key, **{
            "method": ep["method"],
            "path": ep["path"],
            "summary": ep.get("summary", ""),
            "extract_fields": ep.get("extract_fields", []),
        })

    # Add edges from dependencies
    for ep in endpoints:
        key = f"{ep['method']}:{ep['path']}"
        for dep in ep.get("depends_on", []):
            dep_key = dep.strip()
            if dep_key in G.nodes:
                G.add_edge(dep_key, key)  # dep must run before key

    return G


def get_dependencies(graph: nx.DiGraph, endpoint_key: str) -> list[str]:
    """Get direct dependencies of an endpoint."""
    if endpoint_key not in graph:
        return []
    return list(graph.predecessors(endpoint_key))


def get_all_dependencies(graph: nx.DiGraph, endpoint_key: str) -> list[str]:
    """Get all transitive dependencies (ancestors) of an endpoint."""
    if endpoint_key not in graph:
        return []
    ancestors = nx.ancestors(graph, endpoint_key)
    return list(ancestors)


def get_run_order(graph: nx.DiGraph, endpoint_key: str) -> list[str]:
    """
    Get the full ordered execution chain for an endpoint,
    including all transitive dependencies, in topological order.
    """
    if endpoint_key not in graph:
        return [endpoint_key]

    # Subgraph containing this node and all ancestors
    ancestors = nx.ancestors(graph, endpoint_key)
    nodes = ancestors | {endpoint_key}
    subgraph = graph.subgraph(nodes)

    try:
        order = list(nx.topological_sort(subgraph))
        return order
    except nx.NetworkXUnfeasible:
        # Cycle detected – return flat list
        return list(nodes)


def is_dependency_satisfied(graph: nx.DiGraph, endpoint_key: str, completed: set) -> bool:
    """Check if all direct dependencies of an endpoint have been run."""
    deps = get_dependencies(graph, endpoint_key)
    return all(d in completed for d in deps)

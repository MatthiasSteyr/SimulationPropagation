import networkx as nx
import config

OPERATIONAL_STATES = ("healthy", "recovered", "fully_recovered")


def compute_positions(network, scale_x=80, scale_y=120):
    """Hierarchical layout for tree/OEM networks (using the 'level'
    attribute), spring layout fallback for networks without levels."""
    has_levels = all("level" in data for _, data in network.nodes(data=True))

    if has_levels:
        levels = {}
        for node, data in network.nodes(data=True):
            levels.setdefault(data["level"], []).append(node)

        positions = {}
        for level, nodes in levels.items():
            count = len(nodes)
            for i, node in enumerate(nodes):
                x = (i - (count - 1) / 2) * scale_x
                y = level * scale_y
                positions[node] = {"x": x, "y": y}
        return positions

    pos = nx.spring_layout(network, seed=42)
    return {
        node: {"x": coord[0] * 300, "y": coord[1] * 300}
        for node, coord in pos.items()
    }


def network_to_cytoscape_elements(network, positions=None):
    """Builds Cytoscape elements. Pass `positions` only when the elements
    are first created (Start/Reset) — omit it on every later tick so that
    nodes the user dragged stay where they put them."""
    elements = []
    for node, data in network.nodes(data=True):
        in_edges = list(network.in_edges(node))
        if in_edges:
            stock_values = [str(network.edges[e].get("stock", 0)) for e in in_edges]
            stock_label = "/".join(stock_values)
        else:
            stock_label = str(data.get("stock", 0))

        label = f"{node} ({stock_label})"
        state = data.get("state", "healthy")
        shape_class = "focal" if data.get("is_focal") else "normal"
        element = {
            "data": {"id": node, "label": label},
            "classes": f"{state} {shape_class}",
        }
        if positions and node in positions:
            element["position"] = positions[node]
        elements.append(element)

    for u, v in network.edges():
        supplier_ok = network.nodes[u].get("state", "healthy") in OPERATIONAL_STATES
        flow_label = "1" if supplier_ok else "0"
        elements.append({
            "data": {"source": u, "target": v, "label": flow_label}
        })

    return elements


CYTOSCAPE_STYLESHEET = [
    {
        "selector": "node",
        "style": {
            "label": "data(label)",
            "text-valign": "center",
            "color": "#000000",
            "font-size": "10px",
            "width": "40px",
            "height": "40px",
        }
    },
    {"selector": ".healthy", "style": {"background-color": config.STATE_COLORS["healthy"]}},
    {"selector": ".disrupted", "style": {"background-color": config.STATE_COLORS["disrupted"]}},
    {"selector": ".recovered", "style": {"background-color": config.STATE_COLORS["recovered"]}},
    {"selector": ".fully_recovered", "style": {"background-color": config.STATE_COLORS["fully_recovered"]}},
    {"selector": ".focal", "style": {"shape": "diamond"}},
    {
        "selector": "edge",
        "style": {
            "curve-style": "bezier",
            "target-arrow-shape": "triangle",
            "line-color": "#bbb",
            "target-arrow-color": "#bbb",
            "label": "data(label)",
            "font-size": "8px",
            "color": "#333333",
        }
    }
]
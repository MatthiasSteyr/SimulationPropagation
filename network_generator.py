import networkx as nx
import random


class NetworkGenerator:
    """Builds the four supply-chain topologies (downstream tree, OEM-centric,
    small-world, scale-free) with the standard node attribute schema used
    by SimulationEngine."""

    def __init__(self):
        self.network = None

    # ---------- common helper ----------
    def _init_node_attrs(self, graph: nx.DiGraph, safety_stock: int):
        for node in graph.nodes:
            graph.nodes[node].update({
                "state": "healthy",
                "recovery_timer": 0,
                "days_disrupted": 0,
                "is_focal": False,
            })
        for u, v in graph.edges:
            graph.edges[u, v].update({
                "stock": safety_stock,
                "max_stock": safety_stock,
            })
        return graph

    # ---------- Network 1: Downstream Tree ----------
    def generate_downstream_tree(self, num_levels: int = 4, branching: int = 2,
                                  safety_stock: int = 7) -> nx.DiGraph:
        g = nx.DiGraph()
        g.add_node("S1", level=0)
        frontier = ["S1"]
        node_counter = 0
        for level in range(1, num_levels):
            new_frontier = []
            for parent in frontier:
                for _ in range(branching):
                    node_counter += 1
                    child = f"L{level}_{node_counter}"
                    g.add_node(child, level=level)
                    g.add_edge(parent, child)
                    new_frontier.append(child)
            frontier = new_frontier
        return self._init_node_attrs(g, safety_stock)

    # ---------- Network 2: OEM-Centric ----------
    def generate_oem_centric(self, tiers: int = 3, branching: int = 2,
                               safety_stock: int = 7) -> nx.DiGraph:
        g = nx.DiGraph()
        g.add_node("OEM", level=0)
        frontier = ["OEM"]
        node_counter = 0
        for tier in range(1, tiers + 1):
            new_frontier = []
            for child_node in frontier:
                for _ in range(branching):
                    node_counter += 1
                    supplier = f"Tier{tier}_{node_counter}"
                    g.add_node(supplier, level=tier)
                    # material flows upstream supplier -> downstream node (toward OEM)
                    g.add_edge(supplier, child_node)
                    new_frontier.append(supplier)
            frontier = new_frontier
        g = self._init_node_attrs(g, safety_stock)
        g.nodes["OEM"]["is_focal"] = True
        return g

    # ---------- Network 3: Complex Supply Network ----------
    def generate_complex_network(self, num_nodes: int = 16, k: int = 4, p: float = 0.3,
                                    extra_links: int = 6, safety_stock: int = 7) -> nx.DiGraph:
        base = nx.watts_strogatz_graph(num_nodes, k, p)
        g = nx.DiGraph()
        mapping = {n: f"N{n}" for n in base.nodes}
        for u, v in base.edges():
            # randomize direction, sometimes bidirectional for redundancy
            if random.random() < 0.5:
                g.add_edge(mapping[u], mapping[v])
            else:
                g.add_edge(mapping[v], mapping[u])
            if random.random() < 0.2:
                g.add_edge(mapping[u], mapping[v])

        nodes = list(g.nodes)
        for _ in range(extra_links):
            a, b = random.sample(nodes, 2)
            g.add_edge(a, b)

        return self._init_node_attrs(g, safety_stock)

    # ---------- Network 4: Scale-Free Network ----------
    def generate_scale_free_network(self, num_nodes: int = 16, m: int = 2,
                                     safety_stock: int = 7) -> nx.DiGraph:
        """Barabasi-Albert preferential attachment: few hubs with many links,
        most nodes with few links. Direction: older node -> newer node
        (acyclic), so hubs act as suppliers of many nodes."""
        base = nx.barabasi_albert_graph(num_nodes, m)
        g = nx.DiGraph()
        mapping = {n: f"N{n}" for n in base.nodes}
        g.add_nodes_from(mapping.values())
        for u, v in base.edges():
            older, newer = (u, v) if u < v else (v, u)
            g.add_edge(mapping[older], mapping[newer])
        return self._init_node_attrs(g, safety_stock)

    # ---------- Network 5: Small-World Network (50 nodes, fixed seed) ----------
    def generate_small_world_network(self, num_nodes: int = 50, k: int = 4, p: float = 0.2,
                                      safety_stock: int = 7, seed: int = 42) -> nx.DiGraph:
        """Watts-Strogatz small-world graph. The seed makes the network
        random-looking but identical on every call. Direction: lower index
        -> higher index (acyclic)."""
        rng = random.Random(seed)
        base = nx.watts_strogatz_graph(num_nodes, k, p, seed=seed)
        g = nx.DiGraph()
        mapping = {n: f"N{n}" for n in base.nodes}
        g.add_nodes_from(mapping.values())
        for u, v in base.edges():
            # seeded random direction -> same result every time
            if rng.random() < 0.5:
                g.add_edge(mapping[u], mapping[v])
            else:
                g.add_edge(mapping[v], mapping[u])
        return self._init_node_attrs(g, safety_stock)

    def generate(self, network_type: str, safety_stock: int = 7) -> nx.DiGraph:
        if network_type == "downstream_tree":
            return self.generate_downstream_tree(safety_stock=safety_stock)
        elif network_type == "oem_centric":
            return self.generate_oem_centric(safety_stock=safety_stock)
        elif network_type == "scale_free":
            return self.generate_scale_free_network(safety_stock=safety_stock)
        elif network_type == "small_world":
            return self.generate_small_world_network(safety_stock=safety_stock)
        else:
            return self.generate_complex_network(safety_stock=safety_stock)
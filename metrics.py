import networkx as nx


class Metrics:
    """Computes resilience metrics from a finished SimulationEngine network."""

    def __init__(self, network: nx.DiGraph, simulation_days: int, params: dict):
        self.network = network
        self.simulation_days = simulation_days
        self.params = params

    def compute(self) -> dict:
        all_durations = [d["days_disrupted"] for _, d in self.network.nodes(data=True)]
        affected = [v for v in all_durations if v > 0]

        focal_days = None
        for _, d in self.network.nodes(data=True):
            if d.get("is_focal"):
                focal_days = d["days_disrupted"]

        return {
            "avg_disruption_all_nodes": round(sum(all_durations) / len(all_durations), 2) if all_durations else 0,
            "avg_disruption_affected_nodes": round(sum(affected) / len(affected), 2) if affected else 0,
            "focal_firm_disruption_days": focal_days,
            "simulation_days": self.simulation_days,
            "parameters": self.params,
        }
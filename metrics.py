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

        buffers = self.params.get("risk_mitigation_buffers", {})
        risk_mitigation_cost = sum(buffers.values())

        total_days = sum(d.get("total_days_disrupted", 0) for _, d in self.network.nodes(data=True))
        events = sum(d.get("disruption_events", 0) for _, d in self.network.nodes(data=True))


        return {
            "avg_disruption_all_nodes": round(sum(all_durations) / len(all_durations), 2) if all_durations else 0,
            "avg_disruption_affected_nodes": round(sum(affected) / len(affected), 2) if affected else 0,
            "affected_nodes_count": len(affected),
            "total_disruption_days": sum(all_durations),
            "focal_firm_disruption_days": focal_days,
            "risk_mitigation_cost": risk_mitigation_cost,
            "simulation_days": self.simulation_days,
            "parameters": self.params,
            "total_disruption_days": total_days,
            "disruption_events": events,
        }
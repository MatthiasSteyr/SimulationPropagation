import copy
import networkx as nx
import config

OPERATIONAL_STATES = ("healthy", "recovered", "fully_recovered")


class SimulationEngine:
    """Day-stepped disruption propagation engine with per-supplier
    safety stock. Each incoming edge represents a different,
    non-substitutable material — if ANY supplier's edge stock reaches
    zero, the receiving node becomes disrupted."""

    def __init__(self, network: nx.DiGraph, sim_config: dict):
        self.network = network
        self.config = sim_config
        self.day = 1
        self.running = False
        self.finished = False
        self.history = []  # stack of (day, deepcopy(network)) snapshots for step-back

        node = self.config["disruption_node"]
        safety_stock = self.config["safety_stock"]
        for n in self.network.nodes:
            self.network.nodes[n]["total_days_disrupted"] = 0
            self.network.nodes[n]["disruption_events"] = 0
        if node in self.network.nodes:
            self.network.nodes[node]["state"] = "disrupted"
            self.network.nodes[node]["days_disrupted"] = 1
            self.network.nodes[node]["total_days_disrupted"] = 1
            self.network.nodes[node]["disruption_events"] = 1
            self.network.nodes[node]["is_origin"] = True
            self.network.nodes[node]["origin_stock"] = 0
            self.network.nodes[node]["origin_max_stock"] = safety_stock
        else:
            print(f"WARNING: disruption_node '{node}' not found. Available: {list(self.network.nodes)}")

        buffers = self.config.get("risk_mitigation_buffers", {})
        for buf_node, buffer_days in list(buffers.items())[:3]:
            if buf_node not in self.network.nodes:
                continue
            for edge in self.network.in_edges(buf_node):
                self.network.edges[edge]["max_stock"] += buffer_days
                self.network.edges[edge]["stock"] += buffer_days
            if self.network.nodes[buf_node].get("is_origin"):
                self.network.nodes[buf_node]["origin_max_stock"] += buffer_days

        self._refresh_node_stock_labels()

    # ---------- control ----------
    def start(self):
        self.running = True

    def pause(self):
        self.running = False

    def resume(self):
        self.running = True

    def stop(self):
        self.running = False
        self.finished = True

    # ---------- helpers ----------
    def _is_operational(self, node) -> bool:
        return self.network.nodes[node]["state"] in OPERATIONAL_STATES

    def _refresh_node_stock_labels(self):
        """Sets a convenience node['stock']/['max_stock'] = min across
        incoming edges, purely for display purposes."""
        for node in self.network.nodes:
            data = self.network.nodes[node]
            if data.get("is_origin"):
                data["stock"] = data["origin_stock"]
                data["max_stock"] = data["origin_max_stock"]
                continue
            in_edges = list(self.network.in_edges(node))
            if not in_edges:
                self.network.nodes[node]["stock"] = 0
                self.network.nodes[node]["max_stock"] = 0
                continue
            stocks = [self.network.edges[e]["stock"] for e in in_edges]
            max_stocks = [self.network.edges[e]["max_stock"] for e in in_edges]
            self.network.nodes[node]["stock"] = min(stocks)
            self.network.nodes[node]["max_stock"] = max(max_stocks)

    # ---------- core rule set ----------
    def step(self):
        if self.finished:
            return

        # snapshot current state before mutating, to allow stepping back
        self.history.append((self.day, copy.deepcopy(self.network)))

        self.day += 1
        duration = self.config["disruption_duration"]

        # supplier states at the start of the day: removes node-order dependence
        prev_ok = {n: self._is_operational(n) for n in self.network.nodes}
        just_recovered = set()

        for node in self.network.nodes:
            data = self.network.nodes[node]
            state = data["state"]
            in_edges = list(self.network.in_edges(node))

            # ---------- disrupted nodes ----------
            if state == "disrupted":
                days = data.get("days_disrupted", 0)
                if days < duration:
                    data["days_disrupted"] = days + 1
                    data["total_days_disrupted"] += 1
                else:
                    suppliers_ok = all(prev_ok[u] for u, _ in in_edges) if in_edges else True
                    if suppliers_ok:
                        data["state"] = "recovered"
                        data["recovery_timer"] = 0
                        just_recovered.add(node)
                    else:
                        # still disrupted beyond the nominal duration (waiting for suppliers)
                        data["total_days_disrupted"] += 1
                if data.get("is_origin") and data["state"] == "disrupted":
                    data["origin_stock"] = 0
                continue

            # ---------- operational nodes ----------
            became_disrupted = False
            all_full = True

            for u, v in in_edges:
                edge = self.network.edges[u, v]
                if not prev_ok[u]:
                    # supplier was disrupted at the start of this day -> deplete
                    edge["stock"] = max(edge["stock"] - 1, 0)
                    if edge["stock"] == 0:
                        became_disrupted = True
                else:
                    # supplier operational at the start of the day:
                    # refill by 1 per day only, never jump to max_stock
                    edge["stock"] = min(edge["stock"] + 1, edge["max_stock"])
                if edge["stock"] < edge["max_stock"]:
                    all_full = False

            if became_disrupted:
                data["state"] = "disrupted"
                data["days_disrupted"] = 1  # first day of the new disruption
                data["total_days_disrupted"] += 1
                data["disruption_events"] += 1
                if data.get("is_origin"):
                    data["origin_stock"] = 0
                continue

            if state == "recovered":
                data["recovery_timer"] = data.get("recovery_timer", 0) + 1
                if data.get("is_origin"):
                    # origin refills +1 per day from the day after recovery
                    data["origin_stock"] = min(data["origin_stock"] + 1, data["origin_max_stock"])
                    if data["origin_stock"] < data["origin_max_stock"]:
                        all_full = False
                if all_full:
                    data["state"] = "fully_recovered"

        self._refresh_node_stock_labels()
        self._check_completion()

    def _check_completion(self):
        for node in self.network.nodes:
            s = self.network.nodes[node]["state"]
            if s in ("disrupted", "recovered"):
                return
        self.finished = True
        self.running = False

    def step_back(self):
        """Reverts the simulation to the state before the last step()."""
        if not self.history:
            return
        prev_day, prev_network = self.history.pop()
        self.day = prev_day
        self.network = prev_network
        self.finished = False  # a reverted state is, by definition, not finished

    # ---------- state access ----------
    def get_state(self):
        return {
            "day": self.day,
            "running": self.running,
            "finished": self.finished,
        }
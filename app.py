import dash
from dash import Dash, dcc, html, Input, Output, State, callback_context
import dash_cytoscape as cyto

from network_generator import NetworkGenerator
from simulation_engine import SimulationEngine
from metrics import Metrics
from visualization import network_to_cytoscape_elements, CYTOSCAPE_STYLESHEET, compute_positions
import config

import os
from flask import request

app = Dash(__name__)
cyto.load_extra_layouts()

network_generator = NetworkGenerator()

# ---- Global mutable app state (single-user demo scale) ----
APP_STATE = {
    "engine": None,
    "network": None,
    "positions": None,
}


def build_default_network(network_type="downstream_tree", safety_stock=config.DEFAULT_SAFETY_STOCK_LEVEL):
    net = network_generator.generate(network_type, safety_stock)
    return net


APP_STATE["network"] = build_default_network()
APP_STATE["positions"] = compute_positions(APP_STATE["network"])
INITIAL_NODE_OPTIONS = [{"label": n, "value": n} for n in APP_STATE["network"].nodes]
INITIAL_NODE_VALUE = list(APP_STATE["network"].nodes)[0] if INITIAL_NODE_OPTIONS else None

app.layout = html.Div([
    html.H1("Supply Chain Disruption Simulation"),

    html.Div([
        html.Label("Network Type"),
        dcc.Dropdown(
            id="network-type",
            options=[{"label": v, "value": k} for k, v in config.NETWORK_TOPOLOGIES.items()],
            value="downstream_tree",
        ),

        html.Label("Safety Stock (days)"),
        dcc.Dropdown(
            id="safety-stock",
            options=[{"label": str(v), "value": v} for v in [2, 4, 7, 14, 21]],
            value=config.DEFAULT_SAFETY_STOCK_LEVEL,
        ),

        html.Label("Disruption Origin Node"),
        dcc.Dropdown(id="disruption-node", options=INITIAL_NODE_OPTIONS, value=INITIAL_NODE_VALUE),

        html.Label("Disruption Duration (days)"),
        dcc.Input(id="disruption-duration", type="number",
                   value=config.DEFAULT_DISRUPTION_DURATION, min=1),

        html.Label("Risk Mitigation Nodes (max. 3)"),
        dcc.Dropdown(id="buffer-nodes", options=INITIAL_NODE_OPTIONS, value=[], multi=True),

        html.Label("Risk Mitigation Buffer (days per node)"),
        dcc.Input(id="buffer-days", type="number", value=0, min=0),

        html.Label("Simulation Speed"),
        dcc.Slider(id="sim-speed", min=0.2, max=5, step=0.2,
                   value=config.DEFAULT_SIMULATION_SPEED,
                   marks={0.2: "0.2x", 1: "1x", 5: "5x"}),

        html.Div([
            html.Button("Start", id="start-btn", n_clicks=0),
            html.Button("Pause", id="pause-btn", n_clicks=0),
            html.Button("Resume", id="resume-btn", n_clicks=0),
            html.Button("Stop", id="stop-btn", n_clicks=0),
            html.Button("Reset", id="reset-btn", n_clicks=0),
            html.Button("Close App", id="close-btn", n_clicks=0,
                        style={"backgroundColor": "#e74c3c", "color": "white", "marginLeft": "10px"}),
        ], style={"marginTop": "10px"}),

        html.Div([
            html.Button("⏮ Step Back", id="step-back-btn", n_clicks=0),
            html.Button("Step Forward ⏭", id="step-forward-btn", n_clicks=0),
            html.Span(id="step-day-label", children="Day: 1",
                       style={"marginLeft": "10px", "fontWeight": "bold", "color": "#000000"}),
        ], style={"marginTop": "10px"}),
    ], style={"width": "25%", "display": "inline-block", "verticalAlign": "top", "padding": "10px"}),

    html.Div([
        cyto.Cytoscape(
            id="cytoscape",
            elements=network_to_cytoscape_elements(APP_STATE["network"], APP_STATE["positions"]),
            stylesheet=CYTOSCAPE_STYLESHEET,
            layout={"name": "preset"},
            userPanningEnabled=True,
            userZoomingEnabled=True,
            style={"width": "100%", "height": "500px"},
        ),
        html.Div(id="day-counter", children="Day 1", style={
            "fontWeight": "bold",
            "fontSize": "22px",
            "marginTop": "10px",
            "color": "#000000",
            "backgroundColor": "#f0f0f0",
            "padding": "8px",
            "border": "1px solid #ccc",
        }),
        html.Div(id="metrics-output"),
    ], style={"width": "70%", "display": "inline-block", "padding": "10px"}),

    dcc.Interval(id="interval", interval=1000, n_intervals=0, disabled=True),
])

# ---- populate disruption-node dropdown based on network type/safety stock ----
@app.callback(
    Output("disruption-node", "options"),
    Output("disruption-node", "value"),
    Output("buffer-nodes", "options"),
    Output("buffer-nodes", "value"),
    Output("cytoscape", "elements", allow_duplicate=True),
    Input("network-type", "value"),
    Input("safety-stock", "value"),
    prevent_initial_call=True,
)
def refresh_node_options(network_type, safety_stock):
    net = build_default_network(network_type, safety_stock)
    APP_STATE["network"] = net
    APP_STATE["positions"] = compute_positions(net)
    APP_STATE["engine"] = None  # invalidate any running simulation tied to the old network

    options = [{"label": n, "value": n} for n in net.nodes]
    default_value = list(net.nodes)[0] if options else None
    elements = network_to_cytoscape_elements(net, APP_STATE["positions"])
    return options, default_value, options, [], elements

# ---- control buttons ----
@app.callback(
    Output("interval", "disabled"),
    Output("interval", "interval"),
    Input("start-btn", "n_clicks"),
    Input("pause-btn", "n_clicks"),
    Input("resume-btn", "n_clicks"),
    Input("stop-btn", "n_clicks"),
    Input("reset-btn", "n_clicks"),
    State("network-type", "value"),
    State("safety-stock", "value"),
    State("disruption-node", "value"),
    State("disruption-duration", "value"),
    State("sim-speed", "value"),
    State("buffer-nodes", "value"),
    State("buffer-days", "value"),
    prevent_initial_call=True,
)
def control_simulation(start, pause, resume, stop, reset,
                        network_type, safety_stock, disruption_node,
                        disruption_duration, sim_speed, buffer_nodes, buffer_days):
    ctx = callback_context
    triggered_id = ctx.triggered[0]["prop_id"].split(".")[0]
    interval_ms = max(int(1000 / (sim_speed or 1)), 100)
    print(f"[control_simulation] triggered={triggered_id}, disruption_node={disruption_node}")

    if triggered_id == "start-btn" or triggered_id == "reset-btn":
        if triggered_id == "reset-btn" or APP_STATE["network"] is None:
            network = build_default_network(network_type, safety_stock)
        else:
            network = APP_STATE["network"]  # reuse same graph used to populate dropdown

        buffer_nodes = (buffer_nodes or [])[:3]
        sim_config = {
            "disruption_node": disruption_node,
            "disruption_duration": int(disruption_duration or config.DEFAULT_DISRUPTION_DURATION),
            "safety_stock": safety_stock,
            "risk_mitigation_buffers": {n: int(buffer_days or 0) for n in buffer_nodes},
        }
        engine = SimulationEngine(network, sim_config)
        if triggered_id == "start-btn":
            engine.start()
        APP_STATE["engine"] = engine
        APP_STATE["network"] = network
        APP_STATE["positions"] = compute_positions(network)
        return (triggered_id == "reset-btn"), interval_ms

    engine = APP_STATE.get("engine")
    if engine is None:
        return True, interval_ms

    if triggered_id == "pause-btn":
        engine.pause()
        return True, interval_ms
    if triggered_id == "resume-btn":
        engine.resume()
        return False, interval_ms
    if triggered_id == "stop-btn":
        engine.stop()
        return True, interval_ms

    return True, interval_ms


# ---- interval tick: advance simulation one day ----
@app.callback(
    Output("cytoscape", "elements", allow_duplicate=True),
    Output("day-counter", "children", allow_duplicate=True),
    Output("step-day-label", "children"),
    Output("metrics-output", "children", allow_duplicate=True),
    Input("interval", "n_intervals"),
    Input("step-forward-btn", "n_clicks"),
    Input("step-back-btn", "n_clicks"),
    Input("stop-btn", "n_clicks"),
    prevent_initial_call=True,
)
def advance_simulation(
    n_intervals,
    forward_clicks,
    back_clicks,
    stop_clicks,
):
    engine = APP_STATE.get("engine")

    if engine is None:
        return (
            network_to_cytoscape_elements(
                APP_STATE["network"],
                APP_STATE["positions"],
            ),
            "Day 1",
            "Day: 1",
            "",
        )

    triggered_id = callback_context.triggered[0]["prop_id"].split(".")[0]

    if triggered_id == "interval" and engine.running and not engine.finished:
        engine.step()
    elif triggered_id == "step-forward-btn":
        engine.step()
    elif triggered_id == "step-back-btn":
        engine.step_back()
    # For stop-btn, do not step. Just redraw the current finished state.

    elements = network_to_cytoscape_elements(
        engine.network,
        positions=None,
    )

    day_text = f"Day {engine.day}"
    if engine.finished:
        day_text += "  (finished)"

    metrics_div = ""
    if engine.finished:
        metrics = Metrics(
            engine.network,
            engine.day,
            engine.config,
        ).compute()

        metrics_div = html.Div([
            html.H4("Resilience Metrics"),
            html.P(
                f"Avg. disruption (all nodes): "
                f"{metrics['avg_disruption_all_nodes']}"
            ),
            html.P(
                f"Avg. disruption (affected nodes): "
                f"{metrics['avg_disruption_affected_nodes']}"
            ),
            html.P(
                f"Focal firm disruption days: "
                f"{metrics['focal_firm_disruption_days']}"
            ),
            html.P(
                f"Total simulation days: "
                f"{metrics['simulation_days']}"
            ),
            html.P(
                f"Risk mitigation cost: "
                f"{metrics['risk_mitigation_cost']}"
            ),
            html.P(f"Affected nodes: {metrics['affected_nodes_count']}"),
            html.P(f"Total disruption days (all nodes): {metrics['total_disruption_days']}"),
            html.P(f"Total disruption days (all nodes): {metrics['total_disruption_days']}"),
            html.P(f"Disruption events (incl. repeated): {metrics['disruption_events']}"),
        ])

    return elements, day_text, f"Day: {engine.day}", metrics_div

@app.server.route("/shutdown", methods=["POST"])
def shutdown():
    os._exit(0)  # forcefully kill the process (works regardless of werkzeug reloader)
    return "Server shutting down..."

app.clientside_callback(
    """
    function(n_clicks) {
        if (n_clicks > 0) {
            fetch('/shutdown', {method: 'POST'});
            document.body.innerHTML = '<h2 style="text-align:center;margin-top:50px;">App has been stopped. You can close this tab.</h2>';
        }
        return '';
    }
    """,
    Output("close-btn", "title"),
    Input("close-btn", "n_clicks"),
)

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
DEFAULT_SAFETY_STOCK_LEVEL = 7
DEFAULT_DISRUPTION_DURATION = 7
DEFAULT_SIMULATION_SPEED = 1.0
RECOVERY_DELAY_DAYS = 3  # days of state=="recovered" before stock starts refilling

NETWORK_TOPOLOGIES = {
    "downstream_tree": "Downstream Tree",
    "oem_centric": "OEM-Centric Supply Chain",
    "complex_supply_network": "Small-World Network",
    "scale_free": "Scale-Free Network",
    "small_world": "Small-World Network (50 nodes)",
}

STATE_COLORS = {
    "healthy": "#2ecc71",        # green
    "disrupted": "#e74c3c",      # red
    "recovered": "#e67e22",      # orange
    "fully_recovered": "#3498db" # blue
}
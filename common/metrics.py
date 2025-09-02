
import os
from prometheus_client import Counter, Histogram, Gauge, start_http_server
from threading import Lock

_METRICS_STARTED = False
_START_LOCK = Lock()

def init_metrics(default_port:int=9001):
    """Idempotently start a Prometheus metrics HTTP server."""
    global _METRICS_STARTED
    if _METRICS_STARTED:
        return
    with _START_LOCK:
        if _METRICS_STARTED:
            return
        port = int(os.getenv("METRICS_PORT", default_port))
        start_http_server(port)
        _METRICS_STARTED = True

# Generic metrics used by graphs & services
graph_runs_total = Counter("graph_runs_total", "Total number of LangGraph runs", ["graph"])
node_runs_total = Counter("node_runs_total", "Total number of node executions", ["graph", "node"])
node_duration_seconds = Histogram("node_duration_seconds", "Node execution duration seconds", ["graph", "node"])

nats_messages_total = Counter("nats_messages_total", "NATS messages sent/received", ["agent","subject","direction"])
llm_request_duration_seconds = Histogram("llm_request_duration_seconds", "LLM request duration seconds", ["model"])

# Cooling system domain metrics
cooling_global_temp_c = Gauge("cooling_system_global_temp_celsius", "Global average temperature (C)")
cabinet_temp_c = Gauge("cabinet_temperature_celsius", "Cabinet temperature (C)", ["cabinet"])
control_action = Gauge("control_action_percent", "Control action percent", ["target"])  # e.g., fan/coolant

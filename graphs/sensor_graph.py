
import time, asyncio, os
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from common.metrics import init_metrics, node_runs_total, node_duration_seconds, graph_runs_total, nats_messages_total, cooling_global_temp_c, cabinet_temp_c
from common.nats_utils import publish as nats_publish
from common.config import set_latest_state, get_config
from common.otel import init_tracer
from env.frontier_env import SmallFrontierModel

# Initialize observability
init_metrics()
tracer = init_tracer("sensor-graph")

# Simple in-memory env for demo; in prod back by your simulator
_env = SmallFrontierModel()  # user provided class

def step_env(state: Dict[str, Any]) -> Dict[str, Any]:
    gname = "sensor_graph"; nname = "step_env"
    t0 = time.time(); node_runs_total.labels(gname, nname).inc()
    with tracer.start_as_current_span(nname):
        # Optional step size from config
        step_ms = int(get_config("sensor_interval_ms", 1000))
        time.sleep(step_ms/1000.0 * 0.01)  # keep node fast; sleep tiny to simulate
        obs = _env.step()  # Expect dict with temps; adapt to your API
        # Normalize into cabinet temps + global
        temps = {k: float(v) for k,v in obs.items() if "cabinet" in k or "cooling" in k}
        if not temps:
            # fallback mock
            temps = {f"cabinet_{i}": 24.5 + i*0.1 for i in range(1,6)}
            temps["cooling_tower"] = 22.0
        # Update metrics
        vals = [v for k,v in temps.items() if k.startswith("cabinet_")]
        if vals:
            cooling_global_temp_c.set(sum(vals)/len(vals))
            for i,v in enumerate(vals, start=1):
                cabinet_temp_c.labels(cabinet=f"C{i}").set(v)
        node_duration_seconds.labels(gname, nname).observe(time.time()-t0)
        return {"temps": temps, "ts": time.time()}

def publish_state(state: Dict[str, Any]) -> Dict[str, Any]:
    gname = "sensor_graph"; nname = "publish_state"
    t0 = time.time(); node_runs_total.labels(gname, nname).inc()
    with tracer.start_as_current_span(nname):
        payload = {"type":"telemetry.state","data":state}
        asyncio.run(nats_publish("dc.telemetry.state", payload))
        nats_messages_total.labels("sensor","dc.telemetry.state","out").inc()
        set_latest_state(state)
        node_duration_seconds.labels(gname, nname).observe(time.time()-t0)
        return state

builder = StateGraph(dict)
builder.add_node("step_env", step_env)
builder.add_node("publish_state", publish_state)
builder.add_edge("step_env", "publish_state")
builder.add_edge("publish_state", END)
builder.set_entry_point("step_env")
graph = builder.compile()

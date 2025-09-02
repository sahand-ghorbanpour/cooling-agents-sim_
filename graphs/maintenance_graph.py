
import time, asyncio, os
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from common.metrics import init_metrics, node_runs_total, node_duration_seconds, nats_messages_total
from common.nats_utils import publish as nats_publish
from common.config import set_config, get_config
from common.otel import init_tracer

init_metrics()
tracer = init_tracer("maintenance-graph")

def maybe_update_schedule(state: Dict[str, Any]) -> Dict[str, Any]:
    gname="maintenance_graph"; nname="maybe_update_schedule"
    t0=time.time(); node_runs_total.labels(gname, nname).inc()
    with tracer.start_as_current_span(nname):
        interval_h = state.get("interval_hours")
        if interval_h:
            set_config("maintenance_interval_hours", float(interval_h))
            # Notify scheduler via NATS
            asyncio.run(nats_publish("dc.config.maintenance", {"interval_hours": float(interval_h)}))
            nats_messages_total.labels("maintenance","dc.config.maintenance","out").inc()
        node_duration_seconds.labels(gname, nname).observe(time.time()-t0)
        return state

def run_checks(state: Dict[str, Any]) -> Dict[str, Any]:
    gname="maintenance_graph"; nname="run_checks"
    t0=time.time(); node_runs_total.labels(gname, nname).inc()
    with tracer.start_as_current_span(nname):
        report = {"fans_ok": True, "filters_clean": True, "ts": time.time()}
        state["report"] = report
        asyncio.run(nats_publish("dc.maintenance.report", {"report": report}))
        nats_messages_total.labels("maintenance","dc.maintenance.report","out").inc()
        node_duration_seconds.labels(gname, nname).observe(time.time()-t0)
        return state

builder = StateGraph(dict)
builder.add_node("maybe_update_schedule", maybe_update_schedule)
builder.add_node("run_checks", run_checks)
builder.add_edge("maybe_update_schedule","run_checks")
builder.add_edge("run_checks", END)
builder.set_entry_point("maybe_update_schedule")
graph = builder.compile()

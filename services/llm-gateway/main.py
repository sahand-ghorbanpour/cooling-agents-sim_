
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, Any
import time, os
from prometheus_client import start_http_server, Summary
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from common.otel import init_tracer

app = FastAPI(title="LLM Gateway (stub)")
FastAPIInstrumentor.instrument_app(app)
init_tracer("llm-gateway")
start_http_server(int(os.getenv("METRICS_PORT","9002")))

class PlanReq(BaseModel):
    temps: Dict[str,float]
    target: float

@app.post("/plan")
def plan(req: PlanReq):
    # simple heuristic plan (pretend "LLM")
    actions = {}
    for k,v in req.temps.items():
        if k.startswith("cabinet_"):
            err = v - req.target
            actions[k+"_fan_pct"] = max(0.0, min(100.0, err*10 + 20))
    actions["cooling_tower_speed_pct"] = max(15.0, min(100.0, 50.0 + (sum(req.temps.values())/max(1,len(req.temps)) - req.target)))
    return {"actions": actions, "model":"heuristic-stub"}

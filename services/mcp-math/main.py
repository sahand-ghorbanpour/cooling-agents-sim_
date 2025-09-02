
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, Any
import numpy as np, os
from prometheus_client import start_http_server
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from common.otel import init_tracer

app = FastAPI(title="MCP Math (optimizer stub)")
FastAPIInstrumentor.instrument_app(app)
init_tracer("mcp-math")
start_http_server(int(os.getenv("METRICS_PORT","9004")))

class OptReq(BaseModel):
    temps: Dict[str, float]

@app.post("/optimize")
def optimize(req: OptReq):
    # Very simple: recommend more cooling for hottest cabinets
    targets = {}
    if not req.temps:
        return {"targets": targets}
    avg = np.mean(list(req.temps.values()))
    for k,v in req.temps.items():
        if k.startswith("cabinet_"):
            targets[k+"_fan_pct"] = float(np.clip((v-avg)*20 + 50, 10, 100))
    targets["cooling_tower_speed_pct"] = float(np.clip((avg-24.0)*15 + 50, 10, 100))
    return {"targets": targets}

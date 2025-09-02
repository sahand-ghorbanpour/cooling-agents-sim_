
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, Any
import os
from prometheus_client import start_http_server
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from common.otel import init_tracer

app = FastAPI(title="Guardrails (stub)")
FastAPIInstrumentor.instrument_app(app)
init_tracer("guardrails")
start_http_server(int(os.getenv("METRICS_PORT","9003")))

class GuardReq(BaseModel):
    content: Dict[str,Any]

@app.post("/validate")
def validate(req: GuardReq):
    # trivial allow-all for now
    return {"ok": True, "issues": []}

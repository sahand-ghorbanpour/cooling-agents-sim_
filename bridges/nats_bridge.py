
"""
NATS Bridge + Scheduler:
- Subscribes to trigger subjects and runs graphs locally (so the system works end-to-end).
- Publishes outputs already handled by each graph node.
- Exposes /metrics for Prometheus.
- Reads adjustable schedule from Redis config: maintenance_interval_hours, sensor_interval_ms, control_interval_ms.
"""
import asyncio, os, json, time, threading
from prometheus_client import start_http_server, Counter, Histogram
from nats.aio.client import Client as NATS
from nats.js.api import StreamConfig
from common.config import get_config
from graphs.sensor_graph import graph as sensor_graph
from graphs.control_graph import graph as control_graph
from graphs.orchestrator_graph import graph as orchestrator_graph

RUNS = Counter("bridge_graph_runs_total", "Runs executed by bridge", ["graph"])
LAT = Histogram("bridge_run_seconds", "Bridge run duration", ["graph"])

def run_graph_sync(g, payload, name):
    t0 = time.time()
    g.invoke(payload or {})
    RUNS.labels(name).inc()
    LAT.labels(name).observe(time.time()-t0)

async def main():
    start_http_server(int(os.getenv("BRIDGE_METRICS_PORT","9005")))
    servers = os.getenv("NATS_URL","nats://nats:4222")
    nc = NATS()
    await nc.connect(servers=servers)
    js = nc.jetstream()
    try:
        await js.add_stream(StreamConfig(name="TRIG", subjects=["dc.trigger.*"]))
    except Exception:
        pass

    async def handle_msg(msg):
        subj = msg.subject
        try:
            payload = json.loads(msg.data.decode())
        except Exception:
            payload = {}
        if subj == "dc.trigger.sensor":
            run_graph_sync(sensor_graph, payload, "sensor_graph")
        elif subj == "dc.trigger.control":
            run_graph_sync(control_graph, payload, "control_graph")
        elif subj == "dc.trigger.orchestrator":
            run_graph_sync(orchestrator_graph, payload, "orchestrator_graph")

    # Subscribe to triggers
    await nc.subscribe("dc.trigger.*", cb=handle_msg)

    # Simple scheduler loop using config from Redis
    async def scheduler():
        while True:
            sensor_ms = int(get_config("sensor_interval_ms", 1000))
            control_ms = int(get_config("control_interval_ms", 1500))
            maint_h = float(get_config("maintenance_interval_hours", 12.0))
            await js.publish("dc.trigger.sensor", b"{}")
            await asyncio.sleep(sensor_ms/1000.0)
            await js.publish("dc.trigger.control", b"{}")
            # Maintenance cadence handled on hour boundary
            if int(time.time()) % int(maint_h*3600) < (sensor_ms/1000.0):
                await js.publish("dc.trigger.orchestrator", b"{}")
            await asyncio.sleep(0.01)

    await scheduler()

if __name__ == "__main__":
    asyncio.run(main())

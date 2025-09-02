
import asyncio, json, os
from nats.aio.client import Client as NATS
from nats.js.api import StreamConfig, RetentionPolicy

async def get_js():
    servers = os.getenv("NATS_URL", "nats://nats:4222")
    nc = NATS()
    await nc.connect(servers=servers)
    js = nc.jetstream()
    # Ensure a generic stream exists for our subjects
    try:
        await js.add_stream(StreamConfig(name="DC", subjects=["dc.*"], retention=RetentionPolicy.WorkQueue))
    except Exception:
        pass
    return nc, js

async def publish(subject: str, payload: dict):
    nc, js = await get_js()
    await js.publish(subject, json.dumps(payload).encode())
    await nc.close()

async def request(subject: str, payload: dict, timeout=1.0):
    nc, _ = await get_js()
    msg = await nc.request(subject, json.dumps(payload).encode(), timeout=timeout)
    await nc.close()
    return json.loads(msg.data.decode())

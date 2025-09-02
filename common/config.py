
import os, json, redis

def _redis():
    url = os.getenv("REDIS_URL", "redis://redis:6379/0")
    return redis.Redis.from_url(url, decode_responses=True)

def set_config(key: str, value):
    r = _redis()
    r.hset("config", key, json.dumps(value))

def get_config(key: str, default=None):
    r = _redis()
    raw = r.hget("config", key)
    if raw is None:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default

def set_latest_state(state: dict):
    r = _redis()
    r.set("latest_state", json.dumps(state))

def get_latest_state(default=None):
    r = _redis()
    raw = r.get("latest_state")
    if raw is None:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default

"""Thin Redis wrapper used by the API to enqueue new jobs.

The worker side consumes from the same queue name.
"""
from __future__ import annotations

import json

import redis

from .config import settings

# Module-level client — Redis connections are cheap and pooled internally.
_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)


def enqueue_job(job_id: str) -> None:
    """Push a job id onto the shared queue for the worker to pick up.

    We keep the payload minimal (just the id) — the worker reads full job
    state from the shared SQLite database. This keeps Redis free of duplicated
    state.
    """
    payload = json.dumps({"jobId": job_id})
    _client.rpush(settings.job_queue_name, payload)


def ping() -> bool:
    try:
        return bool(_client.ping())
    except Exception:
        return False

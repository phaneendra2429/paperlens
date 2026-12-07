import re
import time
from collections import defaultdict, deque
from typing import Deque, Dict
from fastapi import Header, HTTPException, Request

SESSION_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{8,64}$")


def get_session_id(
    request: Request,
    x_session_id: str | None = Header(default=None, alias="X-Session-ID"),
) -> str:
    sid = x_session_id or request.query_params.get("session_id") or request.cookies.get("paperlens_session")
    if not sid or not SESSION_ID_RE.match(sid):
        raise HTTPException(
            status_code=400,
            detail="Missing or invalid X-Session-ID header (expected 8-64 alphanumeric/dash chars).",
        )
    return sid


class SlidingWindowRateLimiter:
    """In-memory per-IP/session sliding window limiter to protect server-side LLM credits."""

    def __init__(self) -> None:
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: int = 3600) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        q = self._buckets[key]
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(
                status_code=429,
                detail=(
                    f"Rate limit exceeded ({limit} requests per hour). "
                    "Please wait a bit before trying again."
                ),
            )
        q.append(now)


rate_limiter = SlidingWindowRateLimiter()

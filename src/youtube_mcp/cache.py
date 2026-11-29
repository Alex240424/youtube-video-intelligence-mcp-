"""Thread-safe In-Memory TTL Cache (Task T-17, NFR-QUO-3, ADR-007)."""

from __future__ import annotations

import json
import threading
import time
from typing import Any, Dict, Optional, Tuple


class MemoryCache:
    """Thread-safe in-memory cache with per-item TTL expiration."""

    def __init__(self, default_ttl: float = 3600.0):
        self.default_ttl = default_ttl
        self._store: Dict[str, Tuple[float, Any]] = {}
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def _make_key(self, method: str, params: Any) -> str:
        """Create deterministic string key from method and parameters."""
        canonical_params = json.dumps(params, sort_keys=True, default=str)
        return f"{method}:{canonical_params}"

    def get(self, method: str, params: Any) -> Optional[Any]:
        """Retrieve cached value if present and unexpired."""
        key = self._make_key(method, params)
        now = time.time()

        with self._lock:
            if key in self._store:
                expires_at, value = self._store[key]
                if now < expires_at:
                    self.hits += 1
                    return value
                else:
                    # Expired
                    del self._store[key]

            self.misses += 1
            return None

    def set(self, method: str, params: Any, value: Any, ttl: Optional[float] = None) -> None:
        """Store value with specified or default TTL."""
        key = self._make_key(method, params)
        item_ttl = ttl if ttl is not None else self.default_ttl
        expires_at = time.time() + item_ttl

        with self._lock:
            self._store[key] = (expires_at, value)

    def clear(self) -> None:
        """Clear all cached entries."""
        with self._lock:
            self._store.clear()
            self.hits = 0
            self.misses = 0

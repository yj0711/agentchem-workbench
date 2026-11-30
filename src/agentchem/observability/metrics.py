"""In-process metrics: request counts, latency, tokens, retrieval stats."""
from __future__ import annotations

import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class Metrics:
    requests: int = 0
    total_tokens: int = 0
    latencies_ms: list[float] = field(default_factory=list)
    by_agent: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    def record(self, agent: str, latency_ms: float, tokens: int) -> None:
        self.requests += 1
        self.total_tokens += tokens
        self.latencies_ms.append(latency_ms)
        self.by_agent[agent] += 1

    def snapshot(self) -> dict[str, object]:
        lat = self.latencies_ms or [0.0]
        return {
            "requests": self.requests,
            "total_tokens": self.total_tokens,
            "latency_ms_p50": round(statistics.median(lat), 2),
            "latency_ms_p95": round(sorted(lat)[math.ceil(len(lat) * 0.95) - 1], 2),
            "latency_ms_mean": round(statistics.fmean(lat), 2),
            "by_agent": dict(self.by_agent),
        }

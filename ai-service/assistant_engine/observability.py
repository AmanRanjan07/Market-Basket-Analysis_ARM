"""Privacy-preserving in-memory observability metrics for Phase 8 Assistant Engine."""

from __future__ import annotations

from collections import Counter
from threading import Lock
from typing import Dict


class AssistantMetricsRecorder:
    """Tracks anonymized runtime counts and timings (no raw prompts, PII, or secrets)."""

    def __init__(self) -> None:
        self._lock = Lock()
        self.reset()

    def reset(self) -> None:
        self.total_requests = 0
        self.safety_blocked = 0
        self.fallback_count = 0
        self.intent_counts: Counter[str] = Counter()
        self.provider_counts: Counter[str] = Counter()
        self.tool_counts: Counter[str] = Counter()
        self.total_latency_ms = 0.0
        self.matched_ingredients_total = 0
        self.unmatched_ingredients_total = 0

    def record_request(
        self,
        *,
        intent: str,
        provider_mode: str,
        latency_ms: float,
        is_fallback: bool,
        safety_blocked: bool,
        tool_names: list[str],
        matched_count: int = 0,
        unmatched_count: int = 0,
    ) -> None:
        with self._lock:
            self.total_requests += 1
            self.intent_counts[intent] += 1
            self.provider_counts[provider_mode] += 1
            for name in tool_names:
                self.tool_counts[name] += 1
            if is_fallback:
                self.fallback_count += 1
            if safety_blocked:
                self.safety_blocked += 1
            self.total_latency_ms += max(0.0, latency_ms)
            self.matched_ingredients_total += matched_count
            self.unmatched_ingredients_total += unmatched_count

    def snapshot(self) -> Dict[str, object]:
        with self._lock:
            avg_latency = (
                round(self.total_latency_ms / self.total_requests, 2)
                if self.total_requests > 0
                else 0.0
            )
            return {
                "totalRequests": self.total_requests,
                "safetyBlockedCount": self.safety_blocked,
                "fallbackCount": self.fallback_count,
                "averageLatencyMs": avg_latency,
                "intentDistribution": dict(self.intent_counts),
                "providerDistribution": dict(self.provider_counts),
                "toolCallCounts": dict(self.tool_counts),
                "ingredientGrounding": {
                    "matched": self.matched_ingredients_total,
                    "unmatched": self.unmatched_ingredients_total,
                },
            }


metrics_recorder = AssistantMetricsRecorder()

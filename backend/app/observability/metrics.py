"""Métricas em memória, com snapshot JSON suficiente para o MVP."""

from collections import defaultdict
from threading import Lock

DEFAULTS = {
    "counters": {
        "privacy_entities_removed_total",
        "privacy_human_review_total",
        "llm_call_total",
        "llm_tokens_total",
        "llm_cost_usd_total",
        "llm_fallback_total",
        "constraint_violations_total",
        "simulation_status_total",
        "upload_rejected_total",
    },
    "histograms": {
        "privacy_gate_latency_ms",
        "llm_call_latency_ms",
        "simulation_duration_ms",
    },
    "gauges": {"sse_active_connections"},
}


class Metrics:
    def __init__(self):
        self._lock = Lock()
        self._counters = defaultdict(float)
        self._histograms = defaultdict(list)
        self._gauges = defaultdict(float)

    @staticmethod
    def _key(name: str, labels: dict | None) -> str:
        if not labels:
            return name
        suffix = ",".join(f"{key}={value}" for key, value in sorted(labels.items()))
        return f"{name}{{{suffix}}}"

    def inc(self, name: str, labels: dict | None = None, value: float = 1):
        key = self._key(name, labels)
        with self._lock:
            self._counters[key] += value

    def observe(self, name: str, value: float, labels: dict | None = None):
        key = self._key(name, labels)
        with self._lock:
            bucket = self._histograms[key]
            bucket.append(float(value))
            if len(bucket) > 1000:
                del bucket[: len(bucket) - 1000]

    def gauge_delta(self, name: str, delta: float, labels: dict | None = None):
        key = self._key(name, labels)
        with self._lock:
            self._gauges[key] += delta

    def set_gauge(self, name: str, value: float, labels: dict | None = None):
        key = self._key(name, labels)
        with self._lock:
            self._gauges[key] = value

    @staticmethod
    def _summary(values: list[float]) -> dict:
        ordered = sorted(values)
        count = len(ordered)
        if not count:
            return {"count": 0, "sum": 0.0, "mean": 0.0, "p50": 0.0, "p95": 0.0, "max": 0.0}

        def quantile(fraction: float) -> float:
            index = min(count - 1, max(0, int(round((count - 1) * fraction))))
            return ordered[index]

        return {
            "count": count,
            "sum": round(sum(ordered), 3),
            "mean": round(sum(ordered) / count, 3),
            "p50": round(quantile(0.5), 3),
            "p95": round(quantile(0.95), 3),
            "max": round(ordered[-1], 3),
        }

    def snapshot(self) -> dict:
        with self._lock:
            counters = dict(self._counters)
            histograms = {
                key: self._summary(values)
                for key, values in self._histograms.items()
            }
            gauges = {key: round(value, 3) for key, value in self._gauges.items()}
        for name in DEFAULTS["counters"]:
            counters.setdefault(name, 0.0)
        for name in DEFAULTS["gauges"]:
            gauges.setdefault(name, 0.0)
        return {
            "schema_version": "1.0",
            "counters": counters,
            "histograms": histograms,
            "gauges": gauges,
        }

    def reset(self):
        with self._lock:
            self._counters.clear()
            self._histograms.clear()
            self._gauges.clear()


metrics = Metrics()

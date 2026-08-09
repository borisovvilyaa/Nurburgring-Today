from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class Metrics:
    """In-process counters for cache and HTTP fetch observability."""

    ring_cache_hits: int = 0
    ring_cache_misses: int = 0
    weather_cache_hits: int = 0
    weather_cache_misses: int = 0
    forecast_cache_hits: int = 0
    forecast_cache_misses: int = 0
    ring_fetch_ok: int = 0
    ring_fetch_fail: int = 0
    weather_fetch_ok: int = 0
    weather_fetch_fail: int = 0
    forecast_fetch_ok: int = 0
    forecast_fetch_fail: int = 0
    ring_latency_sum: float = 0.0
    ring_latency_count: int = 0
    weather_latency_sum: float = 0.0
    weather_latency_count: int = 0
    forecast_latency_sum: float = 0.0
    forecast_latency_count: int = 0
    notify_sent: int = 0
    notify_fail: int = 0
    started_at: float = field(default_factory=time.time)

    def record_latency(self, kind: str, seconds: float) -> None:
        if kind == "ring":
            self.ring_latency_sum += seconds
            self.ring_latency_count += 1
        elif kind == "weather":
            self.weather_latency_sum += seconds
            self.weather_latency_count += 1
        elif kind == "forecast":
            self.forecast_latency_sum += seconds
            self.forecast_latency_count += 1

    def prometheus_text(self) -> str:
        lines = [
            "# HELP nurb_bot_up Bot process up",
            "# TYPE nurb_bot_up gauge",
            "nurb_bot_up 1",
            "# HELP nurb_bot_uptime_seconds Seconds since process start",
            "# TYPE nurb_bot_uptime_seconds gauge",
            f"nurb_bot_uptime_seconds {time.time() - self.started_at:.0f}",
            "# TYPE nurb_bot_cache_hits_total counter",
            f'nurb_bot_cache_hits_total{{source="ring"}} {self.ring_cache_hits}',
            f'nurb_bot_cache_hits_total{{source="weather"}} {self.weather_cache_hits}',
            f'nurb_bot_cache_hits_total{{source="forecast"}} {self.forecast_cache_hits}',
            "# TYPE nurb_bot_cache_misses_total counter",
            f'nurb_bot_cache_misses_total{{source="ring"}} {self.ring_cache_misses}',
            f'nurb_bot_cache_misses_total{{source="weather"}} {self.weather_cache_misses}',
            f'nurb_bot_cache_misses_total{{source="forecast"}} {self.forecast_cache_misses}',
            "# TYPE nurb_bot_fetch_ok_total counter",
            f'nurb_bot_fetch_ok_total{{source="ring"}} {self.ring_fetch_ok}',
            f'nurb_bot_fetch_ok_total{{source="weather"}} {self.weather_fetch_ok}',
            f'nurb_bot_fetch_ok_total{{source="forecast"}} {self.forecast_fetch_ok}',
            "# TYPE nurb_bot_fetch_fail_total counter",
            f'nurb_bot_fetch_fail_total{{source="ring"}} {self.ring_fetch_fail}',
            f'nurb_bot_fetch_fail_total{{source="weather"}} {self.weather_fetch_fail}',
            f'nurb_bot_fetch_fail_total{{source="forecast"}} {self.forecast_fetch_fail}',
            "# TYPE nurb_bot_notify_total counter",
            f'nurb_bot_notify_total{{result="ok"}} {self.notify_sent}',
            f'nurb_bot_notify_total{{result="fail"}} {self.notify_fail}',
        ]
        if self.ring_latency_count:
            avg = self.ring_latency_sum / self.ring_latency_count
            lines += [
                "# TYPE nurb_bot_fetch_latency_avg_seconds gauge",
                f'nurb_bot_fetch_latency_avg_seconds{{source="ring"}} {avg:.4f}',
            ]
        if self.weather_latency_count:
            avg = self.weather_latency_sum / self.weather_latency_count
            lines.append(f'nurb_bot_fetch_latency_avg_seconds{{source="weather"}} {avg:.4f}')
        if self.forecast_latency_count:
            avg = self.forecast_latency_sum / self.forecast_latency_count
            lines.append(f'nurb_bot_fetch_latency_avg_seconds{{source="forecast"}} {avg:.4f}')
        return "\n".join(lines) + "\n"


metrics = Metrics()

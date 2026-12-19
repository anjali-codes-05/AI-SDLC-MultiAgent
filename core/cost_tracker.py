from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

from core.providers.base import LLMResponse

log = logging.getLogger(__name__)

# ── Approximate cost per 1M tokens in USD (input, output) ────────────────────
_COST_TABLE: dict[str, dict[str, tuple[float, float]]] = {
    "openai": {
        "gpt-4.1": (2.0, 8.0),
        "gpt-4o": (2.5, 10.0),
        "gpt-4o-mini": (0.15, 0.60),
    },
    "anthropic": {
        "claude-sonnet-4-20250514": (3.0, 15.0),
        "claude-sonnet-4": (3.0, 15.0),
        "claude-haiku-3.5": (0.80, 4.0),
    },
    "gemini": {
        "gemini-2.5-flash": (0.075, 0.30),
        "gemini-2.5-pro": (1.25, 5.0),
    },
    "openrouter": {
        "*": (1.0, 3.0),
    },
    "ollama": {
        "*": (0.0, 0.0),
    },
}


def _estimate_cost(
    provider: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> float:
    """Estimate the USD cost of a single LLM call using the table above."""
    provider_rates = _COST_TABLE.get(provider, {})
    rates = provider_rates.get(model, provider_rates.get("*"))
    if rates is None:
        return 0.0
    input_rate, output_rate = rates
    cost = (prompt_tokens / 1_000_000) * input_rate
    cost += (completion_tokens / 1_000_000) * output_rate
    return cost


@dataclass
class MetricEntry:
    """A single recorded LLM call."""

    department: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    timestamp: float = 0.0


class CostTracker:
    """Tracks tokens, estimated cost, and latency across all LLM calls.

    Metrics are persisted to ``artifacts/metrics/`` as:
    - ``latest.json`` — full session data
    - ``report.csv``   — append-only CSV for spreadsheet analysis
    """

    def __init__(self, metrics_dir: str = "artifacts/metrics") -> None:
        self._metrics_dir = Path(metrics_dir)
        self._entries: list[MetricEntry] = []

    def record(self, department: str, response: LLMResponse) -> None:
        """Record a single LLM call."""
        cost = _estimate_cost(
            response.provider,
            response.model,
            response.prompt_tokens,
            response.completion_tokens,
        )
        entry = MetricEntry(
            department=department,
            model=response.model,
            provider=response.provider,
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            total_tokens=response.total_tokens,
            cost_usd=cost,
            latency_ms=response.latency_ms,
            timestamp=time.time(),
        )
        self._entries.append(entry)
        self._persist()

    def _persist(self) -> None:
        self._metrics_dir.mkdir(parents=True, exist_ok=True)

        # ── JSON snapshot ────────────────────────────────────────
        path = self._metrics_dir / "latest.json"
        data = {
            "entries": [asdict(e) for e in self._entries],
            "summary": self.summary(),
        }
        path.write_text(
            json.dumps(data, indent=2, default=str), encoding="utf-8"
        )

        # ── Append-only CSV ──────────────────────────────────────
        csv_path = self._metrics_dir / "report.csv"
        if not csv_path.is_file():
            csv_path.write_text(
                "department,provider,model,prompt_tokens,completion_tokens,"
                "total_tokens,cost_usd,latency_ms\n",
                encoding="utf-8",
            )

        e = self._entries[-1]
        with csv_path.open("a", encoding="utf-8") as fh:
            fh.write(
                f"{e.department},{e.provider},{e.model},"
                f"{e.prompt_tokens},{e.completion_tokens},"
                f"{e.total_tokens},{e.cost_usd:.6f},{e.latency_ms:.1f}\n"
            )

    def summary(self) -> dict[str, Any]:
        """Aggregate metrics across all recorded calls."""
        if not self._entries:
            return {"total_cost_usd": 0.0, "total_tokens": 0, "total_calls": 0}

        by_dept: dict[str, dict[str, float | int]] = {}
        for e in self._entries:
            dept = e.department
            if dept not in by_dept:
                by_dept[dept] = {"calls": 0, "cost_usd": 0.0, "tokens": 0}
            by_dept[dept]["calls"] += 1  # type: ignore[operator]
            by_dept[dept]["cost_usd"] += e.cost_usd  # type: ignore[operator]
            by_dept[dept]["tokens"] += e.total_tokens  # type: ignore[operator]

        return {
            "total_cost_usd": round(sum(e.cost_usd for e in self._entries), 6),
            "total_tokens": sum(e.total_tokens for e in self._entries),
            "total_calls": len(self._entries),
            "by_department": {
                dept: {
                    "calls": vals["calls"],
                    "cost_usd": round(vals["cost_usd"], 6),
                    "tokens": vals["tokens"],
                }
                for dept, vals in sorted(by_dept.items())
            },
        }

    @property
    def entries(self) -> list[MetricEntry]:
        """Return a copy of all recorded metric entries."""
        return list(self._entries)

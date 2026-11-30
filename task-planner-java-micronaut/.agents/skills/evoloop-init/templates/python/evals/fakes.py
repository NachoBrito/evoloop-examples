"""Deterministic fake client with fault injection for __DOMAIN_TITLE__ evaluations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FakeDomainClient:
    """TODO(domain): Replace with deterministic fixtures for your domain's external services."""

    fail_mode: str | None = None
    call_log: list[dict[str, Any]] = field(default_factory=list)

    def _check_faults(self) -> None:
        if self.fail_mode == "service_outage":
            raise RuntimeError("Simulated service outage.")

    def example_lookup(self, query: str) -> dict[str, Any]:
        self.call_log.append({"method": "example_lookup", "query": query})
        self._check_faults()
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Query cannot be empty.")
        return {"query": cleaned, "status": "ok"}

"""Deterministic fake client with fault injection for __DOMAIN_TITLE__ evaluations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from __PACKAGE__.client import DomainRecord


@dataclass
class Fake__DOMAIN_PASCAL__Client:
    """Deterministic test double implementing __DOMAIN_PASCAL__Client with fault injection."""

    fail_mode: str | None = None
    call_log: list[dict[str, Any]] = field(default_factory=list)

    def _check_faults(self) -> None:
        if self.fail_mode == "service_outage":
            raise RuntimeError("Simulated service outage.")

__PYTHON_FAKE_METHODS__

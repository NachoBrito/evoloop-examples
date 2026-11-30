"""External service client Protocol and runnable default stub for __DOMAIN_TITLE__."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class DomainRecord:
    """Immutable value object returned by __DOMAIN_TITLE__ client operations."""

    query: str
    status: str
    detail: str = ""


@runtime_checkable
class __DOMAIN_PASCAL__Client(Protocol):
    """Protocol hiding external APIs so evaluations can inject deterministic fakes."""

__PYTHON_PROTOCOL_METHODS__


class Default__DOMAIN_PASCAL__Client:
    """Runnable default client stub.

    TODO(domain): Replace stub responses with real external API / database calls.
    """

__PYTHON_STUB_METHODS__

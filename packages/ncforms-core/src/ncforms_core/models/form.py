"""Lightweight form model types."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FormReference:
    """Minimal reference to a form entity."""

    id: int
    title: str

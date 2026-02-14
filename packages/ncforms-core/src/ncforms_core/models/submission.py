"""Lightweight submission model types."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SubmissionReference:
    """Minimal reference to a submission entity."""

    id: int
    form_id: int
    user_id: str
    timestamp: int

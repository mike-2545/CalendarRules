"""Bounded, provider-ID-free diagnostics for one in-memory snapshot."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime

from .config_identity import configuration_fingerprint
from .models import CalendarConfig, CalendarEvent, CalendarSnapshot, SnapshotStatus
from .validation import validate_event


MAX_DIAGNOSTIC_EVENTS = 10
MAX_DIAGNOSTIC_TITLE_CHARS = 80


@dataclass(frozen=True)
class EventDiagnostic:
    """One sanitized event row with no provider or calendar identifier."""

    calendar_source: str
    start: datetime
    end: datetime
    all_day: bool
    cancelled: bool
    duplicate_count: int
    title: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class EventDiagnosticReport:
    """A bounded view of the current trusted in-memory event list."""

    status: str
    event_count: int = 0
    events: tuple[EventDiagnostic, ...] = field(default=(), repr=False)
    truncated: bool = False
    fetched_at: datetime | None = None


def _bounded_title(value: str) -> str:
    text = " ".join(value.split())
    return text[:MAX_DIAGNOSTIC_TITLE_CHARS] or "(untitled)"


def _source_alias(config: CalendarConfig, event: CalendarEvent) -> str | None:
    matches = [
        (len(calendar_id), index)
        for index, calendar_id in enumerate(config.calendar_ids, start=1)
        if event.event_id.startswith(calendar_id + ":")
    ]
    if not matches:
        return None
    return f"Calendar {max(matches)[1]}"


def diagnose_snapshot(
    config: CalendarConfig,
    snapshot: CalendarSnapshot | None,
    *,
    show_titles: bool,
    limit: int = MAX_DIAGNOSTIC_EVENTS,
) -> EventDiagnosticReport:
    """Return sanitized snapshot rows without network or provider identifiers."""

    if type(show_titles) is not bool or type(limit) is not int or not 1 <= limit <= 10:
        return EventDiagnosticReport("unavailable")
    if snapshot is None or snapshot.status is not SnapshotStatus.VALID:
        return EventDiagnosticReport("unavailable")

    try:
        if (
            snapshot.configuration_fingerprint != configuration_fingerprint(config)
            or snapshot.fetched_at is None
        ):
            return EventDiagnosticReport("unavailable")
        validated = tuple(validate_event(event) for event in snapshot.events)
        aliases = tuple(_source_alias(config, event) for event in validated)
    except Exception:
        return EventDiagnosticReport("unavailable")
    if any(alias is None for alias in aliases):
        return EventDiagnosticReport("unavailable")

    signatures = tuple(
        (event.title, event.start, event.end, event.all_day, event.cancelled)
        for event in validated
    )
    signature_counts = Counter(signatures)
    rows = [
        EventDiagnostic(
            calendar_source=alias or "",
            start=event.start,
            end=event.end,
            all_day=event.all_day,
            cancelled=event.cancelled,
            duplicate_count=signature_counts[signature],
            title=_bounded_title(event.title) if show_titles else None,
        )
        for event, alias, signature in zip(validated, aliases, signatures)
    ]
    rows.sort(
        key=lambda row: (
            row.start,
            row.end,
            row.calendar_source,
            row.title or "",
            row.all_day,
            row.cancelled,
        )
    )
    return EventDiagnosticReport(
        "available",
        event_count=len(rows),
        events=tuple(rows[:limit]),
        truncated=len(rows) > limit,
        fetched_at=snapshot.fetched_at,
    )

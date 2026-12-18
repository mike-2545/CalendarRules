"""Privacy and bounds tests for optional in-memory event diagnostics."""

from datetime import datetime, timedelta, timezone

from eisy_google_calendar.config_identity import configuration_fingerprint
from eisy_google_calendar.event_diagnostics import diagnose_snapshot
from eisy_google_calendar.models import (
    CalendarConfig,
    CalendarEvent,
    CalendarSnapshot,
    Rule,
    SnapshotStatus,
)


NOW = datetime(2026, 12, 16, 18, 0, tzinfo=timezone.utc)


def config() -> CalendarConfig:
    return CalendarConfig(
        calendar_ids=("private-primary", "private-group"),
        timezone="America/New_York",
        poll_seconds=60,
        rules=(Rule("rule", "pay", 39),),
    )


def snapshot(events: tuple[CalendarEvent, ...]) -> CalendarSnapshot:
    candidate = config()
    return CalendarSnapshot(
        SnapshotStatus.VALID,
        events,
        fetched_at=NOW,
        coverage_start=NOW - timedelta(minutes=1),
        coverage_end=NOW + timedelta(days=32),
        configuration_fingerprint=configuration_fingerprint(candidate),
    )


def test_diagnostics_hide_provider_ids_calendar_ids_locations_and_titles_by_default():
    event = CalendarEvent(
        "private-group:provider-secret",
        "Payroll Secret",
        NOW + timedelta(hours=1),
        NOW + timedelta(hours=2),
        location="Private Location",
    )

    report = diagnose_snapshot(config(), snapshot((event,)), show_titles=False)

    assert report.status == "available"
    assert report.event_count == 1
    assert report.events[0].calendar_source == "Calendar 2"
    assert report.events[0].title is None
    assert "private" not in repr(report).lower()
    assert "provider-secret" not in repr(report)
    assert "Payroll" not in repr(report)
    assert "Location" not in repr(report)


def test_diagnostics_titles_are_opt_in_bounded_and_duplicate_counts_are_sanitized():
    first = CalendarEvent(
        "private-primary:one",
        "  Pay\n" + "x" * 100,
        NOW + timedelta(hours=1),
        NOW + timedelta(hours=2),
    )
    second = CalendarEvent(
        "private-group:two",
        first.title,
        first.start,
        first.end,
    )

    report = diagnose_snapshot(
        config(), snapshot((second, first)), show_titles=True, limit=1
    )

    assert report.event_count == 2
    assert report.truncated is True
    assert len(report.events) == 1
    assert report.events[0].duplicate_count == 2
    assert report.events[0].title.startswith("Pay ")
    assert len(report.events[0].title) == 80
    assert "Pay" not in repr(report)


def test_diagnostics_fail_closed_for_wrong_identity_or_unmapped_source():
    event = CalendarEvent("other-calendar:event", "Pay", NOW, NOW + timedelta(hours=1))
    assert diagnose_snapshot(config(), snapshot((event,)), show_titles=False).status == "unavailable"

    wrong = CalendarSnapshot(
        SnapshotStatus.VALID,
        (),
        fetched_at=NOW,
        configuration_fingerprint="0" * 64,
    )
    assert diagnose_snapshot(config(), wrong, show_titles=False).status == "unavailable"

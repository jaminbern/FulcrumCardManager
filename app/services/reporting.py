"""Reporting schedule helpers."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable

from dateutil.relativedelta import relativedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ReportFrequency, ReportingProfile


FREQUENCY_TO_RELATIVEDELTA = {
    ReportFrequency.weekly: relativedelta(weeks=1),
    ReportFrequency.monthly: relativedelta(months=1),
    ReportFrequency.quarterly: relativedelta(months=3),
}


def calculate_next_run(profile: ReportingProfile, reference: datetime | None = None) -> datetime:
    """Return the next run timestamp for a reporting profile."""

    reference = reference or datetime.utcnow()
    if profile.next_run_at and profile.next_run_at > reference:
        return profile.next_run_at

    last = profile.last_run_at or reference
    delta = FREQUENCY_TO_RELATIVEDELTA[profile.frequency]
    next_run = last + delta

    details = profile.schedule_details or {}
    if profile.frequency in {ReportFrequency.monthly, ReportFrequency.quarterly}:
        day = int(details.get("day_of_month", 1))
        next_run = next_run.replace(day=1) + relativedelta(day=day)
    elif profile.frequency is ReportFrequency.weekly:
        weekday = details.get("weekday")
        if weekday is not None:
            weekday = int(weekday)
            days_ahead = (weekday - next_run.weekday()) % 7
            next_run = next_run + timedelta(days=days_ahead)

    if "hour" in details and "minute" in details:
        next_run = next_run.replace(hour=int(details["hour"]), minute=int(details["minute"]))

    return next_run


def refresh_next_runs(
    session: Session, profiles: Iterable[ReportingProfile] | None = None
) -> list[ReportingProfile]:
    """Recalculate ``next_run_at`` for the provided profiles (or all)."""

    if profiles is None:
        profiles = session.scalars(select(ReportingProfile)).all()
    updated: list[ReportingProfile] = []
    for profile in profiles:
        next_run = calculate_next_run(profile)
        if profile.next_run_at != next_run:
            profile.next_run_at = next_run
            updated.append(profile)
    if updated:
        session.flush()
    return updated


__all__ = ["calculate_next_run", "refresh_next_runs"]

from __future__ import annotations

from datetime import datetime

from app.database import get_engine, session_scope
from app.models import Base, ReportFrequency, ReportingProfile
from app.services.reporting import calculate_next_run


def setup_module(_: object) -> None:
    engine = get_engine("sqlite:///./test_reporting.db")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def teardown_module(_: object) -> None:
    engine = get_engine("sqlite:///./test_reporting.db")
    Base.metadata.drop_all(engine)


def _build_profile(**kwargs: object) -> ReportingProfile:
    defaults = dict(
        frequency=ReportFrequency.monthly,
        schedule_details={"day_of_month": 10, "hour": 9, "minute": 0},
    )
    defaults.update(kwargs)
    return ReportingProfile(**defaults)


def test_monthly_schedule_uses_day_of_month() -> None:
    profile = _build_profile(last_run_at=datetime(2024, 1, 10, 9, 0))
    next_run = calculate_next_run(profile, reference=datetime(2024, 1, 11))
    assert next_run.day == 10
    assert next_run.month == 2


def test_weekly_schedule_aligns_weekday() -> None:
    profile = _build_profile(
        frequency=ReportFrequency.weekly,
        schedule_details={"weekday": 2, "hour": 6, "minute": 0},
        last_run_at=datetime(2024, 2, 7),
    )
    next_run = calculate_next_run(profile, reference=datetime(2024, 2, 8))
    assert next_run.weekday() == 2
    assert next_run.hour == 6

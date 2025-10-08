from __future__ import annotations

from pathlib import Path

import pytest

from app.database import get_engine, session_scope
from app.models import Base
from app.services.configuration import resolve_configuration
from app.services.loader import load_yaml


def setup_module(_: object) -> None:
    engine = get_engine("sqlite:///./test_config.db")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with session_scope(engine) as session:
        load_yaml(session, Path("data/seed.yaml"))


def teardown_module(_: object) -> None:
    engine = get_engine("sqlite:///./test_config.db")
    Base.metadata.drop_all(engine)


def test_configuration_merge() -> None:
    engine = get_engine("sqlite:///./test_config.db")
    with session_scope(engine) as session:
        resolution = resolve_configuration(session, "ACME", "CARD_FULCRUM")
    assert resolution.effective_config["limits"]["daily_spend"] == 10000
    assert resolution.effective_config["fraud"]["risk_ruleset"] == "acme-premium"
    assert resolution.effective_config["cards"]["physical"] is True


def test_missing_client_raises_error() -> None:
    engine = get_engine("sqlite:///./test_config.db")
    with session_scope(engine) as session:
        with pytest.raises(ValueError):
            resolve_configuration(session, "UNKNOWN", "CARD_FULCRUM")

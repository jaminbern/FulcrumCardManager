"""Configuration helpers for client/product assignments."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Client,
    ClientProduct,
    ClientProductConfiguration,
    Product,
    ProductBaselineConfiguration,
)


@dataclass
class ConfigurationResolution:
    """Represents the effective configuration for a client/product."""

    client: Client
    product: Product
    baseline: ProductBaselineConfiguration | None
    overrides: list[ClientProductConfiguration]
    effective_config: dict[str, Any]
    resolved_at: datetime


def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Deep-merge two dictionaries without mutating inputs."""

    result: dict[str, Any] = {**base}
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


def resolve_configuration(
    session: Session, client_code: str, product_code: str
) -> ConfigurationResolution:
    """Return the effective configuration for ``client_code`` and ``product_code``."""

    client = session.scalar(select(Client).where(Client.code == client_code))
    if not client:
        raise ValueError(f"Client '{client_code}' not found")

    product = session.scalar(select(Product).where(Product.code == product_code))
    if not product:
        raise ValueError(f"Product '{product_code}' not found")

    client_product = session.scalar(
        select(ClientProduct)
        .where(ClientProduct.client_id == client.id)
        .where(ClientProduct.product_id == product.id)
    )
    if not client_product:
        raise ValueError(
            f"Client '{client_code}' is not subscribed to product '{product_code}'"
        )

    baseline = session.scalar(
        select(ProductBaselineConfiguration)
        .where(ProductBaselineConfiguration.product_id == product.id)
        .where(ProductBaselineConfiguration.is_active.is_(True))
        .order_by(ProductBaselineConfiguration.created_at.desc())
    )
    baseline_config: dict[str, Any] = baseline.config if baseline else {}

    overrides = list(
        session.scalars(
            select(ClientProductConfiguration)
            .where(ClientProductConfiguration.client_product_id == client_product.id)
            .where(ClientProductConfiguration.is_active.is_(True))
            .order_by(ClientProductConfiguration.created_at)
        )
    )

    effective = baseline_config
    for override in overrides:
        effective = _merge_dicts(effective, override.overrides)

    return ConfigurationResolution(
        client=client,
        product=product,
        baseline=baseline,
        overrides=overrides,
        effective_config=effective,
        resolved_at=datetime.utcnow(),
    )


__all__ = ["resolve_configuration", "ConfigurationResolution"]

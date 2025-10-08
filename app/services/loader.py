"""Data loading utilities for seeding the database."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Client,
    ClientProduct,
    ClientProductConfiguration,
    IntegrationEndpoint,
    IntegrationType,
    Product,
    ProductBaselineConfiguration,
    ReportFrequency,
    ReportingProfile,
    SupportAgreement,
    SupportTier,
)


def _get_or_create_product(session: Session, payload: dict[str, Any]) -> Product:
    product = session.scalar(select(Product).where(Product.code == payload["code"]))
    if not product:
        product = Product(
            code=payload["code"],
            name=payload.get("name", payload["code"].title()),
            description=payload.get("description"),
            lifecycle_status=payload.get("lifecycle_status", "active"),
            latest_version=payload.get("latest_version"),
        )
        session.add(product)
        session.flush()
    return product


def _create_baselines(session: Session, product: Product, baselines: list[dict[str, Any]]):
    if not baselines:
        return
    for baseline_data in baselines:
        baseline = ProductBaselineConfiguration(
            product_id=product.id,
            version=baseline_data["version"],
            config=baseline_data["config"],
            is_active=baseline_data.get("is_active", True),
        )
        session.add(baseline)


def _get_or_create_client(session: Session, payload: dict[str, Any]) -> Client:
    client = session.scalar(select(Client).where(Client.code == payload["code"]))
    if not client:
        client = Client(
            code=payload["code"],
            name=payload["name"],
            industry=payload.get("industry"),
            timezone=payload.get("timezone", "UTC"),
            status=payload.get("status", "active"),
            notes=payload.get("notes"),
        )
        session.add(client)
        session.flush()
    return client


def _ensure_support_agreement(session: Session, client: Client, payload: dict[str, Any]):
    tier = SupportTier(payload.get("tier", SupportTier.standard))
    agreement = SupportAgreement(
        client_id=client.id,
        tier=tier,
        hours_of_operation=payload.get("hours_of_operation"),
        response_time_sla_minutes=payload.get("response_time_sla_minutes", 60),
        resolution_time_sla_minutes=payload.get("resolution_time_sla_minutes", 240),
        escalation_contacts=payload.get("escalation_contacts"),
    )
    session.add(agreement)


def _create_client_product(
    session: Session, client: Client, product: Product, payload: dict[str, Any]
) -> ClientProduct:
    client_product = session.scalar(
        select(ClientProduct)
        .where(ClientProduct.client_id == client.id)
        .where(ClientProduct.product_id == product.id)
    )
    if not client_product:
        support_tier = payload.get("support_tier")
        support_tier = SupportTier(support_tier) if support_tier else SupportTier.standard
        client_product = ClientProduct(
            client_id=client.id,
            product_id=product.id,
            status=payload.get("status", "active"),
            support_tier=support_tier,
            go_live_date=payload.get("go_live_date"),
            renewal_date=payload.get("renewal_date"),
        )
        session.add(client_product)
        session.flush()
    return client_product


def _create_configuration_overrides(
    session: Session, client_product: ClientProduct, overrides: list[dict[str, Any]]
):
    for override in overrides:
        session.add(
            ClientProductConfiguration(
                client_product_id=client_product.id,
                name=override["name"],
                overrides=override["overrides"],
                is_active=override.get("is_active", True),
            )
        )


def _create_reporting_profiles(
    session: Session, client_product: ClientProduct, reporting: list[dict[str, Any]]
):
    for report in reporting:
        profile = ReportingProfile(
            client_product_id=client_product.id,
            name=report["name"],
            frequency=ReportFrequency(report.get("frequency", ReportFrequency.monthly)),
            delivery_channel=report.get("delivery_channel", "email"),
            format=report.get("format", "pdf"),
            recipients=report.get("recipients", []),
            schedule_details=report.get("schedule_details"),
            next_run_at=report.get("next_run_at"),
        )
        session.add(profile)


def _create_integrations(
    session: Session, client: Client, integrations: list[dict[str, Any]]
):
    for integration in integrations:
        endpoint = IntegrationEndpoint(
            client_id=client.id,
            integration_type=IntegrationType(integration["integration_type"]),
            name=integration["name"],
            endpoint_uri=integration["endpoint_uri"],
            auth_method=integration.get("auth_method", "token"),
            credentials=integration.get("credentials"),
            is_active=integration.get("is_active", True),
        )
        session.add(endpoint)


def load_yaml(session: Session, path: Path) -> None:
    """Seed the database using the YAML payload at ``path``."""

    payload = yaml.safe_load(path.read_text())
    for product_payload in payload.get("products", []):
        product = _get_or_create_product(session, product_payload)
        _create_baselines(session, product, product_payload.get("baselines", []))

    session.flush()

    for client_payload in payload.get("clients", []):
        client = _get_or_create_client(session, client_payload)
        if "support_agreement" in client_payload:
            _ensure_support_agreement(session, client, client_payload["support_agreement"])

        for product_payload in client_payload.get("products", []):
            product = session.scalar(
                select(Product).where(Product.code == product_payload["product_code"])
            )
            if not product:
                raise ValueError(
                    f"Product '{product_payload['product_code']}' referenced by client '{client.code}' is not defined"
                )
            client_product = _create_client_product(session, client, product, product_payload)
            _create_configuration_overrides(
                session, client_product, product_payload.get("configurations", [])
            )
            _create_reporting_profiles(
                session, client_product, product_payload.get("reporting", [])
            )

        _create_integrations(session, client, client_payload.get("integrations", []))

    session.flush()


__all__ = ["load_yaml"]

"""ORM models describing the Fulcrum Card Manager domain."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SupportTier(enum.StrEnum):
    standard = "standard"
    gold = "gold"
    platinum = "platinum"


class ReportFrequency(enum.StrEnum):
    weekly = "weekly"
    monthly = "monthly"
    quarterly = "quarterly"


class IntegrationType(enum.StrEnum):
    sftp = "sftp"
    api = "api"
    email = "email"


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    industry: Mapped[str | None]
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    status: Mapped[str] = mapped_column(String(50), default="active")
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    support_agreements: Mapped[list["SupportAgreement"]] = relationship(
        back_populates="client", cascade="all, delete-orphan"
    )
    products: Mapped[list["ClientProduct"]] = relationship(
        back_populates="client", cascade="all, delete-orphan"
    )
    integrations: Mapped[list["IntegrationEndpoint"]] = relationship(
        back_populates="client", cascade="all, delete-orphan"
    )


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    lifecycle_status: Mapped[str] = mapped_column(String(50), default="active")
    latest_version: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    baselines: Mapped[list["ProductBaselineConfiguration"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    client_products: Mapped[list["ClientProduct"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )


class ProductBaselineConfiguration(Base):
    __tablename__ = "product_baseline_configurations"
    __table_args__ = (Index("ix_product_baseline_active", "product_id", "is_active"),)

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    config: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    product: Mapped[Product] = relationship(back_populates="baselines")


class ClientProduct(Base):
    __tablename__ = "client_products"
    __table_args__ = (
        UniqueConstraint("client_id", "product_id", name="uix_client_product"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="active")
    support_tier: Mapped[SupportTier] = mapped_column(
        Enum(SupportTier, native_enum=False), default=SupportTier.standard
    )
    go_live_date: Mapped[datetime | None]
    renewal_date: Mapped[datetime | None]

    client: Mapped[Client] = relationship(back_populates="products")
    product: Mapped[Product] = relationship(back_populates="client_products")
    configurations: Mapped[list["ClientProductConfiguration"]] = relationship(
        back_populates="client_product", cascade="all, delete-orphan"
    )
    reporting_profiles: Mapped[list["ReportingProfile"]] = relationship(
        back_populates="client_product", cascade="all, delete-orphan"
    )


class ClientProductConfiguration(Base):
    __tablename__ = "client_product_configurations"
    __table_args__ = (
        Index(
            "ix_client_config_active", "client_product_id", "is_active", "created_at"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    client_product_id: Mapped[str] = mapped_column(
        ForeignKey("client_products.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    overrides: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    client_product: Mapped[ClientProduct] = relationship(back_populates="configurations")


class SupportAgreement(Base):
    __tablename__ = "support_agreements"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), nullable=False)
    tier: Mapped[SupportTier] = mapped_column(
        Enum(SupportTier, native_enum=False), default=SupportTier.standard
    )
    start_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    end_date: Mapped[datetime | None]
    hours_of_operation: Mapped[str | None] = mapped_column(String(255))
    response_time_sla_minutes: Mapped[int] = mapped_column(Integer, default=60)
    resolution_time_sla_minutes: Mapped[int] = mapped_column(Integer, default=240)
    escalation_contacts: Mapped[list[str] | None] = mapped_column(JSON)

    client: Mapped[Client] = relationship(back_populates="support_agreements")
    interactions: Mapped[list["SupportInteraction"]] = relationship(
        back_populates="support_agreement", cascade="all, delete-orphan"
    )


class SupportInteraction(Base):
    __tablename__ = "support_interactions"
    __table_args__ = (
        Index("ix_support_interaction", "support_agreement_id", "occurred_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    support_agreement_id: Mapped[str] = mapped_column(
        ForeignKey("support_agreements.id"), nullable=False
    )
    client_product_id: Mapped[str | None] = mapped_column(
        ForeignKey("client_products.id"), nullable=True
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    summary: Mapped[str] = mapped_column(Text)
    interaction_type: Mapped[str] = mapped_column(String(50))
    outcome: Mapped[str | None] = mapped_column(String(255))
    effort_hours: Mapped[float] = mapped_column(Numeric(10, 2), default=0)

    support_agreement: Mapped[SupportAgreement] = relationship(
        back_populates="interactions"
    )
    client_product: Mapped[ClientProduct | None] = relationship()


class ReportingProfile(Base):
    __tablename__ = "reporting_profiles"
    __table_args__ = (
        UniqueConstraint(
            "client_product_id",
            "name",
            name="uix_reporting_profile",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    client_product_id: Mapped[str] = mapped_column(
        ForeignKey("client_products.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    frequency: Mapped[ReportFrequency] = mapped_column(
        Enum(ReportFrequency, native_enum=False), default=ReportFrequency.monthly
    )
    delivery_channel: Mapped[str] = mapped_column(String(50), default="email")
    format: Mapped[str] = mapped_column(String(50), default="pdf")
    recipients: Mapped[list[str]] = mapped_column(JSON, default=list)
    schedule_details: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    last_run_at: Mapped[datetime | None]
    next_run_at: Mapped[datetime | None]

    client_product: Mapped[ClientProduct] = relationship(back_populates="reporting_profiles")
    report_runs: Mapped[list["ReportRun"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )


class ReportRun(Base):
    __tablename__ = "report_runs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    profile_id: Mapped[str] = mapped_column(ForeignKey("reporting_profiles.id"))
    run_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(50), default="success")
    artifact_uri: Mapped[str | None] = mapped_column(String(255))
    metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    profile: Mapped[ReportingProfile] = relationship(back_populates="report_runs")


class IntegrationEndpoint(Base):
    __tablename__ = "integration_endpoints"
    __table_args__ = (
        Index("ix_integration_client_type", "client_id", "integration_type"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), nullable=False)
    integration_type: Mapped[IntegrationType] = mapped_column(
        Enum(IntegrationType, native_enum=False), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    endpoint_uri: Mapped[str] = mapped_column(String(255), nullable=False)
    auth_method: Mapped[str] = mapped_column(String(50), default="token")
    credentials: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    client: Mapped[Client] = relationship(back_populates="integrations")
    runs: Mapped[list["IntegrationRun"]] = relationship(
        back_populates="endpoint", cascade="all, delete-orphan"
    )


class IntegrationRun(Base):
    __tablename__ = "integration_runs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    endpoint_id: Mapped[str] = mapped_column(ForeignKey("integration_endpoints.id"))
    product_id: Mapped[str | None] = mapped_column(ForeignKey("products.id"))
    run_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(50), default="success")
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    endpoint: Mapped[IntegrationEndpoint] = relationship(back_populates="runs")
    product: Mapped[Product | None] = relationship()


class IntegrationEvent(Base):
    __tablename__ = "integration_events"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    run_id: Mapped[str] = mapped_column(ForeignKey("integration_runs.id"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    level: Mapped[str] = mapped_column(String(20), default="info")
    message: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    run: Mapped[IntegrationRun] = relationship(backref="events")


__all__ = [
    "Base",
    "Client",
    "Product",
    "ProductBaselineConfiguration",
    "ClientProduct",
    "ClientProductConfiguration",
    "SupportAgreement",
    "SupportInteraction",
    "ReportingProfile",
    "ReportRun",
    "IntegrationEndpoint",
    "IntegrationRun",
    "IntegrationEvent",
    "SupportTier",
    "ReportFrequency",
    "IntegrationType",
]

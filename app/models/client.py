import uuid
from datetime import datetime
from sqlalchemy import String, Text, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    # Platform credentials (stored encrypted in production)
    instagram_page_id: Mapped[str | None] = mapped_column(String(100))
    whatsapp_phone_number_id: Mapped[str | None] = mapped_column(String(100))

    # Brand/tone configuration passed into every agent call
    # Expected keys: tone, brand_name, order_system, order_api_url, etc.
    config: Mapped[dict] = mapped_column(JSON, default=dict)

    # Vector store namespace: "client_{slug}" — one per client, never shared
    catalog_namespace: Mapped[str] = mapped_column(String(150), nullable=False)

    # Escalation contacts
    owner_email: Mapped[str | None] = mapped_column(String(255))
    slack_webhook_url: Mapped[str | None] = mapped_column(Text)

    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<Client id={self.id} slug={self.slug}>"

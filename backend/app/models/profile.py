import enum
from datetime import datetime

from sqlalchemy import ForeignKey, String, Integer, Text, DateTime, Enum, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DeliveryChannel(str, enum.Enum):
    TELEGRAM = "telegram"
    WEB = "web"
    BOTH = "both"


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)

    business_name: Mapped[str] = mapped_column(String(500))
    business_description: Mapped[str] = mapped_column(Text, default="")
    business_sector: Mapped[str] = mapped_column(String(255))
    products_services: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    target_regions: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    max_distance_km: Mapped[int | None] = mapped_column(Integer, nullable=True)

    target_customer_types: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    priority_industries: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    excluded_industries: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    min_order_amount: Mapped[int | None] = mapped_column(nullable=True)
    max_order_amount: Mapped[int | None] = mapped_column(nullable=True)
    min_volume: Mapped[str | None] = mapped_column(String(255), nullable=True)
    max_volume: Mapped[str | None] = mapped_column(String(255), nullable=True)

    keywords: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    stop_words: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    excluded_tender_types: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    relevance_signals: Mapped[str | None] = mapped_column(Text, nullable=True)
    irrelevance_signals: Mapped[str | None] = mapped_column(Text, nullable=True)

    min_execution_days: Mapped[int | None] = mapped_column(nullable=True)
    max_submission_days: Mapped[int | None] = mapped_column(nullable=True)

    delivery_channel: Mapped[DeliveryChannel] = mapped_column(
        Enum(DeliveryChannel), default=DeliveryChannel.BOTH
    )

    monitoring_schedule: Mapped[str] = mapped_column(String(100), default="09:00,18:00")

    is_complete: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="profile")

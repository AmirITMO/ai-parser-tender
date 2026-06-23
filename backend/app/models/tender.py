import enum
from datetime import datetime

from sqlalchemy import ForeignKey, String, Integer, Text, DateTime, Enum, Float, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class TenderStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    SUSPENDED = "suspended"


class UserTenderStatus(str, enum.Enum):
    NEW = "new"
    VIEWED = "viewed"
    INTERESTED = "interested"
    IN_PROGRESS = "in_progress"
    NOT_SUITABLE = "not_suitable"
    ARCHIVED = "archived"
    NEEDS_CLARIFICATION = "needs_clarification"
    MISSED_DEADLINE = "missed_deadline"
    UPDATED = "updated"
    NOT_INTERESTED = "not_interested"


class RelevanceLevel(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    EXCLUDED = "excluded"


class Tender(Base):
    __tablename__ = "tenders"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    external_id: Mapped[str] = mapped_column(String(255), index=True)
    url: Mapped[str] = mapped_column(String(2000))

    title: Mapped[str] = mapped_column(Text)
    title_normalized: Mapped[str] = mapped_column(Text, index=True)
    customer_name: Mapped[str] = mapped_column(String(500), default="")
    customer_inn: Mapped[str | None] = mapped_column(String(20), nullable=True)

    budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    publication_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    region: Mapped[str] = mapped_column(String(255), default="")
    delivery_location: Mapped[str | None] = mapped_column(String(500), nullable=True)

    procurement_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    law_basis: Mapped[str | None] = mapped_column(String(100), nullable=True)
    submission_method: Mapped[str | None] = mapped_column(String(255), nullable=True)

    tender_status: Mapped[TenderStatus] = mapped_column(
        Enum(TenderStatus), default=TenderStatus.ACTIVE
    )

    quantity: Mapped[str | None] = mapped_column(String(255), nullable=True)

    record_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    update_description: Mapped[str | None] = mapped_column(Text, nullable=True)

    source: Mapped["Source"] = relationship(back_populates="tenders")
    evaluation: Mapped["TenderEvaluation | None"] = relationship(
        back_populates="tender", uselist=False
    )
    user_statuses: Mapped[list["TenderUserStatus"]] = relationship(back_populates="tender")


class TenderEvaluation(Base):
    __tablename__ = "tender_evaluations"

    id: Mapped[int] = mapped_column(primary_key=True)
    tender_id: Mapped[int] = mapped_column(ForeignKey("tenders.id", ondelete="CASCADE"), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))

    score: Mapped[int] = mapped_column(Integer)
    relevance_level: Mapped[RelevanceLevel] = mapped_column(Enum(RelevanceLevel))
    explanation: Mapped[str] = mapped_column(Text)
    risks: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str] = mapped_column(String(50))

    ai_model: Mapped[str] = mapped_column(String(100))
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    tender: Mapped["Tender"] = relationship(back_populates="evaluation")


class TenderUserStatus(Base):
    __tablename__ = "tender_user_statuses"

    id: Mapped[int] = mapped_column(primary_key=True)
    tender_id: Mapped[int] = mapped_column(ForeignKey("tenders.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    status: Mapped[UserTenderStatus] = mapped_column(
        Enum(UserTenderStatus), default=UserTenderStatus.NEW
    )
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    tender: Mapped["Tender"] = relationship(back_populates="user_statuses")

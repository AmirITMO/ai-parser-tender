from datetime import datetime

from pydantic import BaseModel

from app.models.tender import TenderStatus, UserTenderStatus, RelevanceLevel


class TenderResponse(BaseModel):
    id: int
    external_id: str
    url: str
    title: str
    customer_name: str
    customer_inn: str | None
    budget: float | None
    deadline: datetime | None
    publication_date: datetime | None
    region: str
    delivery_location: str | None
    procurement_type: str | None
    law_basis: str | None
    submission_method: str | None
    tender_status: TenderStatus
    quantity: str | None
    source_name: str | None = None
    score: int | None = None
    relevance_level: RelevanceLevel | None = None
    explanation: str | None = None
    risks: str | None = None
    recommendation: str | None = None
    user_status: UserTenderStatus | None = None
    is_update: bool = False
    update_description: str | None = None

    model_config = {"from_attributes": True}


class TenderListResponse(BaseModel):
    items: list[TenderResponse]
    total: int
    page: int
    size: int


class TenderStatusUpdate(BaseModel):
    status: UserTenderStatus
    comment: str | None = None

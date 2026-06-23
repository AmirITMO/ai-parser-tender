from pydantic import BaseModel

from app.models.profile import DeliveryChannel


class ProfileCreate(BaseModel):
    business_name: str
    business_description: str = ""
    business_sector: str
    products_services: list[str]
    target_regions: list[str]
    max_distance_km: int | None = None
    target_customer_types: list[str]
    priority_industries: list[str] = []
    excluded_industries: list[str] = []
    min_order_amount: int | None = None
    max_order_amount: int | None = None
    min_volume: str | None = None
    max_volume: str | None = None
    keywords: list[str]
    stop_words: list[str] = []
    excluded_tender_types: list[str] = []
    relevance_signals: str | None = None
    irrelevance_signals: str | None = None
    min_execution_days: int | None = None
    max_submission_days: int | None = None
    delivery_channel: DeliveryChannel = DeliveryChannel.BOTH
    monitoring_schedule: str = "09:00,18:00"


class ProfileUpdate(ProfileCreate):
    pass


class ProfileResponse(ProfileCreate):
    id: int
    user_id: int
    is_complete: bool

    model_config = {"from_attributes": True}

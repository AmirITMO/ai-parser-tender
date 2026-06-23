from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.profile import UserProfile
from app.schemas.profile import ProfileCreate, ProfileUpdate, ProfileResponse

router = APIRouter()

REQUIRED_FIELDS = [
    "business_name", "business_sector", "products_services",
    "target_regions", "keywords", "target_customer_types", "delivery_channel",
]


def check_completeness(data: dict) -> bool:
    for f in REQUIRED_FIELDS:
        val = data.get(f)
        if val is None or val == "" or val == []:
            return False
    return True


@router.post("/", response_model=ProfileResponse, status_code=201)
async def create_profile(
    data: ProfileCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.profile:
        raise HTTPException(status_code=400, detail="Profile already exists")
    profile = UserProfile(user_id=user.id, **data.model_dump())
    profile.is_complete = check_completeness(data.model_dump())
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.get("/me", response_model=ProfileResponse)
async def get_my_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return user.profile


@router.put("/me", response_model=ProfileResponse)
async def update_profile(
    data: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    for key, value in data.model_dump().items():
        setattr(user.profile, key, value)
    user.profile.is_complete = check_completeness(data.model_dump())
    await db.commit()
    await db.refresh(user.profile)
    return user.profile

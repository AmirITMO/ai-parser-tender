from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.source import Source

router = APIRouter()


@router.get("/")
async def list_sources(
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Source).order_by(Source.name))
    sources = result.scalars().all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "type": s.source_type,
            "url": s.url,
            "is_active": s.is_active,
            "last_successful_run": s.last_successful_run,
            "last_error": s.last_error,
        }
        for s in sources
    ]

from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.pipeline import run_monitoring_pipeline

router = APIRouter()


@router.post("/run")
async def trigger_monitoring(
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    background_tasks.add_task(run_monitoring_pipeline, user.id, "manual")
    return {"status": "monitoring_started", "message": "Мониторинг запущен"}

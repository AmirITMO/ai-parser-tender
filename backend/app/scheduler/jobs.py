from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import async_session
from app.core.logging import logger
from app.models.user import User
from app.models.profile import UserProfile
from app.services.pipeline import run_monitoring_pipeline

scheduler = AsyncIOScheduler()


async def scheduled_monitoring():
    async with async_session() as db:
        result = await db.execute(
            select(User)
            .join(UserProfile)
            .where(UserProfile.is_complete == True)
            .options(selectinload(User.profile))
        )
        users = result.scalars().all()

    for user in users:
        try:
            await run_monitoring_pipeline(user.id, "schedule")
        except Exception as e:
            logger.error("scheduled_monitoring_error", user_id=user.id, error=str(e))


def start_scheduler():
    from app.core.config import settings

    scheduler.add_job(
        scheduled_monitoring,
        "interval",
        hours=settings.default_monitoring_interval_hours,
        id="monitoring",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("scheduler_started", interval_hours=settings.default_monitoring_interval_hours)


def stop_scheduler():
    scheduler.shutdown(wait=False)

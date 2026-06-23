from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import async_session
from app.core.logging import logger
from app.models.user import User
from app.models.profile import UserProfile
from app.models.source import Source
from app.models.tender import Tender, TenderEvaluation, TenderUserStatus, UserTenderStatus
from app.models.monitoring import MonitoringRun, SourceError, AIRequestLog
from app.sources.base import BaseSource, RawTender
from app.sources.rostender import RostenderSource
from app.sources.bicotender import BicoTenderSource
from app.sources.eis import EISSource
from app.sources.caterme import CaterMeSource
from app.ai.evaluator import TenderEvaluatorAI
from app.dedup.deduplicator import Deduplicator, normalize_title, compute_hash


SOURCE_CLASSES: dict[str, type[BaseSource]] = {
    "Rostender": RostenderSource,
    "BicoTender": BicoTenderSource,
    "EIS": EISSource,
    "CaterMe": CaterMeSource,
}


async def run_monitoring_pipeline(user_id: int, triggered_by: str = "schedule"):
    async with async_session() as db:
        user = await db.get(User, user_id, options=[selectinload(User.profile)])
        if not user or not user.profile or not user.profile.is_complete:
            logger.warning("pipeline_skip_no_profile", user_id=user_id)
            return

        profile = user.profile

        run = MonitoringRun(user_id=user_id, triggered_by=triggered_by)
        db.add(run)
        await db.flush()

        sources = (await db.execute(select(Source).where(Source.is_active == True))).scalars().all()
        run.sources_total = len(sources)

        all_raw: list[tuple[RawTender, Source]] = []

        for source in sources:
            cls = SOURCE_CLASSES.get(source.name)
            if not cls:
                continue
            parser = cls()
            try:
                raw_tenders = await parser.safe_search(
                    keywords=profile.keywords,
                    regions=profile.target_regions,
                )
                for rt in raw_tenders:
                    rt.source_name = source.name
                    all_raw.append((rt, source))

                source.last_successful_run = datetime.now(timezone.utc)
                source.last_error = None
                run.sources_success += 1
            except Exception as e:
                run.sources_failed += 1
                source.last_error = str(e)
                source.last_error_at = datetime.now(timezone.utc)
                db.add(SourceError(
                    source_id=source.id,
                    monitoring_run_id=run.id,
                    error_type=type(e).__name__,
                    error_message=str(e),
                ))
                logger.error("pipeline_source_error", source=source.name, error=str(e))
            finally:
                await parser.close()

        run.tenders_found = len(all_raw)

        dedup = Deduplicator(db)
        evaluator = TenderEvaluatorAI()
        new_tenders = []

        for raw, source in all_raw:
            check = await dedup.check(raw, source.name, source_id=source.id)

            if check["type"] == "exact_duplicate":
                continue

            if check["type"] == "updated":
                existing = check["existing"]
                existing.last_updated_at = datetime.now(timezone.utc)
                existing.update_description = check["changes"]
                existing.record_hash = check["hash"]
                run.tenders_updated += 1

                status = TenderUserStatus(
                    tender_id=existing.id,
                    user_id=user_id,
                    status=UserTenderStatus.UPDATED,
                )
                db.add(status)
                new_tenders.append(existing)
                continue

            tender = Tender(
                source_id=source.id,
                external_id=raw.external_id,
                url=raw.url,
                title=raw.title,
                title_normalized=normalize_title(raw.title),
                customer_name=raw.customer_name,
                customer_inn=raw.customer_inn,
                budget=raw.budget,
                deadline=raw.deadline,
                publication_date=raw.publication_date,
                region=raw.region,
                delivery_location=raw.delivery_location,
                procurement_type=raw.procurement_type,
                law_basis=raw.law_basis,
                submission_method=raw.submission_method,
                quantity=raw.quantity,
                record_hash=check["hash"],
            )

            if check["type"] == "probable_duplicate":
                tender.update_description = "Возможный дубль из другого источника"

            db.add(tender)
            await db.flush()

            ev_result = await evaluator.evaluate(raw, profile)

            evaluation = TenderEvaluation(
                tender_id=tender.id,
                user_id=user_id,
                score=ev_result["score"],
                relevance_level=ev_result["relevance_level"],
                explanation=ev_result["explanation"],
                risks=ev_result.get("risks"),
                recommendation=ev_result["recommendation"],
                ai_model=ev_result["ai_model"],
                tokens_used=ev_result["tokens_used"],
                estimated_cost=ev_result["estimated_cost"],
            )
            db.add(evaluation)

            db.add(AIRequestLog(
                model=ev_result["ai_model"],
                tokens_input=ev_result["tokens_used"],
                tokens_output=0,
                estimated_cost=ev_result["estimated_cost"],
                request_type="tender_evaluation",
            ))

            status = TenderUserStatus(
                tender_id=tender.id,
                user_id=user_id,
                status=UserTenderStatus.NEW,
            )
            db.add(status)

            run.tenders_new += 1
            if ev_result["score"] >= 10:
                new_tenders.append(tender)

        run.tenders_shown = len(new_tenders)
        run.finished_at = datetime.now(timezone.utc)
        await db.commit()

        logger.info(
            "pipeline_complete",
            user_id=user_id,
            found=run.tenders_found,
            new=run.tenders_new,
            shown=run.tenders_shown,
            updated=run.tenders_updated,
        )

        from app.notifications.telegram import notify_new_tenders, notify_no_results

        if new_tenders:
            await notify_new_tenders(user, new_tenders)
        elif triggered_by == "manual":
            await notify_no_results(user)

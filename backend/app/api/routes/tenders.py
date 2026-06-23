from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.tender import (
    Tender, TenderEvaluation, TenderUserStatus, UserTenderStatus, RelevanceLevel,
)
from app.schemas.tender import TenderResponse, TenderListResponse, TenderStatusUpdate

router = APIRouter()


@router.get("/", response_model=TenderListResponse)
async def list_tenders(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    relevance: RelevanceLevel | None = None,
    status: UserTenderStatus | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(Tender)
        .join(TenderEvaluation)
        .where(TenderEvaluation.user_id == user.id)
        .where(TenderEvaluation.relevance_level != RelevanceLevel.EXCLUDED)
        .options(joinedload(Tender.evaluation), joinedload(Tender.source))
    )
    if relevance:
        query = query.where(TenderEvaluation.relevance_level == relevance)
    if status:
        query = query.join(TenderUserStatus).where(
            TenderUserStatus.user_id == user.id,
            TenderUserStatus.status == status,
        )

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    query = query.order_by(TenderEvaluation.score.desc())
    query = query.offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    tenders = result.scalars().unique().all()

    items = []
    for t in tenders:
        ev = t.evaluation
        item = TenderResponse(
            id=t.id,
            external_id=t.external_id,
            url=t.url,
            title=t.title,
            customer_name=t.customer_name,
            customer_inn=t.customer_inn,
            budget=t.budget,
            deadline=t.deadline,
            publication_date=t.publication_date,
            region=t.region,
            delivery_location=t.delivery_location,
            procurement_type=t.procurement_type,
            law_basis=t.law_basis,
            submission_method=t.submission_method,
            tender_status=t.tender_status,
            quantity=t.quantity,
            source_name=t.source.name if t.source else None,
            score=ev.score if ev else None,
            relevance_level=ev.relevance_level if ev else None,
            explanation=ev.explanation if ev else None,
            risks=ev.risks if ev else None,
            recommendation=ev.recommendation if ev else None,
            is_update=t.update_description is not None,
            update_description=t.update_description,
        )
        items.append(item)

    return TenderListResponse(items=items, total=total, page=page, size=size)


@router.get("/{tender_id}", response_model=TenderResponse)
async def get_tender(
    tender_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Tender)
        .join(TenderEvaluation)
        .where(Tender.id == tender_id, TenderEvaluation.user_id == user.id)
        .options(joinedload(Tender.evaluation), joinedload(Tender.source))
    )
    tender = result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")

    existing = await db.execute(
        select(TenderUserStatus).where(
            and_(TenderUserStatus.tender_id == tender_id, TenderUserStatus.user_id == user.id)
        ).order_by(TenderUserStatus.changed_at.desc()).limit(1)
    )
    current_status = existing.scalar_one_or_none()
    if current_status and current_status.status == UserTenderStatus.NEW:
        current_status.status = UserTenderStatus.VIEWED
        await db.commit()

    ev = tender.evaluation
    return TenderResponse(
        id=tender.id,
        external_id=tender.external_id,
        url=tender.url,
        title=tender.title,
        customer_name=tender.customer_name,
        customer_inn=tender.customer_inn,
        budget=tender.budget,
        deadline=tender.deadline,
        publication_date=tender.publication_date,
        region=tender.region,
        delivery_location=tender.delivery_location,
        procurement_type=tender.procurement_type,
        law_basis=tender.law_basis,
        submission_method=tender.submission_method,
        tender_status=tender.tender_status,
        quantity=tender.quantity,
        source_name=tender.source.name if tender.source else None,
        score=ev.score if ev else None,
        relevance_level=ev.relevance_level if ev else None,
        explanation=ev.explanation if ev else None,
        risks=ev.risks if ev else None,
        recommendation=ev.recommendation if ev else None,
        user_status=current_status.status if current_status else UserTenderStatus.NEW,
        is_update=tender.update_description is not None,
        update_description=tender.update_description,
    )


@router.patch("/{tender_id}/status")
async def update_tender_status(
    tender_id: int,
    data: TenderStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Tender)
        .join(TenderEvaluation)
        .where(Tender.id == tender_id, TenderEvaluation.user_id == user.id)
    )
    tender = result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
    status_entry = TenderUserStatus(
        tender_id=tender_id, user_id=user.id, status=data.status, comment=data.comment
    )
    db.add(status_entry)
    await db.commit()
    return {"status": "ok"}

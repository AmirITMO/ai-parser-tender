import hashlib
import re
import unicodedata

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tender import Tender
from app.sources.base import RawTender


def normalize_title(title: str) -> str:
    title = title.lower().strip()
    title = unicodedata.normalize("NFKC", title)
    title = re.sub(r"\s+", " ", title)
    title = re.sub(r"[^\w\s]", "", title)
    return title


def compute_hash(tender: RawTender, source_name: str) -> str:
    parts = [
        source_name,
        tender.external_id,
        normalize_title(tender.title),
        tender.customer_name.lower().strip(),
        str(tender.budget or ""),
        str(tender.deadline or ""),
    ]
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class Deduplicator:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def check(self, tender: RawTender, source_name: str, source_id: int | None = None) -> dict:
        record_hash = compute_hash(tender, source_name)

        existing = await self.db.execute(
            select(Tender).where(Tender.record_hash == record_hash)
        )
        exact = existing.scalar_one_or_none()
        if exact:
            return {"type": "exact_duplicate", "existing": exact, "hash": record_hash}

        if source_id:
            existing_by_source = await self.db.execute(
                select(Tender).where(
                    and_(
                        Tender.external_id == tender.external_id,
                        Tender.source_id == source_id,
                    )
                )
            )
        else:
            existing_by_source = await self.db.execute(
                select(Tender).where(Tender.external_id == tender.external_id)
            )
        by_id = existing_by_source.scalar_one_or_none()
        if by_id:
            changes = self._detect_changes(by_id, tender)
            if changes:
                return {
                    "type": "updated",
                    "existing": by_id,
                    "hash": record_hash,
                    "changes": changes,
                }
            return {"type": "exact_duplicate", "existing": by_id, "hash": record_hash}

        probable = await self._find_probable_duplicate(tender)
        if probable:
            return {"type": "probable_duplicate", "existing": probable, "hash": record_hash}

        return {"type": "new", "hash": record_hash}

    async def _find_probable_duplicate(self, tender: RawTender) -> Tender | None:
        normalized = normalize_title(tender.title)
        result = await self.db.execute(
            select(Tender).where(Tender.title_normalized == normalized)
        )
        candidates = result.scalars().all()
        for c in candidates:
            matches = 0
            if c.customer_name.lower().strip() == tender.customer_name.lower().strip():
                matches += 1
            if c.budget and tender.budget and abs(c.budget - tender.budget) < 1:
                matches += 1
            if c.deadline and tender.deadline and c.deadline == tender.deadline:
                matches += 1
            if c.region.lower().strip() == tender.region.lower().strip():
                matches += 1
            if matches >= 3:
                return c
        return None

    def _detect_changes(self, existing: Tender, new: RawTender) -> str | None:
        changes = []
        if new.budget and existing.budget and abs(new.budget - existing.budget) > 1:
            changes.append(f"бюджет: {existing.budget} → {new.budget}")
        if new.deadline and existing.deadline and new.deadline != existing.deadline:
            changes.append(
                f"дедлайн: {existing.deadline.strftime('%d.%m.%Y')} → {new.deadline.strftime('%d.%m.%Y')}"
            )
        return "; ".join(changes) if changes else None

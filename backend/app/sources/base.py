import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

import httpx

from app.core.config import settings
from app.core.logging import logger


@dataclass
class RawTender:
    external_id: str
    url: str
    title: str
    customer_name: str = ""
    customer_inn: str | None = None
    budget: float | None = None
    deadline: datetime | None = None
    publication_date: datetime | None = None
    region: str = ""
    delivery_location: str | None = None
    procurement_type: str | None = None
    law_basis: str | None = None
    submission_method: str | None = None
    quantity: str | None = None
    source_name: str = ""


class BaseSource(ABC):
    name: str = ""
    base_url: str = ""

    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30,
            headers={"User-Agent": "TenderMonitorBot/1.0"},
            follow_redirects=True,
        )

    async def close(self):
        await self.client.aclose()

    async def delay(self):
        await asyncio.sleep(settings.request_delay_seconds)

    @abstractmethod
    async def search(self, keywords: list[str], regions: list[str] | None = None) -> list[RawTender]:
        ...

    async def safe_search(
        self, keywords: list[str], regions: list[str] | None = None
    ) -> list[RawTender]:
        try:
            results = await self.search(keywords, regions)
            logger.info("source_search_ok", source=self.name, count=len(results))
            return results
        except Exception as e:
            logger.error("source_search_failed", source=self.name, error=str(e))
            raise

from sqlalchemy import select

from app.core.database import async_session
from app.models.source import Source, SourceType


MVP_SOURCES = [
    {
        "name": "Rostender",
        "source_type": SourceType.AGGREGATOR,
        "url": "https://rostender.info",
    },
    {
        "name": "BicoTender",
        "source_type": SourceType.AGGREGATOR,
        "url": "https://bicotender.ru",
    },
    {
        "name": "CaterMe",
        "source_type": SourceType.MARKETPLACE,
        "url": "https://caterme.ru",
    },
    {
        "name": "EIS",
        "source_type": SourceType.GOVERNMENT,
        "url": "https://zakupki.gov.ru",
    },
]


async def seed_sources():
    async with async_session() as session:
        result = await session.execute(select(Source).limit(1))
        if result.scalar_one_or_none():
            return
        for src in MVP_SOURCES:
            session.add(Source(**src))
        await session.commit()

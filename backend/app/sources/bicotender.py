import re
from datetime import datetime

from bs4 import BeautifulSoup

from app.core.config import settings
from app.sources.base import BaseSource, RawTender


class BicoTenderSource(BaseSource):
    name = "BicoTender"
    base_url = "https://bicotender.ru"

    async def search(self, keywords: list[str], regions: list[str] | None = None) -> list[RawTender]:
        if settings.bicotender_api_key:
            return await self._search_api(keywords, regions)
        return await self._search_html(keywords)

    async def _search_api(
        self, keywords: list[str], regions: list[str] | None
    ) -> list[RawTender]:
        results = []
        for keyword in keywords:
            resp = await self.client.get(
                f"{self.base_url}/api/v1/tenders/search",
                params={"q": keyword, "status": "active"},
                headers={"Authorization": f"Bearer {settings.bicotender_api_key}"},
            )
            resp.raise_for_status()
            data = resp.json()
            for item in data.get("results", data.get("items", [])):
                results.append(self._parse_api_item(item))
            await self.delay()
        return results

    def _parse_api_item(self, item: dict) -> RawTender:
        return RawTender(
            external_id=str(item.get("id", "")),
            url=item.get("url", ""),
            title=item.get("title", item.get("name", "")),
            customer_name=item.get("customer", item.get("organization", "")),
            customer_inn=item.get("inn"),
            budget=self._safe_float(item.get("price", item.get("budget"))),
            deadline=self._safe_date(item.get("deadline", item.get("end_date"))),
            publication_date=self._safe_date(item.get("publish_date")),
            region=item.get("region", ""),
            procurement_type=item.get("type"),
            law_basis=item.get("law"),
            source_name=self.name,
        )

    async def _search_html(self, keywords: list[str]) -> list[RawTender]:
        results = []
        for keyword in keywords:
            resp = await self.client.get(
                f"{self.base_url}/search",
                params={"search": keyword, "status": "active"},
            )
            resp.raise_for_status()
            results.extend(self._parse_html(resp.text))
            await self.delay()
        return results

    def _parse_html(self, html: str) -> list[RawTender]:
        soup = BeautifulSoup(html, "lxml")
        tenders = []
        items = soup.select(".search-result, .tender-card, .tender-item, tr.item")
        for item in items:
            link = item.select_one("a[href*='tender'], a[href*='purchase']")
            if not link:
                continue
            href = link.get("href", "")
            if not href.startswith("http"):
                href = f"{self.base_url}{href}"
            title = link.get_text(strip=True)
            if not title:
                continue
            tenders.append(
                RawTender(
                    external_id=self._extract_id(href),
                    url=href,
                    title=title,
                    customer_name=self._get_text(item, ".customer, .organization"),
                    budget=self._extract_budget(item),
                    region=self._get_text(item, ".region"),
                    source_name=self.name,
                )
            )
        return tenders

    def _extract_id(self, url: str) -> str:
        match = re.search(r"/(\d+)", url)
        return match.group(1) if match else url

    def _get_text(self, el, selector: str) -> str:
        for s in selector.split(", "):
            found = el.select_one(s.strip())
            if found:
                return found.get_text(strip=True)
        return ""

    def _extract_budget(self, item) -> float | None:
        text = self._get_text(item, ".price, .sum, .budget")
        if not text:
            return None
        nums = re.sub(r"[^\d.,]", "", text).replace(",", ".")
        try:
            return float(nums)
        except ValueError:
            return None

    def _safe_float(self, val) -> float | None:
        if val is None:
            return None
        try:
            return float(val)
        except (ValueError, TypeError):
            return None

    def _safe_date(self, val) -> datetime | None:
        if val is None:
            return None
        if isinstance(val, datetime):
            return val
        for fmt in ["%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d.%m.%Y"]:
            try:
                return datetime.strptime(str(val), fmt)
            except ValueError:
                continue
        return None

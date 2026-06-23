import re
from datetime import datetime
from urllib.parse import quote

from bs4 import BeautifulSoup

from app.sources.base import BaseSource, RawTender


class RostenderSource(BaseSource):
    name = "Rostender"
    base_url = "https://rostender.info"

    async def search(self, keywords: list[str], regions: list[str] | None = None) -> list[RawTender]:
        results = []
        for keyword in keywords:
            tenders = await self._search_keyword(keyword)
            results.extend(tenders)
            await self.delay()
        return results

    async def _search_keyword(self, keyword: str) -> list[RawTender]:
        url = f"{self.base_url}/extsearch/search/"
        params = {"query": keyword, "sort": "date"}
        resp = await self.client.get(url, params=params)
        resp.raise_for_status()
        return self._parse_search_results(resp.text)

    def _parse_search_results(self, html: str) -> list[RawTender]:
        soup = BeautifulSoup(html, "lxml")
        tenders = []
        items = soup.select(".search-results__item, .tender-item, .search-result-item")
        if not items:
            items = soup.select("div[class*='tender'], div[class*='result'], tr[class*='item']")

        for item in items:
            try:
                tender = self._parse_item(item)
                if tender:
                    tenders.append(tender)
            except Exception:
                continue
        return tenders

    def _parse_item(self, item) -> RawTender | None:
        link = item.select_one("a[href]")
        if not link:
            return None

        href = link.get("href", "")
        if not href.startswith("http"):
            href = f"{self.base_url}{href}"

        title = link.get_text(strip=True)
        if not title:
            return None

        external_id = self._extract_id(href)
        customer = self._extract_text(item, ".customer, .organization, .zakazchik")
        budget = self._extract_budget(item)
        deadline = self._extract_date(item, ".deadline, .end-date, .date-end")
        region = self._extract_text(item, ".region, .location")

        return RawTender(
            external_id=external_id or href,
            url=href,
            title=title,
            customer_name=customer,
            budget=budget,
            deadline=deadline,
            region=region,
            source_name=self.name,
        )

    def _extract_id(self, url: str) -> str:
        match = re.search(r"/(\d+)/?$", url)
        return match.group(1) if match else url

    def _extract_text(self, item, selector: str) -> str:
        for sel in selector.split(", "):
            el = item.select_one(sel.strip())
            if el:
                return el.get_text(strip=True)
        return ""

    def _extract_budget(self, item) -> float | None:
        for sel in [".price", ".sum", ".budget", ".nmck"]:
            el = item.select_one(sel)
            if el:
                text = el.get_text(strip=True)
                nums = re.sub(r"[^\d.,]", "", text).replace(",", ".")
                try:
                    return float(nums)
                except ValueError:
                    continue
        return None

    def _extract_date(self, item, selector: str) -> datetime | None:
        text = self._extract_text(item, selector)
        if not text:
            return None
        for fmt in ["%d.%m.%Y", "%d.%m.%Y %H:%M", "%Y-%m-%d"]:
            try:
                return datetime.strptime(text.strip(), fmt)
            except ValueError:
                continue
        return None

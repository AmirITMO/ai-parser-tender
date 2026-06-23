import re
from datetime import datetime

from bs4 import BeautifulSoup

from app.core.config import settings
from app.sources.base import BaseSource, RawTender


class EISSource(BaseSource):
    name = "EIS"
    base_url = "https://zakupki.gov.ru"

    async def search(self, keywords: list[str], regions: list[str] | None = None) -> list[RawTender]:
        if settings.eis_soap_token:
            return await self._search_soap(keywords, regions)
        return await self._search_html(keywords, regions)

    async def _search_soap(
        self, keywords: list[str], regions: list[str] | None
    ) -> list[RawTender]:
        # SOAP API через zeep — реализуется при наличии токена
        # Заглушка: fallback на HTML
        return await self._search_html(keywords, regions)

    async def _search_html(
        self, keywords: list[str], regions: list[str] | None
    ) -> list[RawTender]:
        results = []
        for keyword in keywords:
            url = f"{self.base_url}/epz/order/extendedsearch/results.html"
            params = {
                "searchString": keyword,
                "morphology": "on",
                "search-filter": "Дата размещения",
                "pageNumber": "1",
                "sortDirection": "false",
                "recordsPerPage": "_50",
                "showLotsInfoHidden": "false",
                "sortBy": "UPDATE_DATE",
                "fz44": "on",
                "fz223": "on",
                "af": "on",
                "ca": "on",
                "pc": "on",
                "pa": "on",
            }
            resp = await self.client.get(url, params=params)
            resp.raise_for_status()
            results.extend(self._parse_html(resp.text))
            await self.delay()
        return results

    def _parse_html(self, html: str) -> list[RawTender]:
        soup = BeautifulSoup(html, "lxml")
        tenders = []
        rows = soup.select(".search-registry-entry-block, .registry-entry__form")
        for row in rows:
            try:
                tender = self._parse_row(row)
                if tender:
                    tenders.append(tender)
            except Exception:
                continue
        return tenders

    def _parse_row(self, row) -> RawTender | None:
        link = row.select_one("a[href*='regNumber']")
        if not link:
            link = row.select_one("a[href*='epz/order']")
        if not link:
            return None

        href = link.get("href", "")
        if not href.startswith("http"):
            href = f"{self.base_url}{href}"

        title = link.get_text(strip=True)

        reg_match = re.search(r"regNumber=(\d+)", href)
        external_id = reg_match.group(1) if reg_match else href

        customer = ""
        cust_el = row.select_one(".registry-entry__body-href, .registry-entry__body-val")
        if cust_el:
            customer = cust_el.get_text(strip=True)

        budget = None
        price_el = row.select_one(".price-block__value")
        if price_el:
            nums = re.sub(r"[^\d.,]", "", price_el.get_text()).replace(",", ".")
            try:
                budget = float(nums)
            except ValueError:
                pass

        deadline = None
        date_els = row.select(".data-block__value, .date-block")
        for el in date_els:
            text = el.get_text(strip=True)
            for fmt in ["%d.%m.%Y", "%d.%m.%Y %H:%M"]:
                try:
                    deadline = datetime.strptime(text, fmt)
                    break
                except ValueError:
                    continue
            if deadline:
                break

        law = None
        law_el = row.select_one(".registry-entry__header-mid__number")
        if law_el:
            law_text = law_el.get_text(strip=True)
            if "44" in law_text:
                law = "44-ФЗ"
            elif "223" in law_text:
                law = "223-ФЗ"

        return RawTender(
            external_id=external_id,
            url=href,
            title=title,
            customer_name=customer,
            budget=budget,
            deadline=deadline,
            law_basis=law,
            source_name=self.name,
        )

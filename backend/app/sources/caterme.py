import email
import re
from datetime import datetime

from app.core.config import settings
from app.core.logging import logger
from app.sources.base import BaseSource, RawTender


class CaterMeSource(BaseSource):
    name = "CaterMe"
    base_url = "https://caterme.ru"

    async def search(self, keywords: list[str], regions: list[str] | None = None) -> list[RawTender]:
        if not settings.caterme_email or not settings.caterme_email_password:
            logger.warning("caterme_not_configured")
            return []
        return await self._fetch_emails()

    async def _fetch_emails(self) -> list[RawTender]:
        import aioimaplib

        imap = aioimaplib.IMAP4_SSL(
            host=settings.caterme_imap_host, port=settings.caterme_imap_port
        )
        await imap.wait_hello_from_server()
        await imap.login(settings.caterme_email, settings.caterme_email_password)
        await imap.select("INBOX")

        _, data = await imap.search("UNSEEN", "FROM", "caterme")
        if not data or not data[0]:
            await imap.logout()
            return []

        msg_ids = data[0].split()
        results = []
        for msg_id in msg_ids[-20:]:
            _, msg_data = await imap.fetch(msg_id.decode(), "(RFC822)")
            if msg_data and len(msg_data) > 1:
                raw = msg_data[1]
                if isinstance(raw, tuple):
                    raw = raw[1]
                parsed = self._parse_email(raw)
                if parsed:
                    results.append(parsed)

        await imap.logout()
        return results

    def _parse_email(self, raw_email: bytes) -> RawTender | None:
        try:
            msg = email.message_from_bytes(raw_email)
            subject = self._decode_header(msg.get("Subject", ""))
            body = self._get_body(msg)

            if not body:
                return None

            return RawTender(
                external_id=msg.get("Message-ID", str(hash(subject))),
                url=self.base_url,
                title=subject,
                customer_name=self._extract_field(body, r"(?:заказчик|клиент|компания):\s*(.+)"),
                region=self._extract_field(body, r"(?:город|регион|адрес):\s*(.+)"),
                quantity=self._extract_field(body, r"(?:количество|персон|человек):\s*(.+)"),
                source_name=self.name,
            )
        except Exception as e:
            logger.error("caterme_parse_error", error=str(e))
            return None

    def _decode_header(self, header: str) -> str:
        parts = email.header.decode_header(header)
        decoded = []
        for part, charset in parts:
            if isinstance(part, bytes):
                decoded.append(part.decode(charset or "utf-8", errors="replace"))
            else:
                decoded.append(part)
        return " ".join(decoded)

    def _get_body(self, msg) -> str:
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    return part.get_payload(decode=True).decode("utf-8", errors="replace")
                if part.get_content_type() == "text/html":
                    from bs4 import BeautifulSoup
                    html = part.get_payload(decode=True).decode("utf-8", errors="replace")
                    return BeautifulSoup(html, "lxml").get_text()
        else:
            return msg.get_payload(decode=True).decode("utf-8", errors="replace")
        return ""

    def _extract_field(self, text: str, pattern: str) -> str:
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip() if match else ""

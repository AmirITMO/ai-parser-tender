from aiogram import Bot

from app.core.config import settings
from app.core.logging import logger
from app.models.user import User
from app.models.tender import Tender


def _escape_md(text: str) -> str:
    for ch in ("*", "_", "`", "[", "]", "(", ")"):
        text = text.replace(ch, f"\\{ch}")
    return text


def _format_tender(t: Tender) -> str:
    ev = t.evaluation
    lines = [f"📋 *{_escape_md(t.title[:200])}*"]
    if t.customer_name:
        lines.append(f"🏢 Заказчик: {_escape_md(t.customer_name)}")
    if t.budget:
        lines.append(f"💰 Бюджет: {t.budget:,.0f} руб.")
    if t.deadline:
        lines.append(f"⏰ Дедлайн: {t.deadline.strftime('%d.%m.%Y')}")
    if t.region:
        lines.append(f"📍 Регион: {t.region}")
    if ev:
        lines.append(f"🎯 Релевантность: {ev.score}% — {ev.recommendation}")
        if ev.explanation:
            lines.append(f"💡 {ev.explanation[:200]}")
        if ev.risks:
            lines.append(f"⚠️ Риски: {ev.risks[:150]}")
    if t.update_description:
        lines.append(f"🔄 Обновление: {t.update_description}")
    lines.append(f"🔗 [Ссылка]({t.url})")
    return "\n".join(lines)


async def notify_new_tenders(user: User, tenders: list[Tender]):
    if not user.telegram_chat_id or not settings.telegram_bot_token:
        return

    bot = Bot(token=settings.telegram_bot_token)
    try:
        if not tenders:
            return

        header = f"🔍 Найдено {len(tenders)} новых тендеров:\n"
        for t in tenders[:10]:
            text = header if t == tenders[0] else ""
            text += _format_tender(t)
            try:
                await bot.send_message(
                    user.telegram_chat_id, text, parse_mode="Markdown", disable_web_page_preview=True
                )
            except Exception as e:
                logger.error("telegram_send_error", error=str(e))
    finally:
        await bot.session.close()


async def notify_no_results(user: User):
    if not user.telegram_chat_id or not settings.telegram_bot_token:
        return
    bot = Bot(token=settings.telegram_bot_token)
    try:
        await bot.send_message(
            user.telegram_chat_id, "Новых релевантных тендеров не найдено."
        )
    finally:
        await bot.session.close()


async def notify_source_error(user: User, source_name: str, error: str):
    if not user.telegram_chat_id or not settings.telegram_bot_token:
        return
    bot = Bot(token=settings.telegram_bot_token)
    try:
        await bot.send_message(
            user.telegram_chat_id,
            f"⚠️ Источник *{source_name}* временно недоступен.\nПричина: {error[:200]}",
            parse_mode="Markdown",
        )
    finally:
        await bot.session.close()

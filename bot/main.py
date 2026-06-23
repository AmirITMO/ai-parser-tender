import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from dotenv import load_dotenv
import httpx

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

user_tokens: dict[int, str] = {}


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "👋 Добро пожаловать в Нейроагент мониторинга тендеров!\n\n"
        "Команды:\n"
        "/login <email> <password> — авторизация\n"
        "/search — запустить мониторинг\n"
        "/status — статус источников\n"
        "/profile — ваш профиль поиска\n"
        "/help — справка"
    )


@dp.message(Command("login"))
async def cmd_login(message: Message):
    parts = (message.text or "").split()
    if len(parts) != 3:
        await message.answer("Использование: /login email password")
        return
    _, email, password = parts
    async with httpx.AsyncClient(base_url=BACKEND_URL) as client:
        resp = await client.post(
            "/api/auth/login",
            data={"username": email, "password": password},
        )
    if resp.status_code == 200:
        token = resp.json()["access_token"]
        user_tokens[message.chat.id] = token
        await message.answer("✅ Авторизация успешна!")
        await message.delete()
    else:
        await message.answer("❌ Ошибка авторизации. Проверьте email и пароль.")


def _get_token(chat_id: int) -> str | None:
    return user_tokens.get(chat_id)


@dp.message(Command("search"))
async def cmd_search(message: Message):
    token = _get_token(message.chat.id)
    if not token:
        await message.answer("Сначала авторизуйтесь: /login email password")
        return
    async with httpx.AsyncClient(base_url=BACKEND_URL) as client:
        resp = await client.post(
            "/api/monitoring/run",
            headers={"Authorization": f"Bearer {token}"},
        )
    if resp.status_code == 200:
        await message.answer("🔍 Мониторинг запущен. Результаты придут сюда.")
    else:
        await message.answer(f"Ошибка: {resp.text}")


@dp.message(Command("status"))
async def cmd_status(message: Message):
    token = _get_token(message.chat.id)
    if not token:
        await message.answer("Сначала авторизуйтесь: /login email password")
        return
    async with httpx.AsyncClient(base_url=BACKEND_URL) as client:
        resp = await client.get(
            "/api/sources/",
            headers={"Authorization": f"Bearer {token}"},
        )
    if resp.status_code == 200:
        sources = resp.json()
        lines = ["📊 Статус источников:\n"]
        for s in sources:
            status = "✅" if s["is_active"] else "❌"
            lines.append(f"{status} {s['name']} ({s['url']})")
            if s.get("last_error"):
                lines.append(f"   ⚠️ {s['last_error'][:100]}")
        await message.answer("\n".join(lines))
    else:
        await message.answer("Ошибка получения статуса.")


@dp.message(Command("profile"))
async def cmd_profile(message: Message):
    token = _get_token(message.chat.id)
    if not token:
        await message.answer("Сначала авторизуйтесь: /login email password")
        return
    async with httpx.AsyncClient(base_url=BACKEND_URL) as client:
        resp = await client.get(
            "/api/profiles/me",
            headers={"Authorization": f"Bearer {token}"},
        )
    if resp.status_code == 200:
        p = resp.json()
        text = (
            f"📋 Профиль поиска:\n\n"
            f"Бизнес: {p['business_name']}\n"
            f"Сфера: {p['business_sector']}\n"
            f"Услуги: {', '.join(p['products_services'])}\n"
            f"Регионы: {', '.join(p['target_regions'])}\n"
            f"Ключевые слова: {', '.join(p['keywords'])}\n"
            f"Стоп-слова: {', '.join(p.get('stop_words', []))}\n"
            f"Статус: {'✅ Заполнен' if p.get('is_complete') else '⚠️ Не завершён'}"
        )
        await message.answer(text)
    elif resp.status_code == 404:
        await message.answer("Профиль не создан. Создайте его в веб-кабинете.")
    else:
        await message.answer("Ошибка получения профиля.")


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📖 Справка:\n\n"
        "/login <email> <password> — авторизация\n"
        "/search — запустить мониторинг тендеров\n"
        "/status — статус источников данных\n"
        "/profile — ваш профиль поиска\n"
        "/help — эта справка\n\n"
        "Результаты мониторинга приходят автоматически по расписанию "
        "или по команде /search."
    )


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

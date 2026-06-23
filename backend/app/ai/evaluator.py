import json

from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logging import logger
from app.models.profile import UserProfile
from app.models.tender import RelevanceLevel
from app.sources.base import RawTender


SYSTEM_PROMPT = """Ты — ИИ-аналитик тендеров. Твоя задача — оценить релевантность тендера для конкретного бизнеса пользователя.

Оцени тендер по шкале 0-100% на основании 10 критериев:
1. Совпадение по виду товара/работы/услуги
2. Совпадение по региону
3. Соответствие типу заказчика
4. Соответствие объёму заказа
5. Соответствие бюджету
6. Наличие признаков реальной закупочной потребности
7. Отсутствие стоп-факторов (стоп-слов)
8. Наличие дедлайна (срок ещё не истёк)
9. Наличие ссылки на источник
10. Коммерческая целесообразность участия

Ответь ТОЛЬКО валидным JSON без markdown:
{
  "score": <число 0-100>,
  "explanation": "<почему тендер подходит или не подходит>",
  "risks": "<выявленные риски: сжатые сроки, документы, аффилированность и т.д.>",
  "recommendation": "<Участвовать / Проверить / Не участвовать>"
}"""


def _sanitize(text: str, max_len: int = 500) -> str:
    return text.replace("{", "").replace("}", "").strip()[:max_len]


def _build_user_prompt(tender: RawTender, profile: UserProfile) -> str:
    return f"""Профиль бизнеса:
- Название: {profile.business_name}
- Сфера: {profile.business_sector}
- Товары/услуги: {', '.join(profile.products_services)}
- Регионы: {', '.join(profile.target_regions)}
- Типы заказчиков: {', '.join(profile.target_customer_types)}
- Мин. сумма заказа: {profile.min_order_amount or 'не указано'}
- Макс. сумма заказа: {profile.max_order_amount or 'не указано'}
- Ключевые слова: {', '.join(profile.keywords)}
- Стоп-слова: {', '.join(profile.stop_words) if profile.stop_words else 'нет'}
- Признаки релевантности: {profile.relevance_signals or 'не указано'}
- Признаки нерелевантности: {profile.irrelevance_signals or 'не указано'}

Тендер:
- Название: {_sanitize(tender.title)}
- Заказчик: {_sanitize(tender.customer_name)}
- Бюджет: {tender.budget or 'не указан'}
- Дедлайн: {tender.deadline or 'не указан'}
- Регион: {_sanitize(tender.region)}
- Тип закупки: {_sanitize(tender.procurement_type or 'не указан')}
- Закон: {_sanitize(tender.law_basis or 'не указан', 50)}
- Объём: {_sanitize(tender.quantity or 'не указан', 100)}
- Источник: {_sanitize(tender.source_name, 50)}
- Ссылка: {_sanitize(tender.url, 300)}"""


def _score_to_level(score: int) -> RelevanceLevel:
    if score >= 75:
        return RelevanceLevel.HIGH
    if score >= 40:
        return RelevanceLevel.MEDIUM
    if score >= 10:
        return RelevanceLevel.LOW
    return RelevanceLevel.EXCLUDED


class TenderEvaluatorAI:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.ai_model

    async def evaluate(
        self, tender: RawTender, profile: UserProfile
    ) -> dict:
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": _build_user_prompt(tender, profile)},
                ],
                temperature=0.1,
                max_tokens=500,
            )
            content = response.choices[0].message.content.strip()
            result = json.loads(content)

            score = max(0, min(100, int(result["score"])))
            tokens_input = response.usage.prompt_tokens if response.usage else 0
            tokens_output = response.usage.completion_tokens if response.usage else 0

            return {
                "score": score,
                "relevance_level": _score_to_level(score),
                "explanation": result.get("explanation", ""),
                "risks": result.get("risks"),
                "recommendation": result.get("recommendation", ""),
                "ai_model": self.model,
                "tokens_used": tokens_input + tokens_output,
                "estimated_cost": self._estimate_cost(tokens_input, tokens_output),
            }
        except Exception as e:
            logger.error("ai_evaluation_failed", error=str(e), tender=tender.title)
            return {
                "score": 50,
                "relevance_level": RelevanceLevel.MEDIUM,
                "explanation": "Ошибка ИИ-оценки. Требует проверки вручную.",
                "risks": f"AI error: {type(e).__name__}",
                "recommendation": "Проверить",
                "ai_error": True,
                "ai_model": self.model,
                "tokens_used": 0,
                "estimated_cost": 0.0,
            }

    def _estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        # GPT-4o pricing: $2.50/1M input, $10/1M output
        return (input_tokens * 2.5 + output_tokens * 10) / 1_000_000

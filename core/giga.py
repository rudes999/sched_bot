import os
import logging
from gigachat import GigaChat

logger = logging.getLogger(__name__)


def apply_note_to_schedule(current_schedule: str, note: str) -> str:
    credentials = os.getenv("GIGACHAT_CREDENTIALS")
    if not credentials:
        logger.error("Не задан GIGACHAT_CREDENTIALS в .env")
        return None
    try:
        # Передаем готовый Ключ авторизации напрямую
        with (
            GigaChat(
                credentials=credentials.strip(),  # .strip() на всякий случай убирает пробелы по краям
                verify_ssl_certs=False,
                scope="GIGACHAT_API_PERS",
            ) as giga
        ):
            prompt = f"""Ты — редактор расписания. Твоя задача — изменить текст расписания согласно примечанию.
Вот текущее расписание:
{current_schedule}

Вот примечание от преподавателя:
{note}

ИНСТРУКЦИЯ:
1. Найди в расписании пары, к которым относится примечание.
2. ЕСЛИ В ПРИМЕЧАНИИ СКАЗАНО "ЗАМЕНИТЬ" (или "вместо"), ты должен СТЕРЕТЬ старый предмет и написать новый. Например: "3. Физра: уборка, взять перчатки".
3. ЕСЛИ ПРИМЕЧАНИЕ ПРОСТО ДОБАВЛЯЕТ ИНФОРМАЦИЮ, напиши старый предмет и добавь к нему примечание через точку с запятой. Например: "3. ОАП; примечание: взять перчатки".
4. НЕ ПИШИ никаких своих мыслей.
5. НЕ ИСПОЛЬЗУЙ Markdown (никаких звездочек **).
6. Верни ТОЛЬКО готовый текст расписания."""

            response = giga.chat(prompt)
            result = response.choices[0].message.content.strip()

            if result.startswith("```"):
                result = "\n".join(result.split("\n")[1:-1])

            result = result.replace("*", "").replace("<b>", "").replace("</b>", "")
            return result
    except Exception as e:
        logger.error(f"Ошибка GigaChat: {e}")
        return None

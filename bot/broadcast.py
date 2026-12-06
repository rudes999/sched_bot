import sqlite3
import logging
import datetime
from aiogram.exceptions import TelegramForbiddenError
from config import DB_PATH, REFERENCE_EVEN_MONDAY

logger = logging.getLogger(__name__)


def get_week_type(target_date: datetime.date) -> int:
    ref_date = datetime.date.fromisoformat(REFERENCE_EVEN_MONDAY)
    monday = target_date - datetime.timedelta(days=target_date.weekday())
    weeks_diff = (monday - ref_date).days // 7
    return 2 if weeks_diff % 2 == 0 else 1


def format_schedule(date_str):
    """Собирает расписание на дату из базы и форматирует в текст"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    target_date = datetime.date.fromisoformat(date_str)
    days_ru = [
        "Понедельник",
        "Вторник",
        "Среда",
        "Четверг",
        "Пятница",
        "Суббота",
        "Воскресенье",
    ]
    day_name = days_ru[target_date.weekday()]
    week_type = get_week_type(target_date)

    # Берем базовое расписание
    cur.execute(
        "SELECT pair_num, subject, teacher FROM base_schedule WHERE day_of_week=? AND (week_type=0 OR week_type=?)",
        (day_name, week_type),
    )
    pairs = {
        row[0]: {"subject": row[1], "teacher": row[2], "is_lab": False}
        for row in cur.fetchall()
    }

    # Накладываем изменения (черновик или подтвержденное)
    cur.execute(
        "SELECT pair_num, subject, subgroup_1, subgroup_2 FROM daily_schedule WHERE date=?",
        (date_str,),
    )
    for row in cur.fetchall():
        pairs[row[0]] = {
            "subject": row[1],
            "subgroup_1": row[2],
            "subgroup_2": row[3],
            "is_lab": True,
        }
    conn.close()

    # Формируем текст
    text = f"Расписание на {target_date.strftime('%d.%m')}\n"
    for pair_num in sorted(pairs.keys()):
        p = pairs[pair_num]

        # Если есть разделение на подгруппы (лаба или GigaChat)
        if p.get("subgroup_1") and p.get("subgroup_2"):
            text += f"{pair_num}. 1гр: {p['subgroup_1']}, 2гр: {p['subgroup_2']}\n"
        elif p.get("subject"):
            text += f"{pair_num}. {p['subject']}\n"
        elif p.get("teacher"):
            text += f"{pair_num}. {p['teacher']}\n"

    return text


async def broadcast_schedule(bot, date_str, group_chat_id=None):
    """Рассылает готовое расписание в группу и подписчикам"""
    text = format_schedule(date_str)

    # Отправляем в группу
    if group_chat_id:
        try:
            await bot.send_message(group_chat_id, text, parse_mode="HTML")
            logger.info("Рассылка в группу успешна.")
        except Exception as e:
            logger.error(f"Не удалось отправить в группу {group_chat_id}: {e}")

    # Отправляем в ЛС подписчикам
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT tg_id FROM users WHERE notify=1")
    users = cur.fetchall()
    conn.close()

    for u in users:
        try:
            await bot.send_message(u[0], text, parse_mode="HTML")
        except TelegramForbiddenError:
            logger.warning(f"Пользователь {u[0]} заблокировал бота.")
            _disable_notifications(u[0])
        except Exception as e:
            logger.error(f"Ошибка отправки {u[0]}: {e}")


def _disable_notifications(tg_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE users SET notify=0 WHERE tg_id=?", (tg_id,))
    conn.commit()
    conn.close()

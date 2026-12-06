import re
import sqlite3
import logging
from aiogram import Router, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import DB_PATH, GROUP_CHAT_ID
from core.lab_logic import get_lab_status, add_lab_count
from bot.broadcast import broadcast_schedule, format_schedule
from core.giga import apply_note_to_schedule

logger = logging.getLogger(__name__)
router = Router()


async def start_starosta_flow(bot, chat_id, parsed_data):
    date_str = parsed_data.get("date", "неизвестно")
    changes = parsed_data.get("changes", [])

    if not changes:
        await bot.send_message(
            chat_id, f"✅ Изменения на {date_str}\nДля группы СИС2А изменений нет."
        )
        return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM daily_schedule WHERE date=?", (date_str,))

    pending_lab = None  # Запоминаем лабу, которую надо спросить

    for c in changes:
        subj = c["new"]
        if "*" in subj or "лаб" in subj.lower():
            clean_subj = subj.replace("*", "").replace("лаб", "").strip()

            # Делим только по дефису или слэшу, чтобы не ломать "Акимова"
            teachers = [
                t.strip() for t in re.split(r"\s*[-/,]\s*", clean_subj) if t.strip()
            ]

            if len(teachers) >= 2:
                t1, t2 = teachers[0], teachers[1]
                # Сохраняем лабу во временный черновик (пока без разделения)
                cur.execute(
                    "INSERT INTO daily_schedule (date, pair_num, subject, subgroup_1, subgroup_2) VALUES (?, ?, 'Лаба', ?, ?)",
                    (date_str, int(c["pair"]), t1, t2),
                )
                pending_lab = {
                    "pair": int(c["pair"]),
                    "t1": t1,
                    "t2": t2,
                    "room": c["room"],
                }
            else:
                cur.execute(
                    "INSERT INTO daily_schedule (date, pair_num, subject) VALUES (?, ?, ?)",
                    (date_str, int(c["pair"]), subj),
                )
        else:
            cur.execute(
                "INSERT INTO daily_schedule (date, pair_num, subject) VALUES (?, ?, ?)",
                (date_str, int(c["pair"]), subj),
            )

    conn.commit()
    conn.close()

    # Если нашли лабу с двумя преподами — спрашиваем старосту
    if pending_lab:
        t1, t2 = pending_lab["t1"], pending_lab["t2"]
        s1 = get_lab_status(t1)
        s2 = get_lab_status(t2)

        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=f"{t1} ({s1})",
                        callback_data=f"choose_lab:{date_str}:{pending_lab['pair']}:{t2}:{t1}",
                    ),
                    InlineKeyboardButton(
                        text=f"{t2} ({s2})",
                        callback_data=f"choose_lab:{date_str}:{pending_lab['pair']}:{t1}:{t2}",
                    ),
                ]
            ]
        )
        text = (
            f"⚠️ <b>Лаба на {date_str}, пара {pending_lab['pair']}.</b>\n\n"
            f"Кто куда идет? (2 гр. выбирает первой)\n"
            f"• {t1}: {s1}\n"
            f"• {t2}: {s2}"
        )
        await bot.send_message(chat_id, text, reply_markup=kb, parse_mode="HTML")
    else:
        # Если лаб нет, сразу показываем черновик
        await render_draft(bot, chat_id, date_str)


# Обработка выбора препода для лабы
@router.callback_query(lambda c: c.data.startswith("choose_lab:"))
async def process_choose_lab(callback: types.CallbackQuery):
    _, date_str, pair, t_for_1, t_for_2 = callback.data.split(":")
    pair = int(pair)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "UPDATE daily_schedule SET subgroup_1=?, subgroup_2=? WHERE date=? AND pair_num=?",
        (t_for_1, t_for_2, date_str, pair),
    )
    conn.commit()
    conn.close()

    await callback.message.delete()  # Удаляем сообщение с кнопками выбора
    await render_draft(callback.bot, callback.message.chat.id, date_str)


async def render_draft(bot, chat_id, date_str, message_id=None):
    text = format_schedule(date_str)
    text = f"📝 <b>Черновик:</b>\n\n{text}"

    kb_buttons = []
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT pair_num FROM daily_schedule WHERE date=? AND subject='Лаба'",
        (date_str,),
    )
    labs = cur.fetchall()
    conn.close()

    for lab in labs:
        pair = lab[0]
        kb_buttons.append(
            [
                InlineKeyboardButton(
                    text=f"🔄 Поменять местами (пара {pair})",
                    callback_data=f"swap:{date_str}:{pair}",
                )
            ]
        )

    kb_buttons.append(
        [
            InlineKeyboardButton(
                text="✅ Подтвердить и разослать", callback_data=f"confirm:{date_str}"
            )
        ]
    )
    kb = InlineKeyboardMarkup(inline_keyboard=kb_buttons)

    if message_id:
        await bot.edit_message_text(
            text,
            chat_id=chat_id,
            message_id=message_id,
            reply_markup=kb,
            parse_mode="HTML",
        )
    else:
        await bot.send_message(chat_id, text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(lambda c: c.data.startswith("swap:"))
async def process_swap(callback: types.CallbackQuery):
    _, date_str, pair = callback.data.split(":")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT subgroup_1, subgroup_2 FROM daily_schedule WHERE date=? AND pair_num=?",
        (date_str, int(pair)),
    )
    row = cur.fetchone()
    if row:
        cur.execute(
            "UPDATE daily_schedule SET subgroup_1=?, subgroup_2=? WHERE date=? AND pair_num=?",
            (row[1], row[0], date_str, int(pair)),
        )
        conn.commit()
    conn.close()
    await render_draft(
        callback.bot,
        callback.message.chat.id,
        date_str,
        message_id=callback.message.message_id,
    )
    await callback.answer("Местами поменяли!")


@router.callback_query(lambda c: c.data.startswith("confirm:"))
async def process_confirm(callback: types.CallbackQuery):
    _, date_str = callback.data.split(":")
    await callback.message.edit_text("⏳ Рассылаю...")
    await broadcast_schedule(callback.bot, date_str, group_chat_id=GROUP_CHAT_ID)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT subgroup_1, subgroup_2 FROM daily_schedule WHERE date=? AND subject='Лаба'",
        (date_str,),
    )
    for row in cur.fetchall():
        add_lab_count(row[0], 1)
        add_lab_count(row[1], 2)
    conn.close()

    await callback.message.edit_text(f"✅ Расписание на {date_str} успешно разослано!")


@router.message(Command("note"))
async def cmd_add_note(message: types.Message):
    text = message.text.replace("/note", "").strip()
    if not text:
        await message.answer("Использование: /note на 3 паре уборка")
        return

    await message.answer("🤖 Отправляю запрос в GigaChat, подожди...")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT date FROM daily_schedule ORDER BY date DESC LIMIT 1")
    row = cur.fetchone()
    conn.close()

    if not row:
        await message.answer("Нет активных черновиков. Сначала дождись нового PDF.")
        return

    date_str = row[0]
    current_schedule = format_schedule(date_str)
    updated_schedule = apply_note_to_schedule(current_schedule, text)

    if not updated_schedule:
        await message.answer(
            "❌ GigaChat не смог обработать запрос. Проверь логи в терминале."
        )
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Подтвердить и разослать",
                    callback_data=f"confirm_text:{date_str}",
                )
            ]
        ]
    )

    await message.answer(
        f"🤖 GigaChat предлагает такой вариант:\n\n{updated_schedule}", reply_markup=kb
    )


@router.callback_query(lambda c: c.data.startswith("confirm_text:"))
async def process_confirm_text(callback: types.CallbackQuery):
    _, date_str = callback.data.split(":")
    full_text = callback.message.text
    clean_text = full_text.split("GigaChat предлагает такой вариант:")[-1].strip()

    await callback.message.edit_text("⏳ Рассылаю...")
    try:
        await callback.bot.send_message(GROUP_CHAT_ID, clean_text)
    except Exception as e:
        logger.error(f"Ошибка отправки в группу: {e}")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT tg_id FROM users WHERE notify=1")
    users = cur.fetchall()
    conn.close()

    for u in users:
        try:
            await callback.bot.send_message(u[0], clean_text)
        except Exception:
            pass

    await callback.message.edit_text(
        f"✅ Обновленное расписание на {date_str} успешно разослано!"
    )

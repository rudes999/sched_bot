from aiogram import Router, types
from aiogram.filters import Command
import sqlite3
from config import DB_PATH


router = Router()


@router.message(Command("start"))
async def cmd_start(msg: types.Message):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT role FROM users WHERE tg_id=?", (msg.from_user.id,))
    row = cur.fetchone()
    if not row:
        # Первый юзер - админ
        cur.execute("SELECT COUNT(*) FROM users")
        count = cur.fetchone()[0]
        role = "admin" if count == 0 else "user"
        cur.execute(
            "INSERT INTO users (tg_id, role) VALUES (?, ?)", (msg.from_user.id, role)
        )
        conn.commit()
    conn.close()
    await msg.answer("Привет! Я бот. Напиши /today чтобы посмотреть пары.")


@router.message(Command("today"))
async def cmd_today(msg: types.Message):
    await msg.answer("Тут будет расписание на сегодня из базы.")


@router.message(Command("id"))
async def cmd_get_id(msg: types.Message):
    await msg.answer(f"ID этого чата: <code>{msg.chat.id}</code>", parse_mode="HTML")

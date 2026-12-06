import asyncio
import sqlite3
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError  # <--- Импортируем класс ошибки
from config import BOT_TOKEN, DB_PATH
from database import init_db
from bot.handlers_user import router as user_router
from bot.handlers_starosta import router as starosta_router, start_starosta_flow
from core.pdf_parser import parse_pdf

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("bot")

ADMIN_CHAT_ID = 5495682466


async def check_queue_loop(bot: Bot):
    while True:
        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute("SELECT id, file_path FROM vk_queue WHERE processed = 0")
            rows = cur.fetchall()
            for row_id, pdf_path in rows:
                log.info(f"Найден новый файл в очереди: {pdf_path}")

                # ВРЕМЕННАЯ ЗАГЛУШКА ДЛЯ ТЕСТА ЛАБЫ
                if pdf_path == "fake_lab.pdf":
                    parsed_data = {
                        "date": "2026-11-09",
                        "changes": [
                            {
                                "pair": "3",
                                "old": "ЭВМ",
                                "new": "*Акимова-Маленко лаб",
                                "room": "402-403",
                            },
                            {
                                "pair": "4",
                                "old": "История",
                                "new": "История",
                                "room": "5",
                            },
                        ],
                    }
                else:
                    parsed_data = parse_pdf(pdf_path)

                await start_starosta_flow(bot, ADMIN_CHAT_ID, parsed_data)

                cur.execute("UPDATE vk_queue SET processed = 1 WHERE id = ?", (row_id,))
                conn.commit()
            conn.close()
        except Exception as e:
            log.error(f"Ошибка чтения очереди: {e}")
        await asyncio.sleep(30)


async def main():
    init_db()

    PROXY_URL = "http://127.0.0.1:10801"
    session = AiohttpSession(proxy=PROXY_URL)
    bot = Bot(token=BOT_TOKEN, session=session)

    dp = Dispatcher()
    dp.include_router(user_router)
    dp.include_router(starosta_router)

    asyncio.create_task(check_queue_loop(bot))

    # 🛡️ БРОНЕБОЙНЫЙ ЦИКЛ
    while True:
        try:
            log.info("📡 Подключаемся к Telegram...")
            # Увеличиваем таймауты, чтобы бот не сдавался при мелких лагах VPN
            await dp.start_polling(bot, polling_timeout=60, request_timeout=60)
        except TelegramNetworkError as e:
            log.warning(f"🔌 Сеть отвалилась (VPN моргнул): {e}")
            log.info("⏳ Ждем 10 секунд и переподключаемся...")
            await asyncio.sleep(10)
        except Exception as e:
            log.error(f"💥 Неизвестная ошибка: {e}")
            log.info("⏳ Ждем 10 секунд и перезапускаемся...")
            await asyncio.sleep(10)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Бот остановлен вручную (Ctrl+C)")

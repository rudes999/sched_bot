import os
from dotenv import load_dotenv

load_dotenv()

GROUP_CHAT_ID = -1004446756544  # -1003039764533 айди группы для релиза
BOT_TOKEN = os.getenv("BOT_TOKEN")
VK_TOKEN = os.getenv("VK_TOKEN")

# ID группы и темы ВК
VK_GROUP_ID = int(os.getenv("VK_GROUP_ID", "32678121"))
VK_TOPIC_ID = int(os.getenv("VK_TOPIC_ID", "53785445"))

# GigaChat (пока не используется, но пусть будет)
GIGA_CLIENT_ID = os.getenv("GIGA_CLIENT_ID", "")
GIGA_CLIENT_SECRET = os.getenv("GIGA_CLIENT_SECRET", "")

# Константы расписания
OUR_GROUP = "СИС2А"
REFERENCE_EVEN_MONDAY = "2026-11-02"
DB_PATH = "bot.db"

import os
import time
import sqlite3
import logging
from vk_api import VkApi
from vk_api.exceptions import ApiError, Captcha
import requests
from config import VK_TOKEN, VK_GROUP_ID, VK_TOPIC_ID, DB_PATH

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("vk_worker")

CHECK_INTERVAL = 300  # 5 минут
DOWNLOADS_DIR = "downloads"
os.makedirs(DOWNLOADS_DIR, exist_ok=True)


def get_last_seen():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key='vk_last_post_id'")
    row = cur.fetchone()
    conn.close()
    return int(row[0]) if row and row[0] else 0


def set_last_seen(post_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO settings (key, value) VALUES ('vk_last_post_id', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (str(post_id),),
    )
    conn.commit()
    conn.close()


def queue_pdf(post_id, file_path):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO vk_queue (vk_post_id, file_path) VALUES (?, ?)",
        (post_id, file_path),
    )
    conn.commit()
    conn.close()
    log.info(f"✅ PDF добавлен в очередь: {file_path}")


def download_pdf(doc):
    url = doc.get("url")
    if not url:
        return None
    filename = f"{doc['owner_id']}_{doc['id']}.pdf"
    path = os.path.join(DOWNLOADS_DIR, filename)
    if os.path.exists(path):
        return path
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(r.content)
        log.info(f"⬇️ Скачан: {path}")
        return path
    except Exception as e:
        log.error(f"Ошибка скачивания: {e}")
        return None


def main():
    # Проверка БД
    if not os.path.exists(DB_PATH):
        log.error("Нет базы данных! Запусти python database.py")
        return

    try:
        vk_session = VkApi(token=VK_TOKEN)
        vk = vk_session.get_api()
        vk.users.get()  # Проверка токена
        log.info("🔑 VK API подключен успешно")
    except ApiError as e:
        log.error(f"❌ Ошибка VK API: {e}. Проверь токен в .env.")
        return

    log.info(f"🚀 VK worker запущен. Опрос каждые {CHECK_INTERVAL} сек.")

    while True:
        try:
            response = vk.board.getComments(
                group_id=VK_GROUP_ID,
                topic_id=VK_TOPIC_ID,
                count=30,
                sort="desc",
                v="5.199",
            )
            items = response.get("items", [])
            last_seen = get_last_seen()
            max_id = last_seen

            for post in sorted(items, key=lambda p: p["id"]):
                if post["id"] <= last_seen:
                    continue
                for att in post.get("attachments", []):
                    if att.get("type") == "doc" and att["doc"].get("ext") == "pdf":
                        path = download_pdf(att["doc"])
                        if path:
                            queue_pdf(post["id"], path)
                max_id = max(max_id, post["id"])

            if max_id > last_seen:
                set_last_seen(max_id)

        except Captcha:
            log.error("❌ VK требует капчу! Зайди в ВК с этого IP и обнови токен.")
        except Exception as e:
            log.error(f"⚠️ Ошибка в цикле VK: {e}")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()

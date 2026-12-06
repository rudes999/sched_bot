import sqlite3
from config import DB_PATH


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Включаем WAL режим для нормальной работы двух процессов одновременно
    cur.execute("PRAGMA journal_mode=WAL")
    cur.execute("PRAGMA busy_timeout=5000")

    cur.execute("""CREATE TABLE IF NOT EXISTS users (
        tg_id INTEGER PRIMARY KEY,
        role TEXT DEFAULT 'user',
        subgroup INTEGER DEFAULT 2,
        notify BOOLEAN DEFAULT 1
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS base_schedule (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day_of_week TEXT,
        pair_num INTEGER,
        subject TEXT,
        teacher TEXT,
        week_type INTEGER DEFAULT 0,
        is_lab BOOLEAN DEFAULT 0
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS lab_stats (
        teacher TEXT,
        subgroup INTEGER,
        count INTEGER DEFAULT 0,
        PRIMARY KEY (teacher, subgroup)
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS daily_schedule (
        date TEXT,
        pair_num INTEGER,
        subject TEXT,
        subgroup_1 TEXT,
        subgroup_2 TEXT,
        room TEXT,
        note TEXT,
        PRIMARY KEY (date, pair_num)
    )""")

    # НОВАЯ ТАБЛИЦА: Очередь PDF-файлов из ВК
    cur.execute("""CREATE TABLE IF NOT EXISTS vk_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vk_post_id INTEGER UNIQUE,
        file_path TEXT,
        downloaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
        processed BOOLEAN DEFAULT 0
    )""")

    conn.commit()
    conn.close()
    print("✅ БД готова")


if __name__ == "__main__":
    init_db()

import sqlite3
from config import DB_PATH


def get_lab_status(teacher, subgroup=2):
    """Возвращает 'вперёд', 'отстали' или 'наравне' для 2 группы относительно 1"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT count FROM lab_stats WHERE teacher=? AND subgroup=2", (teacher,)
    )
    r2 = cur.fetchone()
    c2 = r2[0] if r2 else 0

    cur.execute(
        "SELECT count FROM lab_stats WHERE teacher=? AND subgroup=1", (teacher,)
    )
    r1 = cur.fetchone()
    c1 = r1[0] if r1 else 0
    conn.close()

    if c2 > c1:
        return "ушли вперёд"
    if c2 < c1:
        return "отстали"
    return "наравне"


def add_lab_count(teacher, subgroup):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO lab_stats (teacher, subgroup, count) VALUES (?, ?, 1)
        ON CONFLICT(teacher, subgroup) DO UPDATE SET count = count + 1""",
        (teacher, subgroup),
    )
    conn.commit()
    conn.close()

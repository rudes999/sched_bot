import sqlite3

conn = sqlite3.connect("bot.db")
# Очищаем очередь от старых тестов
conn.execute("DELETE FROM vk_queue")
# Вставляем фейковые данные, как будто парсер нашел лабу
conn.execute(
    "INSERT INTO vk_queue (vk_post_id, file_path) VALUES (999, 'fake_lab.pdf')"
)
conn.commit()
conn.close()
print("✅ Тестовая лаба добавлена в очередь!")

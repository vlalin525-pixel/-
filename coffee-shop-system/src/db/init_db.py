"""Создание базы данных project.db из schema.sql и seed.sql (ЛР 14)."""
import os
import sqlite3

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, "project.db")


def read_sql(name):
    with open(os.path.join(DB_DIR, name), encoding="utf-8") as f:
        return f.read()


def create_database(path=DB_PATH, with_seed=True):
    """Создаёт БД заново: удаляет старый файл, выполняет схему и тестовые данные."""
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    conn.executescript(read_sql("schema.sql"))
    conn.executescript(read_sql("users.sql"))
    if with_seed:
        conn.executescript(read_sql("seed.sql"))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_database()
    print("База данных создана:", DB_PATH)

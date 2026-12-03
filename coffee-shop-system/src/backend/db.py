"""Работа с базой данных: подключение, чтение и запись данных."""
import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "db", "project.db"
)


def get_connection(path=None):
    conn = sqlite3.connect(path or DB_PATH)
    # В SQLite внешние ключи по умолчанию выключены — включаем для каждого соединения.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def fetch_all(sql, params=(), path=None):
    conn = get_connection(path)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def execute(sql, params=(), path=None):
    conn = get_connection(path)
    try:
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


# ---- Клиенты (CRUD) ----

def get_clients(path=None):
    return fetch_all("SELECT id, fio, phone FROM clients ORDER BY id", path=path)


def get_client(client_id, path=None):
    rows = fetch_all("SELECT id, fio, phone FROM clients WHERE id = ?", (client_id,), path)
    return rows[0] if rows else None


def add_client(fio, phone, path=None):
    return execute("INSERT INTO clients (fio, phone) VALUES (?, ?)", (fio, phone), path)


def phone_taken(phone, exclude_id=None, path=None):
    """Есть ли клиент с таким телефоном (кроме клиента с номером exclude_id)."""
    rows = fetch_all("SELECT id FROM clients WHERE phone = ? AND id != ?", (phone, exclude_id or 0), path)
    return bool(rows)


def update_client(client_id, fio, phone, path=None):
    execute("UPDATE clients SET fio = ?, phone = ? WHERE id = ?", (fio, phone, client_id), path)


def delete_client(client_id, path=None):
    """Удаляет клиента. Возвращает False, если у клиента есть заказы."""
    try:
        execute("DELETE FROM clients WHERE id = ?", (client_id,), path)
        return True
    except sqlite3.IntegrityError:
        return False


# ---- Заказы и меню ----

def get_orders_by_client(client_id, path=None):
    return fetch_all(
        "SELECT id, order_date, total_sum, status FROM orders WHERE client_id = ?",
        (client_id,), path)


def get_orders(path=None):
    return fetch_all(
        "SELECT orders.id, clients.fio, orders.order_date, orders.total_sum, orders.status "
        "FROM orders JOIN clients ON clients.id = orders.client_id ORDER BY orders.id",
        path=path)


def get_menu_items(path=None):
    return fetch_all("SELECT id, name, size, price FROM menu_items ORDER BY id", path=path)


MAX_QUANTITY = 20
MAX_NOTES_LENGTH = 100


def _validate_order(client_id, menu_item_id, quantity, notes, path=None):
    """Проверяет данные заказа. Возвращает (текст ошибки или None, цена позиции, количество)."""
    if not get_client(client_id, path):
        return "Клиент не найден", None, None
    items = fetch_all("SELECT price FROM menu_items WHERE id = ?", (menu_item_id,), path)
    if not items:
        return "Позиция меню не найдена", None, None
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return "Количество должно быть числом", None, None
    if not 1 <= quantity <= MAX_QUANTITY:
        return "Количество должно быть от 1 до %d" % MAX_QUANTITY, None, None
    if notes and len(notes) > MAX_NOTES_LENGTH:
        return "Пожелания не длиннее %d символов" % MAX_NOTES_LENGTH, None, None
    return None, items[0][0], quantity


def _save_order(client_id, menu_item_id, quantity, notes, total, path=None):
    """Сохраняет заказ и его позицию в одной транзакции. Возвращает (успех, номер или ошибка)."""
    conn = get_connection(path)
    try:
        cursor = conn.execute(
            "INSERT INTO orders (client_id, order_date, total_sum, status) VALUES (?, ?, ?, ?)",
            (client_id, datetime.now().strftime("%Y-%m-%d %H:%M"), total, "Оформлен"))
        order_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO order_items (order_id, menu_item_id, quantity, notes) VALUES (?, ?, ?, ?)",
            (order_id, menu_item_id, quantity, notes or None))
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        return False, "Не удалось сохранить заказ"
    finally:
        conn.close()
    return True, order_id


def create_order(client_id, menu_item_id, quantity, notes="", path=None):
    """Создаёт заказ с одной позицией. Возвращает (успех, номер заказа или текст ошибки)."""
    error, price, quantity = _validate_order(client_id, menu_item_id, quantity, notes, path)
    if error:
        return False, error
    return _save_order(client_id, menu_item_id, quantity, notes, price * quantity, path)


if __name__ == "__main__":
    for row in get_clients():
        print(row)

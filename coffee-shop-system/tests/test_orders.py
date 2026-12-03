"""Тесты создания заказа: каждая ветка проверки в create_order (запуск: pytest)."""
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src", "db"))
sys.path.insert(0, os.path.join(ROOT, "src", "backend"))

import db  # noqa: E402
import init_db  # noqa: E402


def make_db():
    path = os.path.join(tempfile.mkdtemp(), "orders.db")
    init_db.create_database(path)
    return path


def orders_count(path):
    return len(db.get_orders(path))


def test_unknown_client_is_rejected():
    path = make_db()
    assert db.create_order(999, 1, 1, "", path) == (False, "Клиент не найден")
    assert orders_count(path) == 2


def test_unknown_menu_item_is_rejected():
    assert db.create_order(1, 999, 1, "", make_db()) == (False, "Позиция меню не найдена")


def test_quantity_must_be_number():
    assert db.create_order(1, 1, "abc", "", make_db()) == (False, "Количество должно быть числом")


def test_quantity_out_of_range_is_rejected():
    path = make_db()
    assert db.create_order(1, 1, 0, "", path)[0] is False
    assert db.create_order(1, 1, 21, "", path)[0] is False
    assert db.create_order(1, 1, 20, "", path)[0] is True


def test_notes_longer_than_limit_is_rejected():
    path = make_db()
    assert db.create_order(1, 1, 1, "x" * 101, path) == (False, "Пожелания не длиннее 100 символов")
    assert db.create_order(1, 1, 1, "x" * 100, path)[0] is True


def test_success_saves_order_and_item_with_correct_total():
    path = make_db()
    ok, order_id = db.create_order(1, 2, 3, "без сахара", path)
    assert ok
    assert db.get_orders(path)[-1][3] == 870.0
    conn = sqlite3.connect(path)
    item = conn.execute("SELECT quantity, notes FROM order_items WHERE order_id = ?", (order_id,)).fetchone()
    conn.close()
    assert item == (3, "без сахара")


def test_failure_on_save_rolls_back_order():
    path = make_db()
    conn = sqlite3.connect(path)
    conn.execute("DROP TABLE order_items")
    conn.commit()
    conn.close()
    assert db.create_order(1, 1, 1, "", path) == (False, "Не удалось сохранить заказ")
    assert orders_count(path) == 2

"""Тесты базы данных и чтения данных (запуск: pytest)."""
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
    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "test.db")
    init_db.create_database(path)
    return path


def table_names(path):
    conn = sqlite3.connect(path)
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    conn.close()
    return {r[0] for r in rows if not r[0].startswith("sqlite_")}


def test_tables_created():
    names = table_names(make_db())
    assert {"clients", "employees", "menu_items", "products",
            "orders", "order_items", "menu_item_products"} <= names


def test_get_clients_returns_seed_data():
    rows = db.get_clients(make_db())
    assert len(rows) == 3
    assert rows[0][1] == "Смирнова Анна"


def test_get_orders_by_client():
    path = make_db()
    assert len(db.get_orders_by_client(1, path)) == 1
    assert db.get_orders_by_client(3, path) == []


def test_foreign_key_blocks_order_for_missing_client():
    conn = db.get_connection(make_db())
    try:
        conn.execute(
            "INSERT INTO orders (client_id, order_date, total_sum, status) "
            "VALUES (999, '2026-12-01', 100, 'Оформлен')"
        )
        raised = False
    except sqlite3.IntegrityError:
        raised = True
    conn.close()
    assert raised


def test_delete_order_cascades_to_items():
    path = make_db()
    conn = db.get_connection(path)
    conn.execute("DELETE FROM orders WHERE id = 2")
    conn.commit()
    left = conn.execute("SELECT COUNT(*) FROM order_items WHERE order_id = 2").fetchone()[0]
    conn.close()
    assert left == 0


def test_client_with_orders_cannot_be_deleted():
    conn = db.get_connection(make_db())
    try:
        conn.execute("DELETE FROM clients WHERE id = 1")
        raised = False
    except sqlite3.IntegrityError:
        raised = True
    conn.close()
    assert raised

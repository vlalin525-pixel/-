"""Тест-кейсы ЛР 28: «чёрный ящик» (классы эквивалентности и границы) и «белый ящик» (покрытие ветвей).

Функция под тестом — create_order (проверка количества 1–20 и длины пожеланий до 100 символов).
"""
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src", "db"))
sys.path.insert(0, os.path.join(ROOT, "src", "backend"))

import db  # noqa: E402
import init_db  # noqa: E402


def new_db():
    path = os.path.join(tempfile.mkdtemp(), "bw.db")
    init_db.create_database(path)
    return path


def check(args, expected_ok, expected_message=None, path=None):
    ok, result = db.create_order(*args, path=path or new_db())
    assert ok is expected_ok
    if expected_message:
        assert result == expected_message


# ---- Чёрный ящик: классы эквивалентности и граничные значения ----


def test_bb_tc1_quantity_lower_bound():
    check((1, 1, 1, ''), True)


def test_bb_tc2_quantity_upper_bound():
    check((1, 1, 20, ''), True)


def test_bb_tc3_quantity_zero():
    check((1, 1, 0, ''), False, 'Количество должно быть от 1 до 20')


def test_bb_tc4_quantity_above_upper_bound():
    check((1, 1, 21, ''), False, 'Количество должно быть от 1 до 20')


def test_bb_tc5_quantity_negative():
    check((1, 1, -5, ''), False, 'Количество должно быть от 1 до 20')


def test_bb_tc6_quantity_middle():
    check((1, 1, 10, ''), True)


def test_bb_tc7_quantity_text():
    check((1, 1, 'abc', ''), False, 'Количество должно быть числом')


def test_bb_tc8_notes_100_chars():
    check((1, 1, 1, 'хххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххх'), True)


def test_bb_tc9_notes_101_chars():
    check((1, 1, 1, 'ххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххххх'), False, 'Пожелания не длиннее 100 символов')


# ---- Белый ящик: покрытие ветвей _validate_order и _save_order ----


def test_wb_wb1_client_not_found():
    check((999, 1, 1, ''), False, 'Клиент не найден')


def test_wb_wb2_menu_item_not_found():
    check((1, 999, 1, ''), False, 'Позиция меню не найдена')


def test_wb3_quantity_not_a_number_branch():
    check((1, 1, "abc", ""), False, "Количество должно быть числом")


def test_wb6_success_path_saves_order():
    check((1, 2, 3, "без сахара"), True)


def test_wb7_save_error_branch():
    path = new_db()
    conn = sqlite3.connect(path)
    conn.execute("DROP TABLE order_items")
    conn.commit()
    conn.close()
    check((1, 1, 1, ""), False, "Не удалось сохранить заказ", path)

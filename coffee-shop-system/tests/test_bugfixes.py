"""Регрессионные тесты исправленных ошибок BUG-001 … BUG-004 (запуск: pytest)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import auth  # noqa: E402,F401  (путь к backend добавляет test_app)
import db  # noqa: E402
import test_app as base  # noqa: E402


def text(response):
    return response.get_data(as_text=True)


def test_bug001_phone_with_letters_is_rejected():
    client = base.as_admin()
    response = client.post("/add_client", data={"fio": "Тестов Тест", "phone": "abc"})
    assert response.status_code == 400
    assert "Введите телефон в формате" in text(response)
    assert len(db.get_clients()) == 3


def test_bug001_valid_phone_formats_are_accepted():
    client = base.as_admin()
    for number, phone in enumerate(["+7 900 123-45-68", "8 (900) 123-45-69", "89001234570"], 1):
        client.post("/add_client", data={"fio": "Клиент %d" % number, "phone": phone})
    assert len(db.get_clients()) == 6


def test_bug001_too_short_phone_is_rejected():
    client = base.as_admin()
    assert client.post("/add_client", data={"fio": "Тестов", "phone": "12345"}).status_code == 400


def test_bug002_client_role_cannot_edit_client():
    client = base.as_client_role()
    response = client.post("/edit_client/1", data={"fio": "Взломанный Клиент", "phone": "+7 900 000-00-00"})
    assert response.status_code == 403
    assert db.get_client(1)[1] == "Смирнова Анна"


def test_bug003_blank_or_short_password_is_rejected():
    client = base.make_client()
    client.post("/register", data={"login": "u1", "password": "      "})
    client.post("/register", data={"login": "u2", "password": "abc"})
    assert auth.check_login("u1", "      ") is None and auth.check_login("u2", "abc") is None
    client.post("/register", data={"login": "u3", "password": "abc123"})
    assert auth.check_login("u3", "abc123") is not None


def test_bug004_duplicate_phone_is_rejected_on_add():
    client = base.as_admin()
    response = client.post("/add_client", data={"fio": "Двойник", "phone": "+7 900 123-45-67"})
    assert response.status_code == 400 and "уже есть" in text(response)
    assert len(db.get_clients()) == 3


def test_bug004_edit_to_other_clients_phone_is_rejected():
    client = base.as_admin()
    response = client.post("/edit_client/1", data={"fio": "Смирнова Анна", "phone": "+7 900 444-55-66"})
    assert response.status_code == 400 and db.get_client(1)[2] == "+7 900 123-45-67"


def test_bug004_client_can_keep_own_phone_when_editing():
    client = base.as_admin()
    client.post("/edit_client/1", data={"fio": "Смирнова Анна Ивановна", "phone": "+7 900 123-45-67"})
    assert db.get_client(1)[1] == "Смирнова Анна Ивановна"

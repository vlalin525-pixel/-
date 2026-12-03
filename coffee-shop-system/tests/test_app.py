"""Тесты веб-приложения: формы, CRUD, вход и роли (запуск: pytest)."""
import logging
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for folder in ("db", "backend"):
    sys.path.insert(0, os.path.join(ROOT, "src", folder))

import app as app_module  # noqa: E402
import auth  # noqa: E402
import db  # noqa: E402
import init_db  # noqa: E402
import services  # noqa: E402


def make_client(login=None, password=None):
    """Новая тестовая БД и тестовый клиент Flask; при необходимости — уже со входом."""
    path = os.path.join(tempfile.mkdtemp(), "test.db")
    init_db.create_database(path)
    db.DB_PATH = path
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    if login:
        client.post("/login", data={"login": login, "password": password})
    return client


def as_admin():
    return make_client("admin", "admin123")


def as_client_role():
    return make_client("client1", "client123")


def text(response):
    return response.get_data(as_text=True)


def test_login_admin_ok():
    assert auth.check_login("admin", "admin123", make_db_path())[1] == "admin"


def make_db_path():
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    init_db.create_database(path)
    return path


def test_login_wrong_password():
    assert auth.check_login("admin", "wrong", make_db_path()) is None


def test_pages_require_login():
    response = make_client().get("/clients")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_client_role_gets_403_on_admin_page():
    response = as_client_role().get("/admin")
    assert response.status_code == 403 and "Доступ запрещён" in text(response)


def test_admin_opens_admin_page():
    response = as_admin().get("/admin")
    assert response.status_code == 200 and "Панель администратора" in text(response)


def test_add_client_via_form():
    client = as_admin()
    client.post("/add_client", data={"fio": "Сидоров Пётр", "phone": "+7 900 000-00-01"})
    assert "Сидоров Пётр" in text(client.get("/clients"))


def test_add_client_empty_field_rejected():
    client = as_admin()
    response = client.post("/add_client", data={"fio": "  ", "phone": "123"})
    assert response.status_code == 400 and "Заполните ФИО и телефон" in text(response)
    assert len(db.get_clients()) == 3


def test_edit_client_phone():
    client = as_admin()
    client.post("/edit_client/1", data={"fio": "Смирнова Анна", "phone": "+7 900 999-99-99"})
    assert db.get_client(1)[2] == "+7 900 999-99-99"


def test_delete_client_without_orders():
    client = as_admin()
    client.post("/delete_client/3")
    assert db.get_client(3) is None


def test_delete_client_with_orders_is_blocked():
    client = as_admin()
    response = client.post("/delete_client/1", follow_redirects=True)
    assert "Нельзя удалить клиента: у него есть заказы" in text(response)
    assert db.get_client(1) is not None


def test_client_role_cannot_delete():
    client = as_client_role()
    assert client.post("/delete_client/3").status_code == 403
    assert db.get_client(3) is not None


def test_register_new_client_user():
    client = make_client()
    client.post("/register", data={"login": "newuser", "password": "pass123"})
    assert auth.check_login("newuser", "pass123")[1] == "client"


def test_create_order_ok():
    as_admin()
    ok, order_id = db.create_order(1, 2, 3, "без сахара")
    assert ok and db.get_orders()[-1][3] == 870.0


def test_create_order_rejects_bad_quantity():
    as_admin()
    assert db.create_order(1, 1, 0)[0] is False
    assert db.create_order(1, 1, "abc")[0] is False


def test_safe_add_client_logs_error_and_does_not_crash():
    as_admin()
    records = []

    class Catcher(logging.Handler):
        def emit(self, record):
            records.append(record.getMessage())

    logging.getLogger().addHandler(Catcher())
    assert services.safe_add_client(None, "+7 900 000-00-00") is False
    assert any("Ошибка добавления клиента" in m for m in records)

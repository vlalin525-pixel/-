"""Веб-приложение кофейни на Flask. Запуск: python src/backend/app.py"""
import os
import re
from functools import wraps

from flask import (Flask, flash, redirect, render_template, request,
                   session, url_for)

import auth
import db
import services

BASE = os.path.dirname(os.path.abspath(__file__))
FRONT = os.path.join(BASE, "..", "frontend")

app = Flask(__name__,
            template_folder=os.path.join(FRONT, "templates"),
            static_folder=os.path.join(FRONT, "static"))
app.secret_key = "coffee-shop-dev-key"  # для учебного проекта

MIN_PASSWORD_LENGTH = 6
PHONE_ALLOWED = re.compile(r"\+?[\d\s\-()]+")


def is_valid_phone(phone):
    """Телефон: цифры, пробелы, дефисы, скобки и «+» в начале; от 10 до 15 цифр."""
    digits = sum(ch.isdigit() for ch in phone)
    return bool(PHONE_ALLOWED.fullmatch(phone)) and 10 <= digits <= 15


def read_client_form():
    """Читает поля формы клиента. Возвращает (ФИО, телефон, текст ошибки или None)."""
    fio = request.form.get("fio", "").strip()
    phone = request.form.get("phone", "").strip()
    if not fio or not phone:
        return fio, phone, "Заполните ФИО и телефон"
    if not is_valid_phone(phone):
        return fio, phone, "Введите телефон в формате +7 900 123-45-67"
    return fio, phone, None


def login_required(view):
    """Декоратор: пускает на страницу только вошедших пользователей."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "role" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    """Декоратор: пускает на страницу только роль admin, остальным отвечает 403."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            return render_template("denied.html"), 403
        return view(*args, **kwargs)
    return wrapper


# ---- Вход и выход ----

@app.route("/")
def index():
    """Главная страница: переход к списку клиентов."""
    return redirect(url_for("clients_page"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """Страница входа: проверяет логин и пароль и сохраняет роль в сессии."""
    error = None
    if request.method == "POST":
        row = auth.check_login(request.form["login"], request.form["password"])
        if row:
            session["user_id"], session["role"] = row
            session["login"] = request.form["login"]
            return redirect(url_for("clients_page"))
        error = "Неверный логин или пароль"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    """Выход из системы: очищает сессию."""
    session.clear()
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    """Регистрация нового клиента с ролью client."""
    error = None
    if request.method == "POST":
        login_value = request.form["login"].strip()
        password = request.form["password"]
        if not login_value or not password.strip():
            error = "Заполните логин и пароль"
        elif len(password) < MIN_PASSWORD_LENGTH:
            error = "Пароль должен содержать не менее %d символов" % MIN_PASSWORD_LENGTH
        elif not auth.add_user(login_value, password, "client"):
            error = "Такой логин уже занят"
        else:
            return redirect(url_for("login"))
    return render_template("register.html", error=error)


# ---- Клиенты: добавление, просмотр, редактирование, удаление ----

@app.route("/clients")
@login_required
def clients_page():
    """Список клиентов."""
    return render_template("clients.html", clients=db.get_clients())


@app.route("/add_client", methods=["GET", "POST"])
@login_required
def add_client_route():
    """Форма и обработка добавления клиента."""
    if request.method == "POST":
        fio, phone, error = read_client_form()
        if error is None and db.phone_taken(phone):
            error = "Клиент с таким телефоном уже есть"
        if error:
            return render_template("client_form.html", client=None, error=error), 400
        if not services.safe_add_client(fio, phone):
            return render_template("client_form.html", client=None,
                                   error="Не удалось сохранить. Попробуйте позже"), 500
        return redirect(url_for("clients_page"))
    return render_template("client_form.html", client=None, error=None)


@app.route("/edit_client/<int:client_id>", methods=["GET", "POST"])
@login_required
@admin_required
def edit_client_route(client_id):
    """Форма и обработка редактирования клиента (только администратор)."""
    client = db.get_client(client_id)
    if client is None:
        flash("Клиент не найден")
        return redirect(url_for("clients_page"))
    if request.method == "POST":
        fio, phone, error = read_client_form()
        if error is None and db.phone_taken(phone, exclude_id=client_id):
            error = "Клиент с таким телефоном уже есть"
        if error:
            return render_template("client_form.html", client=client, error=error), 400
        db.update_client(client_id, fio, phone)
        return redirect(url_for("clients_page"))
    return render_template("client_form.html", client=client, error=None)


@app.route("/delete_client/<int:client_id>", methods=["POST"])
@login_required
@admin_required
def delete_client_route(client_id):
    """Удаление клиента (только администратор); клиента с заказами удалить нельзя."""
    if db.get_client(client_id) is None:
        flash("Клиент не найден")
    elif db.delete_client(client_id):
        flash("Клиент удалён")
    else:
        flash("Нельзя удалить клиента: у него есть заказы")
    return redirect(url_for("clients_page"))


# ---- Заказы и меню ----

@app.route("/orders")
@login_required
def orders_page():
    """Список заказов с именами клиентов."""
    return render_template("orders.html", orders=db.get_orders())


@app.route("/orders/new", methods=["GET", "POST"])
@login_required
def new_order():
    """Форма и обработка оформления нового заказа."""
    error = None
    if request.method == "POST":
        ok, result = db.create_order(
            request.form.get("client_id"), request.form.get("menu_item_id"),
            request.form.get("quantity"), request.form.get("notes", "").strip())
        if ok:
            flash("Заказ №%s оформлен" % result)
            return redirect(url_for("orders_page"))
        error = result
    return render_template("order_form.html", clients=db.get_clients(),
                           items=db.get_menu_items(), error=error)


@app.route("/menu")
@login_required
def menu_page():
    """Список позиций меню (только чтение)."""
    return render_template("menu.html", items=db.get_menu_items())


# ---- Администратор и ошибки ----

@app.route("/admin")
@login_required
@admin_required
def admin_page():
    """Сводка для администратора: число клиентов, заказов и общая сумма."""
    orders = db.get_orders()
    stats = {
        "clients": len(db.get_clients()),
        "orders": len(orders),
        "total": sum(order[3] for order in orders),
    }
    return render_template("admin.html", stats=stats)


@app.errorhandler(500)
def server_error(error):
    """Страница с понятным сообщением вместо трассировки при ошибке 500."""
    return render_template("error.html"), 500


if __name__ == "__main__":
    app.run(debug=True)

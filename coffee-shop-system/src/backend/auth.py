"""Авторизация: проверка входа и регистрация (ЛР 19)."""
import hashlib
import sqlite3

import db


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def check_login(login, password, path=None):
    """Возвращает (id, роль) при верных данных, иначе None."""
    rows = db.fetch_all(
        "SELECT id, role FROM users WHERE login = ? AND password_hash = ?",
        (login, hash_password(password)), path)
    return rows[0] if rows else None


def add_user(login, password, role="client", path=None):
    """Создаёт пользователя. Возвращает False, если такой логин уже есть."""
    try:
        db.execute(
            "INSERT INTO users (login, password_hash, role) VALUES (?, ?, ?)",
            (login, hash_password(password), role), path)
        return True
    except sqlite3.IntegrityError:
        return False

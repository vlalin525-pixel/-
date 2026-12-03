"""Безопасные обёртки над операциями с БД и логирование ошибок (ЛР 20)."""
import logging
import os

import db

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.log")
logging.basicConfig(
    filename=LOG_PATH,
    level=logging.ERROR,
    format="%(asctime)s %(levelname)s %(message)s",
    encoding="utf-8",
)


def safe_add_client(fio, phone, path=None):
    """Добавляет клиента; при любой ошибке пишет её в лог и возвращает False."""
    try:
        db.add_client(fio, phone, path)
        return True
    except Exception as error:  # noqa: BLE001 - ловим всё, чтобы приложение не падало
        logging.error("Ошибка добавления клиента: %s", error)
        return False

"""Проверка целостности файлов проекта по эталонным хешам SHA-256 (ЛР 23).

Запуск:
    python tools/check_integrity.py            # сверить файлы с эталоном
    python tools/check_integrity.py --save     # записать текущие хеши как эталон
Дополнительно: --root <папка проекта>, --reference <файл эталона>.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.dirname(HERE)
DEFAULT_REFERENCE = os.path.join(HERE, "integrity_reference.json")
FILES = ["src/backend/db.py", "src/db/schema.sql", "README.md"]


def file_hash(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        digest.update(f.read())
    return digest.hexdigest()


def current_hashes(root):
    return {name: file_hash(os.path.join(root, name)) for name in FILES}


def option(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    root = option("--root", DEFAULT_ROOT)
    reference_path = option("--reference", DEFAULT_REFERENCE)
    hashes = current_hashes(root)
    if "--save" in sys.argv:
        with open(reference_path, "w", encoding="utf-8") as f:
            json.dump(hashes, f, ensure_ascii=False, indent=2)
        print("Эталон сохранён:", reference_path)
        return 0
    with open(reference_path, encoding="utf-8") as f:
        reference = json.load(f)
    changed = 0
    for name, value in hashes.items():
        status = "OK" if reference.get(name) == value else "ИЗМЕНЁН"
        changed += status != "OK"
        print("%-20s %s" % (name, status))
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())

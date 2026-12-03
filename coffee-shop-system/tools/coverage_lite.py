"""Простое измерение покрытия строк тестами (ЛР 33) без сторонних библиотек.

Запускает все функции test_* из папки tests и считает, какие исполняемые строки
файлов src/backend и src/db были выполнены. Запуск: python tools/coverage_lite.py
Для проекта с установленным pytest-cov то же можно получить командой: pytest --cov=src
"""
import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
TARGETS = ["src/backend/app.py", "src/backend/auth.py", "src/backend/db.py",
           "src/backend/services.py", "src/db/init_db.py"]


def executable_lines(path):
    with open(path, encoding="utf-8") as f:
        source = f.read()
    lines = set()

    def walk(code):
        for _start, _end, line in code.co_lines():
            if line:
                lines.add(line)
        for const in code.co_consts:
            if hasattr(const, "co_code"):
                walk(const)
    walk(compile(source, path, "exec"))
    for node in ast.walk(ast.parse(source)):  # блок «if __name__ == "__main__"» не считаем
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare) \
                and getattr(node.test.left, "id", "") == "__name__":
            lines -= set(range(node.lineno, node.end_lineno + 1))
    return lines


def main():
    targets = {os.path.join(ROOT, t).replace("\\", "/"): t for t in TARGETS}
    hits = {name: set() for name in targets}

    def tracer(frame, event, arg):
        name = frame.f_code.co_filename.replace("\\", "/")
        if name in hits:
            if event == "line" or event == "call":
                hits[name].add(frame.f_lineno)
            return tracer
        return None

    sys.settrace(tracer)
    import importlib
    modules = [importlib.import_module(f[:-3]) for f in sorted(os.listdir(os.path.join(ROOT, "tests")))
               if f.startswith("test_") and f.endswith(".py")]
    total_run = 0
    for module in modules:
        for name in sorted(dir(module)):
            func = getattr(module, name)
            if name.startswith("test_") and callable(func) and func.__module__ == module.__name__:
                func()
                total_run += 1
    sys.settrace(None)
    covered_all = total_all = 0
    print("Тестов выполнено:", total_run)
    for name, rel in targets.items():
        lines = executable_lines(name)
        covered = len(lines & hits[name])
        covered_all += covered
        total_all += len(lines)
        print("%-26s %3d из %3d строк  %5.1f%%" % (rel, covered, len(lines), 100.0 * covered / len(lines)))
    print("ИТОГО %d из %d строк  %.1f%%" % (covered_all, total_all, 100.0 * covered_all / total_all))


if __name__ == "__main__":
    main()

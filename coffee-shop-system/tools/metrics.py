"""Измерение метрик кода (ЛР 21–22, 24, 26).

SLOC, цикломатическая сложность Маккейба, метрики Холстеда и метрики стилистики.
Запуск: python tools/metrics.py [корень проекта]
"""
import ast
import io
import json
import keyword
import math
import os
import re
import sys
import tokenize

UNINFORMATIVE = {"tmp", "temp", "data", "info", "var", "obj", "res", "val", "foo", "bar", "x", "y", "z"}


def project_files(root):
    files = []
    for folder in ("src/backend", "src/db"):
        full = os.path.join(root, folder)
        for name in sorted(os.listdir(full)):
            if name.endswith(".py"):
                files.append(os.path.join(folder, name).replace("\\", "/"))
    return files


def read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return f.read()


def docstring_lines(tree):
    lines = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                lines.update(range(body[0].lineno, body[0].end_lineno + 1))
    return lines


def comment_lines(source):
    result = set()
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type == tokenize.COMMENT:
            result.add(tok.start[0])
    return result


def sloc(source, tree):
    doc = docstring_lines(tree)
    count = 0
    for number, line in enumerate(source.split("\n"), 1):
        text = line.strip()
        if text and not text.startswith("#") and number not in doc:
            count += 1
    return count


class Mccabe(ast.NodeVisitor):
    """M = 1 + число точек принятия решений (вложенные функции считаются отдельно)."""

    def __init__(self, count_bool=True):
        self.points = 0
        self.count_bool = count_bool

    def generic_visit(self, node):
        if isinstance(node, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp, ast.comprehension)):
            self.points += 1
            if isinstance(node, ast.comprehension):
                self.points += len(node.ifs)
        elif isinstance(node, ast.BoolOp) and self.count_bool:
            self.points += len(node.values) - 1
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                self.visit(child)


def functions(tree):
    return [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]


def mccabe(func, count_bool=True):
    visitor = Mccabe(count_bool)
    for stmt in func.body:
        visitor.visit(stmt)
    return visitor.points + 1


def halstead(source, func):
    lines = source.split("\n")[func.lineno - 1:func.end_lineno]
    text = "\n".join(lines)
    operators, operands = [], []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.OP:
            operators.append(tok.string)
        elif tok.type == tokenize.NAME:
            (operators if keyword.iskeyword(tok.string) else operands).append(tok.string)
        elif tok.type in (tokenize.NUMBER, tokenize.STRING):
            operands.append(tok.string)
    n1, n2 = len(set(operators)), len(set(operands))
    big_n1, big_n2 = len(operators), len(operands)
    eta, big_n = n1 + n2, big_n1 + big_n2
    volume = big_n * math.log2(eta)
    difficulty = (n1 / 2) * (big_n2 / n2)
    return {"n1": n1, "n2": n2, "N1": big_n1, "N2": big_n2, "eta": eta, "N": big_n,
            "V": round(volume, 1), "D": round(difficulty, 1)}


def max_depth(func):
    def depth(node, level):
        best = level
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            step = 1 if isinstance(child, (ast.If, ast.For, ast.While, ast.Try, ast.With)) else 0
            best = max(best, depth(child, level + step))
        return best
    return depth(func, 0)


def identifiers(tree):
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            names.append(node.name)
        elif isinstance(node, ast.arg):
            names.append(node.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.append(node.id)
    return names


def commented_out_blocks(source):
    blocks, run = 0, 0
    for line in source.split("\n"):
        text = line.strip()
        if text.startswith("#") and re.search(r"[=()\[\]:]", text[1:]) and not text.startswith("# ----"):
            run += 1
        else:
            if run > 5:
                blocks += 1
            run = 0
    return blocks + (1 if run > 5 else 0)


def duplication(source):
    lines = [re.sub(r"\s+", " ", l.strip()) for l in source.split("\n")]
    lines = [l for l in lines if l and not l.startswith("#") and not l.startswith(("import ", "from "))]
    windows = [tuple(lines[i:i + 4]) for i in range(len(lines) - 3)]
    seen, dup = {}, 0
    for w in windows:
        seen[w] = seen.get(w, 0) + 1
    dup = sum(1 for w in windows if seen[w] > 1)
    return round(100.0 * dup / len(windows), 1) if windows else 0.0


def measure(root):
    report = {"files": {}, "functions": {}}
    for rel in project_files(root):
        source = read(root, rel)
        tree = ast.parse(source)
        size = sloc(source, tree)
        ids = identifiers(tree)
        comments = len(comment_lines(source)) + len(docstring_lines(tree))
        funcs = functions(tree)
        report["files"][rel] = {
            "sloc": size,
            "avg_name_len": round(sum(map(len, ids)) / len(ids), 1),
            "bad_names": sum(1 for n in ids if n in UNINFORMATIVE),
            "comment_density": round(100.0 * comments / size, 1),
            "max_func_len": max((f.end_lineno - f.lineno + 1 for f in funcs), default=0),
            "max_depth": max((max_depth(f) for f in funcs), default=0),
            "long_lines": sum(1 for l in source.split("\n") if len(l) > 120),
            "dead_blocks": commented_out_blocks(source),
            "duplication": duplication(source),
        }
        for f in funcs:
            report["functions"]["%s::%s" % (rel, f.name)] = {
                "M": mccabe(f), "M_without_bool": mccabe(f, count_bool=False),
                "lines": f.end_lineno - f.lineno + 1, "halstead": halstead(source, f)}
    return report


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    result = measure(folder)
    if "--json" in sys.argv:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        for rel, m in result["files"].items():
            print(rel, m)
        for name, m in sorted(result["functions"].items(), key=lambda kv: -kv[1]["M"])[:10]:
            print("M=%-2d lines=%-3d %s" % (m["M"], m["lines"], name))

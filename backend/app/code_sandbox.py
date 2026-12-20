from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
import time
from typing import Any

MAX_CODE_LEN = 4000
MAX_STDIN_LEN = 1000
MAX_OUTPUT_LEN = 8000

ALLOWED_MODULES = frozenset({
    "math",
    "itertools",
    "functools",
    "collections",
    "string",
    "re",
    "fractions",
    "decimal",
    "bisect",
    "heapq",
    "statistics",
    "operator",
    "random",
})

FORBIDDEN_NAMES = frozenset({
    "open",
    "eval",
    "exec",
    "compile",
    "__import__",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
    "dir",
    "breakpoint",
    "help",
    "memoryview",
    "format",
})

FORBIDDEN_ATTRS = frozenset({
    "format",
    "format_map",
    "mro",
    "subclasses",
    "globals",
    "builtins",
    "code",
    "closure",
    "frame",
    "back",
    "gi_frame",
    "cr_frame",
})

_RUNNER_SCRIPT = r"""
import builtins
import io
import json
import sys
import time
import traceback

try:
    import resource
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    except Exception:
        pass
    try:
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    except Exception:
        pass
    try:
        mem_limit = 256 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_limit, mem_limit))
    except Exception:
        pass
    try:
        resource.setrlimit(resource.RLIMIT_NPROC, (16, 16))
    except Exception:
        pass
except Exception:
    pass

payload = json.loads(sys.stdin.read())
code = payload["code"]
stdin_data = payload.get("stdin", "")
allowed = set(payload["allowed"])
max_out = int(payload["max_out"])

orig_import = builtins.__import__

def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    root = name.split(".", 1)[0]
    if level != 0 or root not in allowed:
        raise ImportError(f"Модуль '{name}' запрещён в песочнице.")
    return orig_import(name, globals, locals, fromlist, level)

SAFE_BUILTIN_NAMES = (
    "abs", "all", "any", "bin", "bool", "bytearray", "bytes", "callable",
    "chr", "complex", "dict", "divmod", "enumerate", "filter", "float",
    "frozenset", "hash", "hex", "int", "isinstance", "issubclass",
    "iter", "len", "list", "map", "max", "min", "next", "oct", "ord",
    "pow", "print", "range", "repr", "reversed", "round", "set", "slice",
    "sorted", "str", "sum", "tuple", "type", "zip",
    "ArithmeticError", "AssertionError", "AttributeError", "EOFError",
    "Exception", "ImportError", "IndexError", "KeyError", "LookupError",
    "NameError", "OverflowError", "RecursionError", "RuntimeError",
    "StopIteration", "SyntaxError", "TypeError", "ValueError", "ZeroDivisionError",
)

safe_builtins = {k: getattr(builtins, k) for k in SAFE_BUILTIN_NAMES if hasattr(builtins, k)}
safe_builtins["__import__"] = safe_import

stdin_buf = io.StringIO(stdin_data)
def safe_input(prompt=""):
    if prompt:
        out_buf.write(str(prompt))
    line = stdin_buf.readline()
    if line == "":
        raise EOFError("Входные данные закончились.")
    return line.rstrip("\r\n")

safe_builtins["input"] = safe_input

out_buf = io.StringIO()
err_buf = io.StringIO()
old_stdout, old_stderr = sys.stdout, sys.stderr
t0 = time.perf_counter()
ok = True
try:
    compiled = compile(code, "<sandbox>", "exec")
    sys.stdout = out_buf
    sys.stderr = err_buf
    env = {"__builtins__": safe_builtins, "__name__": "__main__"}
    exec(compiled, env, env)
except BaseException as exc:
    ok = False
    sys.stderr = err_buf
    if isinstance(exc, (SyntaxError, ImportError)):
        err_buf.write(f"{type(exc).__name__}: {exc}\n")
    else:
        tb_lines = traceback.format_exception(type(exc), exc, exc.__traceback__)
        err_buf.write("".join(tb_lines[-3:]))
finally:
    sys.stdout = old_stdout
    sys.stderr = old_stderr
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

stdout_val = out_buf.getvalue()
stderr_val = err_buf.getvalue()
if len(stdout_val) > max_out:
    stdout_val = stdout_val[:max_out] + "\n... [вывод обрезан]"
if len(stderr_val) > max_out:
    stderr_val = stderr_val[:max_out] + "\n... [вывод обрезан]"

sys.stdout.write(json.dumps({
    "ok": ok,
    "stdout": stdout_val,
    "stderr": stderr_val,
    "elapsed_ms": elapsed_ms,
    "timed_out": False,
}))
"""


def _validate_ast(code: str) -> str | None:
    try:
        tree = ast.parse(code, filename="<sandbox>")
    except SyntaxError as exc:
        line = f" (строка {exc.lineno})" if exc.lineno else ""
        return f"Синтаксическая ошибка{line}: {exc.msg}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                if root not in ALLOWED_MODULES:
                    return (
                        f"Импорт модуля «{alias.name}» запрещён. "
                        f"Доступны: {', '.join(sorted(ALLOWED_MODULES))}."
                    )
        elif isinstance(node, ast.ImportFrom):
            if node.level != 0 or not node.module:
                return "Относительные импорты запрещены в песочнице."
            root = node.module.split(".", 1)[0]
            if root not in ALLOWED_MODULES:
                return (
                    f"Импорт из модуля «{node.module}» запрещён. "
                    f"Доступны: {', '.join(sorted(ALLOWED_MODULES))}."
                )
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") or node.attr in FORBIDDEN_ATTRS:
                return f"Доступ к служебному атрибуту «{node.attr}» запрещён."
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_NAMES:
                return f"Использование «{node.id}» запрещено в песочнице."
    return None


def run_python_sandbox(code: str, stdin_data: str = "", timeout_sec: float = 2.0) -> dict[str, Any]:
    if not code or not code.strip():
        return {
            "ok": False,
            "stdout": "",
            "stderr": "Код пуст — напиши программу и нажми «Запустить».",
            "elapsed_ms": 0,
            "timed_out": False,
        }
    if len(code) > MAX_CODE_LEN:
        return {
            "ok": False,
            "stdout": "",
            "stderr": f"Код слишком длинный (максимум {MAX_CODE_LEN} символов).",
            "elapsed_ms": 0,
            "timed_out": False,
        }
    if len(stdin_data) > MAX_STDIN_LEN:
        return {
            "ok": False,
            "stdout": "",
            "stderr": f"Слишком большой ввод stdin (максимум {MAX_STDIN_LEN} символов).",
            "elapsed_ms": 0,
            "timed_out": False,
        }

    ast_err = _validate_ast(code)
    if ast_err is not None:
        return {
            "ok": False,
            "stdout": "",
            "stderr": ast_err,
            "elapsed_ms": 0,
            "timed_out": False,
        }

    payload = json.dumps({
        "code": code,
        "stdin": stdin_data,
        "allowed": sorted(ALLOWED_MODULES),
        "max_out": MAX_OUTPUT_LEN,
    })

    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="bs_py_") as tmpdir:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", _RUNNER_SCRIPT],
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_sec + 0.5,
                cwd=tmpdir,
                env={"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
            )
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "stdout": "",
                "stderr": f"Превышен лимит времени выполнения ({int(timeout_sec)} сек). Проверь бесконечный цикл!",
                "elapsed_ms": int(timeout_sec * 1000),
                "timed_out": True,
            }

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    raw = (proc.stdout or "").strip()
    if raw:
        try:
            data = json.loads(raw)
            return {
                "ok": bool(data.get("ok")),
                "stdout": str(data.get("stdout", "")),
                "stderr": str(data.get("stderr", "")),
                "elapsed_ms": int(data.get("elapsed_ms", elapsed_ms)),
                "timed_out": bool(data.get("timed_out", False)),
            }
        except json.JSONDecodeError:
            pass

    err_text = (proc.stderr or "").strip()
    if proc.returncode != 0 and ("CPU time" in err_text or proc.returncode in (-24, 152, -9, 137)):
        return {
            "ok": False,
            "stdout": "",
            "stderr": f"Превышен лимит времени выполнения ({int(timeout_sec)} сек). Проверь бесконечный цикл!",
            "elapsed_ms": int(timeout_sec * 1000),
            "timed_out": True,
        }
    return {
        "ok": False,
        "stdout": "",
        "stderr": err_text or "Ошибка выполнения в песочнице.",
        "elapsed_ms": elapsed_ms,
        "timed_out": False,
    }

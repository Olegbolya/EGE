from __future__ import annotations

import ast
import json
import math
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
    "__builtins__",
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

# Resource support is mandatory. A platform without it must use the isolated
# tools service or the text-only alternative, not an unrestricted subprocess.
try:
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    mem_limit = 256 * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (mem_limit, mem_limit))
    resource.setrlimit(resource.RLIMIT_NPROC, (16, 16))
except (ImportError, OSError, ValueError):
    sys.stdout.write(json.dumps({"ok":False,"stdout":"","stderr":"Ограничения процесса недоступны. Используйте изолированный сервис или разбор кода без запуска.","elapsed_ms":0,"timed_out":False}))
    sys.exit(0)

payload = json.loads(sys.stdin.read())
code = payload["code"]
stdin_data = payload.get("stdin", "")
allowed = set(payload["allowed"])
max_out = int(payload["max_out"])

orig_import = builtins.__import__

# Export only explicit educational APIs. Returning a raw module would expose
# transitive helpers such as operator.attrgetter or string.Formatter, which can
# bypass a syntax-only private-attribute check. This still supplements, not
# replaces, the isolated read-only, no-egress worker container.
EXPORTS = {
    "math": "acos acosh asin asinh atan atan2 atanh cbrt ceil comb copysign cos cosh degrees dist e erf erfc exp exp2 expm1 fabs factorial floor fmod frexp fsum gamma gcd hypot inf isclose isfinite isinf isnan isqrt lcm ldexp lgamma log log10 log1p log2 modf nan nextafter perm pi pow prod radians remainder sin sinh sqrt tan tanh tau trunc ulp",
    "itertools": "accumulate batched chain combinations combinations_with_replacement compress count cycle dropwhile filterfalse groupby islice pairwise permutations product repeat starmap takewhile tee zip_longest",
    "functools": "reduce partial cache lru_cache cmp_to_key",
    "collections": "Counter defaultdict deque namedtuple OrderedDict",
    "string": "ascii_letters ascii_lowercase ascii_uppercase digits hexdigits octdigits punctuation printable whitespace",
    "re": "compile escape findall finditer fullmatch match search split sub subn ASCII A DEBUG DOTALL S IGNORECASE I MULTILINE M VERBOSE X UNICODE U",
    "fractions": "Fraction",
    "decimal": "Decimal Context getcontext localcontext ROUND_CEILING ROUND_DOWN ROUND_FLOOR ROUND_HALF_DOWN ROUND_HALF_EVEN ROUND_HALF_UP ROUND_UP ROUND_05UP",
    "bisect": "bisect bisect_left bisect_right insort insort_left insort_right",
    "heapq": "heappush heappop heapify heapreplace heappushpop merge nlargest nsmallest",
    "statistics": "mean fmean geometric_mean harmonic_mean median median_low median_high median_grouped mode multimode quantiles pstdev pvariance stdev variance covariance correlation linear_regression",
    "operator": "add sub mul truediv floordiv mod pow neg pos abs and_ or_ xor invert lshift rshift eq ne lt le gt ge not_ truth is_ is_not itemgetter index countOf indexOf contains concat",
    "random": "seed random randint randrange choice choices sample shuffle uniform triangular getrandbits randbytes gauss normalvariate getstate setstate",
}
import types
module_cache = {}
def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level != 0 or name not in allowed or name not in EXPORTS:
        raise ImportError(f"Модуль '{name}' запрещён в песочнице.")
    exports = EXPORTS[name].split()
    if any(item != "*" and item not in exports for item in (fromlist or ())):
        raise ImportError("Служебный или небезопасный импорт недоступен.")
    if name not in module_cache:
        module = orig_import(name)
        public = types.ModuleType(name)
        for item in exports:
            if hasattr(module,item):
                setattr(public,item,getattr(module,item))
        module_cache[name] = public
    return module_cache[name]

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

class BoundedOutput:
    def __init__(self):
        self.parts=[];self.length=0;self.truncated=False
    def write(self,text):
        text=str(text);remaining=max_out-self.length
        if len(text)>remaining:self.truncated=True
        if remaining>0:
            part=text[:remaining];self.parts.append(part);self.length+=len(part)
        return len(text)
    def flush(self):pass
    def getvalue(self):
        return "".join(self.parts)+("\n... [вывод обрезан]" if self.truncated else "")
out_buf = BoundedOutput()
err_buf = BoundedOutput()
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
                if alias.name not in ALLOWED_MODULES or (alias.asname and alias.asname.startswith("__")):
                    return (
                        f"Импорт модуля «{alias.name}» запрещён. "
                        f"Доступны: {', '.join(sorted(ALLOWED_MODULES))}."
                    )
        elif isinstance(node, ast.ImportFrom):
            if node.level != 0 or not node.module:
                return "Относительные импорты запрещены в песочнице."
            root = node.module.split(".", 1)[0]
            if node.module not in ALLOWED_MODULES or any(alias.name.startswith("_") or (alias.asname and alias.asname.startswith("__")) for alias in node.names):
                return (
                    f"Импорт из модуля «{node.module}» запрещён. "
                    f"Доступны: {', '.join(sorted(ALLOWED_MODULES))}."
                )
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr in FORBIDDEN_ATTRS:
                return f"Доступ к служебному атрибуту «{node.attr}» запрещён."
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_NAMES or (node.id.startswith("__") and node.id != "__name__"):
                return f"Использование «{node.id}» запрещено в песочнице."
    return None


def run_python_sandbox(code: str, stdin_data: str = "", timeout_sec: float = 2.0) -> dict[str, Any]:
    timeout_sec = max(0.1, min(2.0, float(timeout_sec))) if math.isfinite(float(timeout_sec)) and float(timeout_sec)>0 else 2.0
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
            # Only stdlib educational modules are supported. Do not initialize
            # global site packages/startup hooks inside the restricted child.
            proc = subprocess.run(
                [sys.executable, "-I", "-S", "-c", _RUNNER_SCRIPT],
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
                "stderr": f"Превышен лимит времени выполнения ({timeout_sec:g} сек). Проверь бесконечный цикл!",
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
            "stderr": f"Превышен лимит времени выполнения ({timeout_sec:g} сек). Проверь бесконечный цикл!",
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

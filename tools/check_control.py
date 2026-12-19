#!/usr/bin/env python3
"""Check the mechanical points of docs/control-contract.md and docs/winui-coverage.json."""

from __future__ import annotations

import argparse
import ast
import json
import os
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
X_NS = "{http://schemas.microsoft.com/winfx/2006/xaml}"

CONTRACT_POINTS = (
    "template",
    "states",
    "keyboard",
    "pointer",
    "touch",
    "pen",
    "automation",
    "mirroring",
    "density",
    "themes",
    "text_size",
    "gallery_page",
    "matrix_row",
    "test_file",
)

# Four Phase-1 controls shipped in D01 T01 §7 before Phase-3 authoring sections existed.
# Every deferred point is explicitly assigned to its owning Phase-3 section; any other failure fails --all.
PHASE1_DEFERRED_OBLIGATIONS: dict[str, dict[str, str]] = {
    ctrl: {
        "states": "D05 T01 §55",
        "keyboard": "D05 T01 §6",
        "pointer": "D05 T01 §6",
        "touch": "D05 T01 §6",
        "pen": "D05 T01 §6",
        "automation": "D05 T01 §5",
        "mirroring": "D05 T01 §55",
        "density": "D05 T01 §55",
        "themes": "D05 T01 §55",
        "text_size": "D05 T01 §55",
        "gallery_page": "D05 T01 §30",
        "matrix_row": "D05 T01 §55",
        "test_file": "D05 T01 §55",
    }
    for ctrl in ("button", "listview", "textbox", "toggle")
}

# Exact (folder -> (exclusion_category, exact_reason)) allowlist: prevents swapping category or explanation.
EXACT_ALLOWED_EXCLUSIONS: dict[str, tuple[str, str]] = {
    "Charts": ("tests-only-in-pinned-commit", "Charts has only tests in the pinned WinUI commit"),
    "Common": ("winui-internal-helper", "Shared WinUI C++ helper utilities"),
    "CommonManaged": ("winui-build-infrastructure", "Managed C# WinUI build helpers"),
    "DllHost": ("winui-build-infrastructure", "WinUI DLL host scaffolding"),
    "Generated": ("winui-build-infrastructure", "WinUI codegen output folder"),
    "Lightup": ("winui-internal-helper", "WinUI OS version light-up shim"),
    "MapControl": ("service-map-provider", "MapControl is a service of a map provider"),
    "Microsoft.UI.Xaml.Design": ("winui-build-infrastructure", "Visual Studio designer metadata package"),
    "Microsoft.UI.Xaml.FrameworkPackagePRI": ("winui-build-infrastructure", "WinUI PRI resource packaging"),
    "ResourceHelper": ("winui-internal-helper", "WinUI resource lookup helper"),
    "Telemetry": ("winui-build-infrastructure", "WinUI telemetry instrumentation"),
    "TestHooks": ("winui-build-infrastructure", "WinUI internal test hooks"),
    "WebView2": ("service-browser", "WebView2 is a service of a browser"),
    "dll": ("winui-build-infrastructure", "WinUI DLL entry and exports"),
    "dll-tabular": ("winui-build-infrastructure", "WinUI tabular DLL packaging"),
    "inc": ("winui-internal-helper", "Shared WinUI C++ headers"),
}

CHARTS_EXPECTED_ENTRIES = {"APITests", "InteractionTests", "TestUI"}


def load_valid_todo_refs(root: pathlib.Path) -> set[str]:
    """Parse actual TODO markdown files under todo/ to build the authoritative set of Dxx Tyy §N refs."""
    todo_dir = root / "todo"
    refs: set[str] = set()
    if not todo_dir.is_dir():
        return refs
    for domain_dir in sorted(todo_dir.iterdir()):
        if not domain_dir.is_dir():
            continue
        dm = re.match(r"^(\d{2})-", domain_dir.name)
        if not dm:
            continue
        dom = dm.group(1)
        for md in sorted(domain_dir.glob("TODO-*.md")):
            tm = re.match(r"^TODO-(\d{2})-", md.name)
            if not tm:
                continue
            tid = tm.group(1)
            for ln in md.read_text(encoding="utf-8").splitlines():
                sm = re.match(r"^## (\d+)\.\s+", ln)
                if sm:
                    refs.add(f"D{dom} T{tid} §{sm.group(1)}")
    return refs


def strip_c_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def has_raw_color_literal(c_source: str) -> list[str]:
    """Detect raw 6-to-8 hex digit colour literals including C integer suffixes (u, U, l, L, ul, ull).

    Exempts ONLY context-verified non-colour operations:
    - Unicode upper bound 0x10FFFF in relational comparisons (<, >, <=, >=, ==, !=).
    - Bitwise channel masks (0x00FFFFFF, 0xFF000000, 0xFFFFFFFF) immediately preceded by a bitwise operator (&, |, ^, ~).
    Colour assignments such as 'unsigned fill = 0xFF000000u;' are ALWAYS rejected.
    """
    clean = strip_c_comments(c_source)
    bad: list[str] = []
    for m in re.finditer(r"\b0[xX][0-9A-Fa-f]{6,8}(?:[uUlL]{0,3})\b", clean):
        tok = m.group(0)
        val = tok.rstrip("uUlL").lower()
        prefix = clean[max(0, m.start() - 8) : m.start()].rstrip()
        if val == "0x10ffff" and re.search(r"(?:<=|>=|==|!=|<|>)$", prefix):
            continue
        if val in {"0x00ffffff", "0xff000000", "0xffffffff"} and re.search(r"(?:&|\||\^|~)$", prefix):
            continue
        bad.append(tok)
    return bad


def find_c_func_body(c_clean: str, pattern: str) -> str | None:
    m = re.search(rf"\b(?:{pattern})\s*\([^)]*\)\s*\{{", c_clean, re.S)
    if not m:
        return None
    start = m.end()
    depth = 1
    i = start
    n = len(c_clean)
    in_str: str | None = None
    while i < n and depth > 0:
        ch = c_clean[i]
        if in_str is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_str:
                in_str = None
        else:
            if ch in ('"', "'"):
                in_str = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return c_clean[start:i]
        i += 1
    return None


def _is_nonempty_body(body: str | None) -> bool:
    if body is None:
        return False
    stripped = re.sub(r"\s+", "", body)
    return len(stripped) > 0 and stripped not in {";", "return0;"}


def _load_missing_reference_controls(root: pathlib.Path) -> dict[str, str]:
    pkg_path = root / "reference" / "package.json"
    if not pkg_path.is_file():
        return {}
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for entry in pkg.get("missing_controls", []):
        if isinstance(entry, dict) and isinstance(entry.get("control"), str) and isinstance(entry.get("compiled_template"), str):
            out[entry["control"]] = entry["compiled_template"]
    return out


def _ast_has_skip_call(node: ast.AST) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            fn = sub.func
            if isinstance(fn, ast.Attribute) and fn.attr == "skipTest":
                return True
            if isinstance(fn, ast.Name) and fn.id == "SkipTest":
                return True
    return False


def _ast_has_assert_call(node: ast.AST) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Assert):
            return True
        if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and sub.func.attr.startswith("assert"):
            return True
    return False


def _ast_string_and_id_tokens(node: ast.AST) -> str:
    """Extract only executable AST string literals and identifiers (ignoring all comments)."""
    parts: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            parts.append(sub.value)
        elif isinstance(sub, ast.Name):
            parts.append(sub.id)
        elif isinstance(sub, ast.Attribute):
            parts.append(sub.attr)
    return "\n".join(parts)


def _eval_int_macro(expr: str) -> int | None:
    """Safely evaluate a C integer constant expression (e.g. '40', '(40 - 10)', '40u') to int, else None."""
    s = re.sub(r"\b(\d+)[uUlL]+\b", r"\1", expr.strip())
    if not s:
        return None
    try:
        tree = ast.parse(s, mode="eval")
    except SyntaxError:
        return None

    def _ev(n: ast.AST) -> int:
        if isinstance(n, ast.Expression):
            return _ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, int) and not isinstance(n.value, bool):
            return int(n.value)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            v = _ev(n.operand)
            return v if isinstance(n.op, ast.UAdd) else -v
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Div)):
            a, b = _ev(n.left), _ev(n.right)
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            if b == 0:
                raise ValueError("div by zero")
            # C integer division truncates toward zero (not Python floor division).
            return (abs(a) // abs(b)) * (-1 if (a < 0) ^ (b < 0) else 1)
        raise ValueError("unsupported expression")

    try:
        return _ev(tree)
    except ValueError:
        return None


def _is_skipped_node(node: ast.AST) -> bool:
    for dec in getattr(node, "decorator_list", ()):
        dec_src = ast.unparse(dec)
        if any(tok in dec_src for tok in ("skip", "expectedFailure")):
            return True
    return _ast_has_skip_call(node)


def _run_test_file_assertion_counts(test_text: str, test_path: pathlib.Path | None = None) -> tuple[bool, dict[str, int]]:
    """Execute unittest methods in test_path (or temp file with test_text) in an isolated subprocess,
    instrumenting unittest.TestCase.assert* methods so unreachable/skipped/early-return assertions count as 0."""
    runner = r"""
import importlib.util, json, pathlib, sys, unittest

test_file = pathlib.Path(sys.argv[1])
counts = {}
current_test = [None]

orig_run = unittest.TestCase.run
def _wrapped_run(self, result=None):
    prev = current_test[0]
    current_test[0] = self._testMethodName
    counts.setdefault(self._testMethodName, 0)
    try:
        return orig_run(self, result)
    finally:
        current_test[0] = prev
unittest.TestCase.run = _wrapped_run

for attr in list(dir(unittest.TestCase)):
    if attr.startswith("assert") and callable(getattr(unittest.TestCase, attr)):
        orig = getattr(unittest.TestCase, attr)
        def _make_wrap(fn):
            def _wrapped(self, *args, **kwargs):
                name = current_test[0]
                if name is not None:
                    counts[name] = counts.get(name, 0) + 1
                return fn(self, *args, **kwargs)
            return _wrapped
        setattr(unittest.TestCase, attr, _make_wrap(orig))

spec = importlib.util.spec_from_file_location("_im_checked_control_test", str(test_file))
if spec is None or spec.loader is None:
    print(json.dumps({"ok": False, "counts": {}}))
    sys.exit(0)
mod = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(mod)
except BaseException:
    print(json.dumps({"ok": False, "counts": {}}))
    sys.exit(0)

suite = unittest.defaultTestLoader.loadTestsFromModule(mod)
import io
buf = io.StringIO()
res = unittest.TextTestRunner(stream=buf, verbosity=0).run(suite)
ok = res.testsRun > 0 and len(res.skipped) == 0 and len(res.errors) == 0
print(json.dumps({"ok": ok, "counts": counts}))
"""
    import json as _json
    import os as _os
    import shutil as _shutil
    import subprocess as _sp
    import tempfile as _tf

    env = _os.environ.copy()
    if not (env.get("CC") or _shutil.which("cc") or _shutil.which("clang") or _shutil.which("gcc")):
        try:
            sys.path.insert(0, str(ROOT / "tools"))
            import bootstrap as _bs
            cand = _bs.ensure_llvm() / "bin" / ("clang.exe" if _os.name == "nt" else "clang")
            if cand.is_file():
                env["CC"] = str(cand)
        except Exception:
            pass

    def _exec(path: pathlib.Path) -> tuple[bool, dict[str, int]]:
        try:
            proc = _sp.run(
                [sys.executable, "-B", "-c", runner, str(path)],
                capture_output=True, text=True, timeout=60, env=env,
            )
        except Exception:
            return False, {}
        if proc.returncode != 0:
            return False, {}
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        if not lines:
            return False, {}
        try:
            data = _json.loads(lines[-1])
        except Exception:
            return False, {}
        return bool(data.get("ok")), {str(k): int(v) for k, v in data.get("counts", {}).items()}

    if test_path is not None and test_path.is_file():
        return _exec(test_path)
    with _tf.TemporaryDirectory() as td:
        tmp_f = pathlib.Path(td) / "test_probe.py"
        tmp_f.write_text(test_text, encoding="utf-8")
        return _exec(tmp_f)


def _check_control_test_file(test_text: str, name: str, test_path: pathlib.Path | None = None) -> tuple[bool, bool]:
    """Return (has_executable_registry_test, has_executable_behaviour_test) by matching required symbols
    in unittest.TestCase methods AND executing the test file to verify >= 1 runtime assertion executed
    with zero skips and zero failures."""
    if not test_text.strip():
        return False, False
    try:
        tree = ast.parse(test_text)
    except SyntaxError:
        return False, False
    for top in tree.body:
        if isinstance(top, ast.FunctionDef) and top.name == "setUpModule" and _ast_has_skip_call(top):
            return False, False
    reg_methods: set[str] = set()
    beh_methods: set[str] = set()
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        is_tc = any(
            (isinstance(b, ast.Attribute) and b.attr == "TestCase")
            or (isinstance(b, ast.Name) and b.id == "TestCase")
            for b in node.bases
        )
        if not is_tc or _is_skipped_node(node):
            continue
        fixture_skips = any(
            isinstance(m, ast.FunctionDef) and m.name in ("setUp", "setUpClass") and _ast_has_skip_call(m)
            for m in node.body
        )
        if fixture_skips:
            continue
        for item in node.body:
            if isinstance(item, ast.FunctionDef) and item.name.startswith("test_"):
                if _is_skipped_node(item) or not _ast_has_assert_call(item):
                    continue
                tokens = _ast_string_and_id_tokens(item)
                if (
                    f"im_template_{name}" in tokens
                    and "IM_CONTROL_TEMPLATE_KEY" in tokens
                    and "im_templates" in tokens
                    and "IM_TEMPLATE_COUNT" in tokens
                ):
                    reg_methods.add(item.name)
                if f"im_{name}_activate" in tokens or f"im_{name}_init" in tokens:
                    beh_methods.add(item.name)
    if not reg_methods and not beh_methods:
        return False, False
    run_ok, counts = _run_test_file_assertion_counts(test_text, test_path=test_path)
    if not run_ok:
        return False, False
    has_reg = any(counts.get(m, 0) > 0 for m in reg_methods)
    has_beh = any(counts.get(m, 0) > 0 for m in beh_methods)
    return has_reg, has_beh


def load_control_cases(root: pathlib.Path, name: str) -> tuple[list[dict] | None, str | None, str | None]:
    """Load reference/cases/<name>.json or reference/template_cases/<name>.json using reference/run.py's loader.

    Returns (cases_for_control, ref_mode, error_message).
    """
    pkg_path = root / "reference" / "cases" / f"{name}.json"
    tpl_path = root / "reference" / "template_cases" / f"{name}.json"
    if pkg_path.is_file() and tpl_path.is_file():
        return None, None, f"conflicting manifests: both {pkg_path.name} and template_cases/{tpl_path.name} exist"
    if pkg_path.is_file():
        case_path, mode = pkg_path, "winui_package"
    elif tpl_path.is_file():
        camel = "".join(part.capitalize() for part in name.split("_"))
        missing_map = _load_missing_reference_controls(root)
        if camel not in missing_map:
            return (
                None,
                "compiled_template",
                f"compiled_template fallback not permitted for {camel!r}: not listed in reference/package.json missing_controls",
            )
        case_path, mode = tpl_path, "compiled_template"
    else:
        return None, None, f"missing reference/cases/{name}.json or reference/template_cases/{name}.json"

    ref_dir = str(ROOT / "reference")
    added = False
    if ref_dir not in sys.path:
        sys.path.insert(0, ref_dir)
        added = True
    try:
        import run as ref_run

        specs = ref_run.load_case_specs(case_path)
    except Exception as exc:
        return None, mode, f"{case_path.name}: rejected by reference/run.py: {exc}"
    finally:
        if added and ref_dir in sys.path:
            sys.path.remove(ref_dir)

    matching = [c for c in specs.values() if c.get("case_group") == name]
    if not matching:
        return None, mode, f"{case_path.name}: no cases with case_group={name!r}"
    camel = "".join(part.capitalize() for part in name.split("_"))
    wrong_ctrl = [c.get("control") for c in matching if c.get("control") != camel]
    if wrong_ctrl:
        return None, mode, f"{case_path.name}: case control identity {wrong_ctrl[0]!r} != expected {camel!r}"
    if mode == "compiled_template":
        winui_dir = str(ROOT / "tools" / "winui")
        if winui_dir not in sys.path:
            sys.path.insert(0, winui_dir)
        import check_package as _cp
        pkg_data = json.loads((root / "reference" / "package.json").read_text(encoding="utf-8"))
        tpl_c = root / "ui" / "template_data.c"
        for cs in matching:
            try:
                _cp.check_missing_control_case(cs, pkg_data, tpl_c)
            except Exception as exc:
                return None, mode, f"{case_path.name}: rejected by check_missing_control_case: {exc}"
    return matching, mode, None


def check_control(root: pathlib.Path, name: str) -> list[tuple[str, str]]:
    """Return list of (point_name, reason) failures for a control."""
    failures: list[tuple[str, str]] = []
    h_path = root / "ui" / "controls" / f"{name}.h"
    c_path = root / "ui" / "controls" / f"{name}.c"
    gallery_path = root / "samples" / "gallery" / f"{name}.c"
    test_path = root / "tests" / f"test_control_{name}.py"

    h_text = h_path.read_text(encoding="utf-8") if h_path.is_file() else ""
    h_clean = strip_c_comments(h_text)
    c_text = c_path.read_text(encoding="utf-8") if c_path.is_file() else ""
    c_clean = strip_c_comments(c_text)

    cases, ref_mode, case_err = load_control_cases(root, name)
    case_states = sorted({c.get("state") for c in (cases or []) if isinstance(c.get("state"), str) and c.get("state")})
    case_themes = {c.get("theme") for c in (cases or []) if isinstance(c.get("theme"), str)}
    case_scales = {float(c.get("scale")) for c in (cases or []) if isinstance(c.get("scale"), (int, float))}
    case_flows = {c.get("flow_direction") for c in (cases or []) if isinstance(c.get("flow_direction"), str)}

    t_text = test_path.read_text(encoding="utf-8", errors="replace") if test_path.is_file() else ""
    has_ctrl_test_registry, has_ctrl_test_behaviour = _check_control_test_file(t_text, name, test_path=test_path)

    # 1. template (compiler-backed discoverable non-skipped registry test + no raw hex color literals in .h or .c)
    if not c_path.is_file() or not h_path.is_file():
        failures.append(("template", f"missing ui/controls/{name}.h or ui/controls/{name}.c"))
    else:
        raw_lits = has_raw_color_literal(c_text) + has_raw_color_literal(h_text)
        tpl_key_m = re.search(r'#\s*define\s+IM_CONTROL_TEMPLATE_KEY\s+"([^"]+)"', h_clean)
        has_tpl_key_macro = tpl_key_m is not None
        has_phase1_direct = bool(re.search(r"\bIM_(?:ENGINE_)?TEMPLATE_[A-Z0-9_]+\b", c_clean))
        if raw_lits:
            failures.append(("template", f"ui/controls/{name}.{{h,c}} contains hardcoded hex literals: {raw_lits[:5]}"))
        elif not (has_ctrl_test_registry and has_tpl_key_macro) and not (
            name in PHASE1_DEFERRED_OBLIGATIONS and has_phase1_direct
        ):
            failures.append(
                (
                    "template",
                    f"missing discoverable non-skipped unittest im_templates + IM_CONTROL_TEMPLATE_KEY check in tests/test_control_{name}.py",
                )
            )
        elif ref_mode == "compiled_template" and tpl_key_m is not None:
            camel = "".join(part.capitalize() for part in name.split("_"))
            missing_map = _load_missing_reference_controls(root)
            want_tpl = missing_map.get(camel)
            if want_tpl is None or tpl_key_m.group(1) != want_tpl:
                failures.append(
                    (
                        "template",
                        f"IM_CONTROL_TEMPLATE_KEY {tpl_key_m.group(1)!r} != reference/package.json compiled_template {want_tpl!r}",
                    )
                )
            elif cases and any(c.get("control") != camel for c in cases):
                failures.append(("template", f"template_cases/{name}.json control identity must match {camel!r}"))

    # 2. states (must declare active IM_CONTROL_STATES in stripped .h and cover all declared states)
    st_body = find_c_func_body(c_clean, r"im_state_[A-Za-z0-9_]+")
    has_c_states = _is_nonempty_body(st_body) or bool(re.search(r"\bIM_STATE_[A-Za-z0-9_]+\b", c_clean))
    declared_m = re.search(r'#\s*define\s+IM_CONTROL_STATES\s+"([^"]*)"', h_clean)
    declared_states = [s.strip() for s in declared_m.group(1).split(",") if s.strip()] if declared_m else []
    missing_declared = sorted(set(declared_states) - set(case_states))
    stateless_compiled = ref_mode == "compiled_template" and declared_m is not None and not declared_states
    if not has_c_states or (not stateless_compiled and (len(case_states) < 2 or not declared_states or missing_declared)):
        detail = f"missing declared states {missing_declared}" if missing_declared else "missing active IM_CONTROL_STATES or >=2 states in reference cases[]"
        failures.append(("states", f"{detail}"))

    # 3. keyboard
    kb_body = find_c_func_body(c_clean, r"(?:im_key_[A-Za-z0-9_]+|on_key)")
    if not _is_nonempty_body(kb_body) and not re.search(r"\bIM_EVENT_KEY[A-Za-z0-9_]*\b", c_clean):
        failures.append(("keyboard", f"ui/controls/{name}.c missing non-empty keyboard handler"))

    # 4. pointer
    ptr_body = find_c_func_body(c_clean, r"(?:im_pointer_[A-Za-z0-9_]+|on_pointer)")
    if not _is_nonempty_body(ptr_body) and not re.search(r"\bIM_EVENT_POINTER[A-Za-z0-9_]*\b", c_clean):
        failures.append(("pointer", f"ui/controls/{name}.c missing non-empty pointer handler"))

    # 5. touch (>= 40 DIP evaluated integer expression from stripped header + non-empty touch handler)
    touch_min_m = re.search(r"#\s*define\s+IM_TOUCH_MIN_DIP[ \t]+([^\n]+)", h_clean)
    touch_val = _eval_int_macro(touch_min_m.group(1)) if touch_min_m else None
    touch_ok = touch_val is not None and touch_val >= 40
    touch_body = find_c_func_body(c_clean, r"on_touch")
    if not touch_ok or not (_is_nonempty_body(touch_body) or re.search(r"\bIM_POINTER_TOUCH\b", c_clean)):
        failures.append(("touch", f"ui/controls/{name}.{{h,c}} missing active IM_TOUCH_MIN_DIP >= 40 (got {touch_val!r}) or non-empty touch handler"))

    # 6. pen
    pen_body = find_c_func_body(c_clean, r"on_pen")
    if not _is_nonempty_body(pen_body) and not re.search(r"\bIM_POINTER_PEN\b", c_clean):
        failures.append(("pen", f"ui/controls/{name}.c missing non-empty pen handler"))

    # 7. automation (active source-qualified inventory id matching a control record or eligible compiled-template id + peer)
    inv_id_match = re.search(r'#\s*define\s+IM_CONTROL_INVENTORY_ID\s+"([^"]+)"', h_clean)
    peer_body = find_c_func_body(c_clean, r"(?:im_peer_[A-Za-z0-9_]+|automation_peer)")
    has_peer = _is_nonempty_body(peer_body) or bool(re.search(r"\bIM_ROLE_[A-Za-z0-9_]+\b", c_clean))
    if not inv_id_match or not has_peer:
        failures.append(("automation", "missing active IM_CONTROL_INVENTORY_ID in .h or non-empty automation peer in .c"))
    else:
        inv_id = inv_id_match.group(1)
        camel = "".join(part.capitalize() for part in name.split("_"))
        missing_map = _load_missing_reference_controls(root)
        if ref_mode == "compiled_template" and inv_id == f"compiled-template:{camel}" and camel in missing_map:
            pass
        elif (root / "inventory.json").is_file():
            inv_data = json.loads((root / "inventory.json").read_text(encoding="utf-8"))
            recs = inv_data.get("records", {})
            if inv_id not in recs:
                failures.append(("automation", f"unknown source-qualified IM_CONTROL_INVENTORY_ID {inv_id!r}"))
            elif not recs[inv_id].get("is_control"):
                failures.append(("automation", f"IM_CONTROL_INVENTORY_ID {inv_id!r} references a non-control record"))

    # 8. mirroring
    has_c_rtl = bool(re.search(r"\b(IM_FLOW_RTL|flow_rtl|mirror)\b", c_clean))
    if not has_c_rtl or "RightToLeft" not in case_flows:
        failures.append(("mirroring", "missing RTL mirroring support in .c or RightToLeft case in reference cases[]"))

    # 9. density
    has_c_density = bool(re.search(r"\b(IM_DENSITY_COMPACT|density)\b", c_clean))
    if not has_c_density:
        failures.append(("density", "missing compact density handling in .c"))

    # 10. themes (valid WinUI ElementTheme values Light/Dark/Default + IM_THEME_HIGH_CONTRAST in .c)
    theme_body = find_c_func_body(c_clean, r"im_theme_[A-Za-z0-9_]+")
    has_c_theme = _is_nonempty_body(theme_body) or bool(re.search(r"\b(theme->|IM_THEME_[A-Za-z0-9_]+)\b", c_clean))
    has_c_hc = bool(re.search(r"\bIM_THEME_HIGH_CONTRAST\b", c_clean))
    if not has_c_theme or not has_c_hc or not {"Light", "Dark", "Default"}.issubset(case_themes):
        failures.append(("themes", "missing theme/high-contrast token usage in .c or Light/Dark/Default ElementTheme cases"))

    # 11. text_size
    has_c_text = bool(re.search(r"\b(im_text_[A-Za-z0-9_]*|text_scale|dpi_scale)\b", c_clean))
    if not has_c_text or not {1.0, 1.5, 2.0, 3.0}.issubset(case_scales):
        failures.append(("text_size", "missing text-size scaling in .c or 1.0/1.5/2.0/3.0 scales in reference cases[]"))

    # 12. gallery_page (must include control header and call im_<name>_init( in non-empty gallery_page_<name>)
    if not gallery_path.is_file():
        failures.append(("gallery_page", f"missing samples/gallery/{name}.c"))
    else:
        g_clean = strip_c_comments(gallery_path.read_text(encoding="utf-8"))
        g_body = find_c_func_body(g_clean, rf"gallery_page_{re.escape(name)}")
        if (
            f"ui/controls/{name}.h" not in g_clean
            or not _is_nonempty_body(g_body)
            or not re.search(rf"\bim_{re.escape(name)}_init\s*\(", g_body or "")
        ):
            failures.append(
                ("gallery_page", f"samples/gallery/{name}.c must include ui/controls/{name}.h and invoke im_{name}_init(...) in gallery_page_{name}")
            )

    # 13. matrix_row (validated via reference/run.py:load_case_specs for this control's case_group)
    if case_err is not None or cases is None or ref_mode not in {"winui_package", "compiled_template"} or (not stateless_compiled and len(case_states) < 2):
        failures.append(("matrix_row", case_err or f"invalid matrix cases for {name}"))

    # 14. test_file (5th generated file: must define a discoverable non-skipped behavioural unittest)
    if not test_path.is_file() or not has_ctrl_test_behaviour:
        failures.append(("test_file", f"missing discoverable non-skipped behavioural unittest in tests/test_control_{name}.py"))

    return failures


def audit_all_controls(root: pathlib.Path, strict: bool = False) -> list[str]:
    """Audit all controls under ui/controls/*.{c,h} and ensure shipped Phase-1 controls are present."""
    ctrl_dir = root / "ui" / "controls"
    if not ctrl_dir.is_dir():
        return [f"missing {ctrl_dir}"]
    valid_refs = load_valid_todo_refs(root)
    if not valid_refs:
        return ["no valid TODO section refs discovered under todo/"]
    errors: list[str] = []
    for ctrl, defer_map in sorted(PHASE1_DEFERRED_OBLIGATIONS.items()):
        for pt, sec in sorted(defer_map.items()):
            if sec not in valid_refs:
                errors.append(f"PHASE1_DEFERRED_OBLIGATIONS[{ctrl}][{pt}]: unknown TODO section ref {sec!r}")
    discovered = sorted({p.stem for p in ctrl_dir.glob("*.c")} | {p.stem for p in ctrl_dir.glob("*.h")})
    missing_shipped = sorted(set(PHASE1_DEFERRED_OBLIGATIONS.keys()) - set(discovered))
    for ms in missing_shipped:
        errors.append(f"{ms} [template]: shipped Phase-1 control missing from ui/controls/")
    for name in discovered:
        fails = check_control(root, name)
        defer_map = {} if strict else PHASE1_DEFERRED_OBLIGATIONS.get(name, {})
        for pt, reason in fails:
            if pt in defer_map:
                continue
            errors.append(f"{name} [{pt}]: {reason}")
    return errors


def resolve_winui_checkout(explicit: pathlib.Path | None = None) -> pathlib.Path:
    """Resolve the pinned WinUI checkout consistently across WSL, Linux CI, and Windows CI."""
    if explicit is not None:
        return explicit
    env_dir = os.environ.get("IMPOSSIBLE_WINUI_DIR")
    if env_dir:
        return pathlib.Path(env_dir)
    # CI (.github/workflows/build.yml) caches WinUI at ~/.cache/impossible-sdk/winui on both Linux and Windows.
    candidates = [pathlib.Path.home() / ".cache" / "impossible-sdk" / "winui"]
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import bootstrap

        candidates.append(pathlib.Path(bootstrap.tools_root()) / "winui")
    except Exception:
        pass
    for cand in candidates:
        if cand.is_dir():
            return cand
    raise FileNotFoundError(
        "pinned WinUI checkout not found in any expected location: "
        + ", ".join(str(c) for c in candidates)
    )


def extract_generic_xaml_templates_from_text(xml_text: str) -> list[str]:
    """Extract every <ControlTemplate> element in generic.xaml with a stable occurrence identity."""
    root = ET.fromstring(xml_text.lstrip("\ufeff"))

    def local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]

    occ: dict[tuple[str, str], int] = {}
    out: list[str] = []

    def walk(elem: ET.Element, style_target: str | None = None, style_key: str | None = None) -> None:
        tag = local(elem.tag)
        if tag == "Style":
            style_target = elem.attrib.get("TargetType", style_target)
            style_key = elem.attrib.get(f"{X_NS}Key", elem.attrib.get(f"{X_NS}Name"))
        if tag == "ControlTemplate":
            tt = elem.attrib.get("TargetType") or style_target or "Unknown"
            ck = elem.attrib.get(f"{X_NS}Key") or style_key or "implicit"
            k = (tt, ck)
            occ[k] = occ.get(k, 0) + 1
            out.append(f"{tt}#{ck}#{occ[k]}")
        for ch in elem:
            walk(ch, style_target, style_key)

    walk(root)
    return sorted(out)


def extract_generic_xaml_templates(generic_path: pathlib.Path) -> list[str]:
    return extract_generic_xaml_templates_from_text(generic_path.read_text(encoding="utf-8-sig"))


def discover_winui_inventory(winui_root: pathlib.Path, commit: str) -> tuple[list[str], list[str], set[str]]:
    """Return (controls_dev_folders, generic_xaml_template_ids, charts_entries) strictly from pinned Git commit."""
    if not winui_root.is_dir():
        raise FileNotFoundError(f"WinUI checkout directory does not exist: {winui_root}")
    if not (winui_root / ".git").exists():
        raise RuntimeError(f"WinUI source at {winui_root} is not a Git repository; pinned commit provenance required")

    head_proc = subprocess.run(
        ["git", "-C", str(winui_root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if head_proc.returncode != 0:
        raise RuntimeError(f"failed to read HEAD of WinUI checkout {winui_root}")
    head = head_proc.stdout.strip()
    if head != commit:
        raise RuntimeError(f"WinUI checkout HEAD {head} != pinned commit {commit}")

    tree_proc = subprocess.run(
        ["git", "-C", str(winui_root), "ls-tree", "-d", "--name-only", commit, "controls/dev/"],
        capture_output=True,
        text=True,
        check=False,
    )
    if tree_proc.returncode != 0:
        raise RuntimeError(f"git ls-tree controls/dev/ failed in {winui_root}")
    folders = sorted(
        {
            ln.strip().split("/", 2)[2]
            for ln in tree_proc.stdout.splitlines()
            if ln.strip().startswith("controls/dev/")
        }
    )
    if not folders:
        raise RuntimeError(f"no controls/dev folders discovered at {commit} in {winui_root}")

    charts_proc = subprocess.run(
        ["git", "-C", str(winui_root), "ls-tree", "--name-only", commit, "controls/dev/Charts/"],
        capture_output=True,
        text=True,
        check=False,
    )
    if charts_proc.returncode != 0:
        raise RuntimeError(f"git ls-tree controls/dev/Charts/ failed at {commit} in {winui_root}")
    charts_entries = {
        ln.strip().split("/", 3)[3]
        for ln in charts_proc.stdout.splitlines()
        if ln.strip().startswith("controls/dev/Charts/")
    }
    if not charts_entries:
        raise RuntimeError(f"controls/dev/Charts/ subtree missing or empty at {commit} in {winui_root}")

    # Read generic.xaml directly from the verified pinned Git commit object (never an unverified dirty file).
    gx_proc = subprocess.run(
        ["git", "-C", str(winui_root), "show", f"{commit}:dxaml/xcp/dxaml/themes/generic.xaml"],
        capture_output=True,
        check=False,
    )
    if gx_proc.returncode != 0:
        raise RuntimeError(f"incomplete WinUI Git repo (missing generic.xaml at {commit}): {winui_root}")
    templates = extract_generic_xaml_templates_from_text(gx_proc.stdout.decode("utf-8-sig"))
    return folders, templates, charts_entries


def check_winui_coverage(root: pathlib.Path, winui_root: pathlib.Path | None = None) -> list[str]:
    errors: list[str] = []
    cov_path = root / "docs" / "winui-coverage.json"
    pin_path = root / "tools" / "winui" / "pin.json"
    if not cov_path.is_file():
        return [f"missing {cov_path}"]
    if not pin_path.is_file():
        return [f"missing {pin_path}"]

    cov = json.loads(cov_path.read_text(encoding="utf-8"))
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    if cov.get("winui_commit") != pin.get("commit"):
        errors.append(f"winui-coverage.json commit {cov.get('winui_commit')} != pin.json {pin.get('commit')}")

    valid_refs = load_valid_todo_refs(root)
    if not valid_refs:
        return ["no valid TODO section refs discovered under todo/"]

    dev_map: dict = cov.get("controls_dev", {})
    tpl_map: dict = cov.get("generic_xaml_templates", {})

    for name, entry in sorted(dev_map.items()):
        if not isinstance(entry, dict):
            errors.append(f"controls_dev:{name}: expected object")
            continue
        sec = entry.get("section")
        if sec is not None:
            if sec not in valid_refs:
                errors.append(f"controls_dev:{name}: unknown TODO section ref {sec!r}")
        else:
            cat = entry.get("exclusion_category")
            reason = entry.get("reason", "")
            expected = EXACT_ALLOWED_EXCLUSIONS.get(name)
            if expected is None or cat != expected[0]:
                errors.append(
                    f"controls_dev:{name}: exclusion_category {cat!r} not permitted for {name!r} (expected {expected[0] if expected else None!r})"
                )
            elif reason != expected[1]:
                errors.append(
                    f"controls_dev:{name}: exclusion reason {reason!r} != approved {expected[1]!r}"
                )

    for tid, entry in sorted(tpl_map.items()):
        if not isinstance(entry, dict):
            errors.append(f"generic_xaml_templates:{tid}: expected object")
            continue
        sec = entry.get("section")
        if not isinstance(sec, str) or sec not in valid_refs:
            errors.append(f"generic_xaml_templates:{tid}: unknown or missing TODO section ref {sec!r}")

    try:
        wroot = resolve_winui_checkout(winui_root)
        actual_folders, actual_templates, charts_entries = discover_winui_inventory(wroot, pin["commit"])
    except Exception as exc:
        errors.append(f"WinUI source verification failed: {exc}")
        return errors

    missing_folders = sorted(set(actual_folders) - set(dev_map.keys()))
    extra_folders = sorted(set(dev_map.keys()) - set(actual_folders))
    missing_tpls = sorted(set(actual_templates) - set(tpl_map.keys()))
    extra_tpls = sorted(set(tpl_map.keys()) - set(actual_templates))
    if missing_folders:
        errors.append(f"controls/dev folders missing from winui-coverage.json: {missing_folders}")
    if extra_folders:
        errors.append(f"controls/dev extra entries not in pinned WinUI: {extra_folders}")
    if missing_tpls:
        errors.append(f"generic.xaml templates missing from winui-coverage.json: {missing_tpls[:10]}")
    if extra_tpls:
        errors.append(f"generic.xaml extra templates not in pinned WinUI: {extra_tpls[:10]}")
    if charts_entries != CHARTS_EXPECTED_ENTRIES:
        errors.append(
            f"controls/dev/Charts changed contents ({sorted(charts_entries)} != {sorted(CHARTS_EXPECTED_ENTRIES)}); re-evaluate Charts exclusion"
        )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify control contract points and WinUI coverage.")
    parser.add_argument("control", nargs="?", help="Control name (e.g. sample_widget)")
    parser.add_argument("--all", action="store_true", help="Audit all controls under ui/controls/*.c")
    parser.add_argument("--strict", action="store_true", help="Fail on deferred Phase-1 obligations too (with --all)")
    parser.add_argument("--root", type=pathlib.Path, default=ROOT, help="Repository root")
    parser.add_argument("--winui-coverage", action="store_true", help="Check docs/winui-coverage.json")
    parser.add_argument("--winui-root", type=pathlib.Path, help="Override WinUI checkout directory")
    args = parser.parse_args(argv)

    if args.winui_coverage:
        errs = check_winui_coverage(args.root, args.winui_root)
        if errs:
            for e in errs:
                print(f"FAIL: {e}", file=sys.stderr)
            return 1
        cov = json.loads((args.root / "docs" / "winui-coverage.json").read_text(encoding="utf-8"))
        print(
            f"winui coverage ok: {len(cov['controls_dev'])} controls/dev folders, "
            f"{len(cov['generic_xaml_templates'])} generic.xaml templates"
        )
        return 0

    if args.all:
        errs = audit_all_controls(args.root, strict=args.strict)
        if errs:
            for e in errs:
                print(f"FAIL: {e}", file=sys.stderr)
            return 1
        n = len(list((args.root / "ui" / "controls").glob("*.c")))
        print(f"controls audit ok: {n} controls checked")
        return 0

    if not args.control:
        parser.error("provide a control name, --all, or --winui-coverage")

    failures = check_control(args.root, args.control)
    total = len(CONTRACT_POINTS)
    passed = total - len(failures)
    if failures:
        for pt, reason in failures:
            print(f"FAIL [{pt}]: {reason}", file=sys.stderr)
        print(f"control {args.control}: {passed} of {total} points", file=sys.stderr)
        return 1
    print(f"control {args.control}: {total} of {total} points")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

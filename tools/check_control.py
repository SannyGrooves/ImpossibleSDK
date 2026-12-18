#!/usr/bin/env python3
"""Check the mechanical points of docs/control-contract.md and docs/winui-coverage.json."""

from __future__ import annotations

import argparse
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

# Exact (folder, exclusion_category) allowlist: prevents moving an approved reason onto another control.
EXACT_ALLOWED_EXCLUSIONS: dict[str, str] = {
    "MapControl": "service-map-provider",
    "WebView2": "service-browser",
    "Charts": "tests-only-in-pinned-commit",
    "Common": "winui-internal-helper",
    "CommonManaged": "winui-build-infrastructure",
    "DllHost": "winui-build-infrastructure",
    "Generated": "winui-build-infrastructure",
    "Lightup": "winui-internal-helper",
    "Microsoft.UI.Xaml.Design": "winui-build-infrastructure",
    "Microsoft.UI.Xaml.FrameworkPackagePRI": "winui-build-infrastructure",
    "ResourceHelper": "winui-internal-helper",
    "Telemetry": "winui-build-infrastructure",
    "TestHooks": "winui-build-infrastructure",
    "dll": "winui-build-infrastructure",
    "dll-tabular": "winui-build-infrastructure",
    "inc": "winui-internal-helper",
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


def find_all_c_func_bodies(c_clean: str, pattern: str) -> list[str]:
    bodies: list[str] = []
    n = len(c_clean)
    pos = 0
    rx = re.compile(rf"\b(?:{pattern})\s*\([^)]*\)\s*\{{", re.S)
    while pos < n:
        m = rx.search(c_clean, pos)
        if not m:
            break
        start = m.end()
        depth = 1
        i = start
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
                        bodies.append(c_clean[start:i])
                        pos = i + 1
                        break
            i += 1
        else:
            break
    return bodies


def find_c_func_body(c_clean: str, pattern: str) -> str | None:
    bodies = find_all_c_func_bodies(c_clean, pattern)
    return bodies[0] if bodies else None


def _is_nonempty_body(body: str | None) -> bool:
    if body is None:
        return False
    stripped = re.sub(r"\s+", "", body)
    return len(stripped) > 0 and stripped not in {";", "return0;"}


def load_control_cases(root: pathlib.Path, name: str) -> tuple[list[dict] | None, str | None, str | None]:
    """Load reference/cases/<name>.json or reference/template_cases/<name>.json using reference/run.py's loader.

    Returns (cases_for_control, ref_mode, error_message).
    """
    pkg_path = root / "reference" / "cases" / f"{name}.json"
    tpl_path = root / "reference" / "template_cases" / f"{name}.json"
    if pkg_path.is_file():
        case_path, mode = pkg_path, "winui_package"
    elif tpl_path.is_file():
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
    return matching, mode, None


def load_compiled_template_registry(root: pathlib.Path) -> tuple[set[str], set[str]]:
    """Parse ONLY the authoritative compiled template registry tables in ui/template_data.{h,c} and ui/engine.h.

    Returns (template_names_and_targets, template_enum_ids).
    Never scans setter, element, or property tables so unrelated strings like
    'ContentPresenter' or 'Background' can never match.
    """
    names: set[str] = set()
    enum_ids: set[str] = set()

    tpl_h = root / "ui" / "template_data.h"
    if tpl_h.is_file():
        h_txt = strip_c_comments(tpl_h.read_text(encoding="utf-8", errors="replace"))
        em = re.search(r"typedef\s+enum\s+im_template_id\s*\{([^}]+)\}\s*im_template_id\s*;", h_txt, re.S)
        if em:
            for ident in re.findall(r"\b(IM_TEMPLATE_[A-Z0-9_]+)\s*=", em.group(1)):
                if ident != "IM_TEMPLATE_COUNT":
                    enum_ids.add(ident)

    eng_h = root / "ui" / "engine.h"
    if eng_h.is_file():
        e_txt = strip_c_comments(eng_h.read_text(encoding="utf-8", errors="replace"))
        em = re.search(r"typedef\s+enum\s+im_engine_template_id\s*\{([^}]+)\}\s*im_engine_template_id\s*;", e_txt, re.S)
        if em:
            for ident in re.findall(r"\b(IM_ENGINE_TEMPLATE_[A-Z0-9_]+)\s*=", em.group(1)):
                if not ident.endswith("_COUNT"):
                    enum_ids.add(ident)

    tpl_c = root / "ui" / "template_data.c"
    if tpl_c.is_file():
        c_txt = strip_c_comments(tpl_c.read_text(encoding="utf-8", errors="replace"))
        tm = re.search(r"const\s+im_template\s+im_templates\s*\[[^\]]*\]\s*=\s*\{(.*?)\}\s*;", c_txt, re.S)
        if tm:
            for style_name, target_type in re.findall(r'\{\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,', tm.group(1)):
                names.add(style_name)
                names.add(target_type)

    return names, enum_ids


def _compiled_template_exists(root: pathlib.Path, template_key: str) -> bool:
    """Verify template_key matches an actual entry in im_templates[] or enum im_template_id."""
    if not template_key:
        return False
    names, enum_ids = load_compiled_template_registry(root)
    if template_key in names or template_key in enum_ids:
        return True
    snake = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", template_key).upper()
    if f"IM_TEMPLATE_{snake}" in enum_ids:
        return True
    return False


def check_control(root: pathlib.Path, name: str) -> list[tuple[str, str]]:
    """Return list of (point_name, reason) failures for a control."""
    failures: list[tuple[str, str]] = []
    h_path = root / "ui" / "controls" / f"{name}.h"
    c_path = root / "ui" / "controls" / f"{name}.c"
    gallery_path = root / "samples" / "gallery" / f"{name}.c"

    h_text = h_path.read_text(encoding="utf-8") if h_path.is_file() else ""
    c_text = c_path.read_text(encoding="utf-8") if c_path.is_file() else ""
    c_clean = strip_c_comments(c_text)

    cases, ref_mode, case_err = load_control_cases(root, name)
    case_states = sorted({c.get("state") for c in (cases or []) if isinstance(c.get("state"), str) and c.get("state")})
    case_themes = {c.get("theme") for c in (cases or []) if isinstance(c.get("theme"), str)}
    case_scales = {float(c.get("scale")) for c in (cases or []) if isinstance(c.get("scale"), (int, float))}
    case_flows = {c.get("flow_direction") for c in (cases or []) if isinstance(c.get("flow_direction"), str)}

    # 1. template (+ no raw hex colour literals + authoritative registry validation for both quoted keys and direct IDs)
    if not c_path.is_file() or not h_path.is_file():
        failures.append(("template", f"missing ui/controls/{name}.h or ui/controls/{name}.c"))
    else:
        tpl_bodies = find_all_c_func_bodies(c_clean, r"im_template_[A-Za-z0-9_]+")
        # Require every `return <expr>;` inside every im_template_* function to return a pure quoted
        # string literal (no variable, helper call, or ternary indirection) and validate every key.
        tpl_keys: list[str] = []
        non_literal_returns: list[str] = []
        for body in tpl_bodies:
            rets = re.findall(r"\breturn\s+([^;]+);", body)
            if not rets:
                non_literal_returns.append("<missing-return>")
            for expr in rets:
                m_lit = re.fullmatch(r'\s*\(*\s*"([^"\\]*(?:\\.[^"\\]*)*)"\s*\)*\s*', expr)
                if not m_lit:
                    non_literal_returns.append(expr.strip())
                else:
                    tpl_keys.append(m_lit.group(1))
        direct_ids = re.findall(r"\bIM_(?:ENGINE_)?TEMPLATE_[A-Z0-9_]+\b", c_clean)
        has_tpl = (bool(tpl_bodies) and not non_literal_returns and bool(tpl_keys)) or (bool(direct_ids) and not non_literal_returns)
        raw_lits = has_raw_color_literal(c_text)
        if non_literal_returns:
            failures.append(
                ("template", f"ui/controls/{name}.c im_template_* must return only pure string literals; found {non_literal_returns[:5]}")
            )
        elif not has_tpl:
            failures.append(("template", f"ui/controls/{name}.c does not bind a compiled template"))
        elif raw_lits:
            failures.append(("template", f"ui/controls/{name}.c contains hardcoded hex literals: {raw_lits[:5]}"))
        else:
            _reg_names, reg_enums = load_compiled_template_registry(root)
            invalid_direct = [d for d in direct_ids if d not in reg_enums]
            if invalid_direct:
                failures.append(
                    ("template", f"ui/controls/{name}.c references non-registry template identifier(s): {invalid_direct[:5]}")
                )
            elif ref_mode == "compiled_template":
                invalid_keys = [k for k in tpl_keys if not _compiled_template_exists(root, k)]
                if invalid_keys:
                    failures.append(
                        ("template", f"compiled_template mode references unknown template key(s): {invalid_keys[:5]}")
                    )
                elif not tpl_keys and not direct_ids:
                    failures.append(
                        ("template", "compiled_template mode references unknown template '<none>'")
                    )

    # 2. states
    st_body = find_c_func_body(c_clean, r"im_state_[A-Za-z0-9_]+")
    has_c_states = _is_nonempty_body(st_body) or bool(re.search(r"\bIM_STATE_[A-Za-z0-9_]+\b", c_clean))
    if not has_c_states or len(case_states) < 2:
        failures.append(("states", "missing non-empty visual state handler in .c or >=2 states in reference cases[]"))

    # 3. keyboard
    kb_body = find_c_func_body(c_clean, r"(?:im_key_[A-Za-z0-9_]+|on_key)")
    if not _is_nonempty_body(kb_body) and not re.search(r"\bIM_EVENT_KEY[A-Za-z0-9_]*\b", c_clean):
        failures.append(("keyboard", f"ui/controls/{name}.c missing non-empty keyboard handler"))

    # 4. pointer
    ptr_body = find_c_func_body(c_clean, r"(?:im_pointer_[A-Za-z0-9_]+|on_pointer)")
    if not _is_nonempty_body(ptr_body) and not re.search(r"\bIM_EVENT_POINTER[A-Za-z0-9_]*\b", c_clean):
        failures.append(("pointer", f"ui/controls/{name}.c missing non-empty pointer handler"))

    # 5. touch (>= 40 DIP hit target)
    touch_min_m = re.search(r"#\s*define\s+IM_TOUCH_MIN_DIP\s+(\d+)", h_text)
    touch_ok = (touch_min_m is not None and int(touch_min_m.group(1)) >= 40) or bool(
        re.search(r"\bIM_POINTER_TOUCH\b", c_clean)
    )
    touch_body = find_c_func_body(c_clean, r"on_touch")
    if not touch_ok or not (_is_nonempty_body(touch_body) or re.search(r"\bIM_POINTER_TOUCH\b", c_clean)):
        failures.append(("touch", f"ui/controls/{name}.c missing non-empty touch handler or >=40 DIP touch target"))

    # 6. pen
    pen_body = find_c_func_body(c_clean, r"on_pen")
    if not _is_nonempty_body(pen_body) and not re.search(r"\bIM_POINTER_PEN\b", c_clean):
        failures.append(("pen", f"ui/controls/{name}.c missing non-empty pen handler"))

    # 7. automation (source-qualified inventory id matching a control record + non-empty peer function)
    inv_id_match = re.search(r'#\s*define\s+IM_CONTROL_INVENTORY_ID\s+"([^"]+)"', h_text)
    peer_body = find_c_func_body(c_clean, r"(?:im_peer_[A-Za-z0-9_]+|automation_peer)")
    has_peer = _is_nonempty_body(peer_body) or bool(re.search(r"\bIM_ROLE_[A-Za-z0-9_]+\b", c_clean))
    if not inv_id_match or not has_peer:
        failures.append(("automation", "missing IM_CONTROL_INVENTORY_ID in .h or non-empty automation peer in .c"))
    else:
        inv_id = inv_id_match.group(1)
        if (root / "inventory.json").is_file():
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

    # 10. themes
    theme_body = find_c_func_body(c_clean, r"im_theme_[A-Za-z0-9_]+")
    has_c_theme = _is_nonempty_body(theme_body) or bool(re.search(r"\b(theme->|IM_THEME_[A-Za-z0-9_]+)\b", c_clean))
    if not has_c_theme or not {"Light", "Dark", "HighContrast"}.issubset(case_themes):
        failures.append(("themes", "missing theme token usage in .c or Light/Dark/HighContrast in reference cases[]"))

    # 11. text_size
    has_c_text = bool(re.search(r"\b(im_text_[A-Za-z0-9_]*|text_scale|dpi_scale)\b", c_clean))
    if not has_c_text or not {1.0, 1.5, 2.0, 3.0}.issubset(case_scales):
        failures.append(("text_size", "missing text-size scaling in .c or 1.0/1.5/2.0/3.0 scales in reference cases[]"))

    # 12. gallery_page (must include control header and call im_<name>_init in non-empty gallery_page_<name>)
    if not gallery_path.is_file():
        failures.append(("gallery_page", f"missing samples/gallery/{name}.c"))
    else:
        g_clean = strip_c_comments(gallery_path.read_text(encoding="utf-8"))
        g_body = find_c_func_body(g_clean, rf"gallery_page_{re.escape(name)}")
        if (
            f"ui/controls/{name}.h" not in g_clean
            or not _is_nonempty_body(g_body)
            or f"im_{name}_" not in (g_body or "")
        ):
            failures.append(
                ("gallery_page", f"samples/gallery/{name}.c must include ui/controls/{name}.h and exercise im_{name}_ in gallery_page_{name}")
            )

    # 13. matrix_row (validated via reference/run.py:load_case_specs for this control's case_group)
    if case_err is not None or cases is None or ref_mode not in {"winui_package", "compiled_template"} or len(case_states) < 2:
        failures.append(("matrix_row", case_err or f"invalid matrix cases for {name}"))

    # 14. test_file (5th generated file promised by docs/control-contract.md)
    test_path = root / "tests" / f"test_control_{name}.py"
    if not test_path.is_file() or not test_path.read_text(encoding="utf-8").strip():
        failures.append(("test_file", f"missing non-empty tests/test_control_{name}.py"))

    return failures


def audit_all_controls(root: pathlib.Path, strict: bool = False) -> list[str]:
    """Audit all controls under ui/controls/*.c by running check_control() on every control.

    For the four Phase-1 controls shipped in D01 T01 §7, only points explicitly assigned
    in PHASE1_DEFERRED_OBLIGATIONS (validated against actual TODO sections) are deferred
    unless --strict is passed. Any non-deferred failure (including template/raw-colour
    violations) fails immediately.
    """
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
    for c_file in sorted(ctrl_dir.glob("*.c")):
        name = c_file.stem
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
            expected_cat = EXACT_ALLOWED_EXCLUSIONS.get(name)
            if expected_cat is None or cat != expected_cat:
                errors.append(
                    f"controls_dev:{name}: exclusion_category {cat!r} not permitted for {name!r} (expected {expected_cat!r})"
                )
            if not isinstance(reason, str) or not reason.strip():
                errors.append(f"controls_dev:{name}: missing exclusion reason")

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

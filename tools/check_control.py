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
)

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
    clean = strip_c_comments(c_source)
    return re.findall(r"\b0[xX][0-9A-Fa-f]{6,8}\b", clean)


def has_c_func(c_clean: str, pattern: str) -> bool:
    return bool(re.search(rf"\b(?:{pattern})\s*\([^)]*\)\s*\{{", c_clean))


def load_control_cases(root: pathlib.Path, name: str) -> tuple[list[dict] | None, str | None]:
    """Load reference/cases/<name>.json (WinUI package) or reference/template_cases/<name>.json (compiled template).

    Enforces reference/run.py's strict top-level schema: ONLY the 'cases' key is permitted.
    """
    pkg_path = root / "reference" / "cases" / f"{name}.json"
    tpl_path = root / "reference" / "template_cases" / f"{name}.json"
    if pkg_path.is_file():
        case_path, mode = pkg_path, "winui_package"
    elif tpl_path.is_file():
        case_path, mode = tpl_path, "compiled_template"
    else:
        return None, None
    try:
        parsed = json.loads(case_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None, None
    if not isinstance(parsed, dict) or set(k.lower() for k in parsed.keys()) != {"cases"}:
        return None, None
    raw = parsed.get("cases")
    if not isinstance(raw, list) or not all(isinstance(c, dict) for c in raw):
        return None, None
    return raw, mode


def check_control(root: pathlib.Path, name: str) -> list[tuple[str, str]]:
    """Return list of (point_name, reason) failures for a control."""
    failures: list[tuple[str, str]] = []
    h_path = root / "ui" / "controls" / f"{name}.h"
    c_path = root / "ui" / "controls" / f"{name}.c"
    gallery_path = root / "samples" / "gallery" / f"{name}.c"

    h_text = h_path.read_text(encoding="utf-8") if h_path.is_file() else ""
    c_text = c_path.read_text(encoding="utf-8") if c_path.is_file() else ""
    c_clean = strip_c_comments(c_text)

    cases, ref_mode = load_control_cases(root, name)
    case_states = sorted({c.get("state") for c in (cases or []) if isinstance(c.get("state"), str) and c.get("state")})
    case_themes = {c.get("theme") for c in (cases or []) if isinstance(c.get("theme"), str)}
    case_scales = {float(c.get("scale")) for c in (cases or []) if isinstance(c.get("scale"), (int, float))}
    case_flows = {c.get("flow_direction") for c in (cases or []) if isinstance(c.get("flow_direction"), str)}
    case_groups = {c.get("case_group") for c in (cases or []) if isinstance(c.get("case_group"), str)}

    # 1. template (+ no raw colour hex literals)
    if not c_path.is_file() or not h_path.is_file():
        failures.append(("template", f"missing ui/controls/{name}.h or ui/controls/{name}.c"))
    else:
        has_tpl = has_c_func(c_clean, r"im_template_[A-Za-z0-9_]+") or bool(
            re.search(r"\bIM_TEMPLATE_[A-Za-z0-9_]+\b", c_clean)
        )
        raw_lits = has_raw_color_literal(c_text)
        if not has_tpl:
            failures.append(("template", f"ui/controls/{name}.c does not bind a compiled template"))
        elif raw_lits:
            failures.append(("template", f"ui/controls/{name}.c contains hardcoded hex literals: {raw_lits[:5]}"))

    # 2. states
    has_c_states = has_c_func(c_clean, r"im_state_[A-Za-z0-9_]+") or bool(
        re.search(r"\bIM_STATE_[A-Za-z0-9_]+\b", c_clean)
    )
    if not has_c_states or len(case_states) < 2:
        failures.append(("states", "missing visual state handler in .c or >=2 states in reference cases[]"))

    # 3. keyboard
    if not has_c_func(c_clean, r"(?:im_key_[A-Za-z0-9_]+|on_key)") and not re.search(
        r"\bIM_EVENT_KEY[A-Za-z0-9_]*\b", c_clean
    ):
        failures.append(("keyboard", f"ui/controls/{name}.c missing keyboard handler definition"))

    # 4. pointer
    if not has_c_func(c_clean, r"(?:im_pointer_[A-Za-z0-9_]+|on_pointer)") and not re.search(
        r"\bIM_EVENT_POINTER[A-Za-z0-9_]*\b", c_clean
    ):
        failures.append(("pointer", f"ui/controls/{name}.c missing pointer handler definition"))

    # 5. touch (>= 40 DIP hit target)
    touch_min_m = re.search(r"#\s*define\s+IM_TOUCH_MIN_DIP\s+(\d+)", h_text)
    touch_ok = (touch_min_m is not None and int(touch_min_m.group(1)) >= 40) or bool(
        re.search(r"\bIM_POINTER_TOUCH\b", c_clean)
    )
    if not touch_ok or not (
        has_c_func(c_clean, r"on_touch") or re.search(r"\bIM_POINTER_TOUCH\b", c_clean)
    ):
        failures.append(("touch", f"ui/controls/{name}.c missing touch handler or >=40 DIP touch target"))

    # 6. pen
    if not has_c_func(c_clean, r"on_pen") and not re.search(r"\bIM_POINTER_PEN\b", c_clean):
        failures.append(("pen", f"ui/controls/{name}.c missing pen handler definition"))

    # 7. automation (source-qualified inventory id matching a control record + peer function)
    inv_id_match = re.search(r'#\s*define\s+IM_CONTROL_INVENTORY_ID\s+"([^"]+)"', h_text)
    has_peer = has_c_func(c_clean, r"(?:im_peer_[A-Za-z0-9_]+|automation_peer)") or bool(
        re.search(r"\bIM_ROLE_[A-Za-z0-9_]+\b", c_clean)
    )
    if not inv_id_match or not has_peer:
        failures.append(("automation", "missing IM_CONTROL_INVENTORY_ID in .h or automation peer function in .c"))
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
    has_c_theme = has_c_func(c_clean, r"im_theme_[A-Za-z0-9_]+") or bool(
        re.search(r"\b(theme->|IM_THEME_[A-Za-z0-9_]+)\b", c_clean)
    )
    if not has_c_theme or not {"Light", "Dark", "HighContrast"}.issubset(case_themes):
        failures.append(("themes", "missing theme token usage in .c or Light/Dark/HighContrast in reference cases[]"))

    # 11. text_size
    has_c_text = bool(re.search(r"\b(im_text_[A-Za-z0-9_]*|text_scale|dpi_scale)\b", c_clean))
    if not has_c_text or not {1.0, 1.5, 2.0, 3.0}.issubset(case_scales):
        failures.append(("text_size", "missing text-size scaling in .c or 1.0/1.5/2.0/3.0 scales in reference cases[]"))

    # 12. gallery_page
    if not gallery_path.is_file():
        failures.append(("gallery_page", f"missing samples/gallery/{name}.c"))
    else:
        g_clean = strip_c_comments(gallery_path.read_text(encoding="utf-8"))
        if f"ui/controls/{name}.h" not in g_clean or not has_c_func(g_clean, rf"gallery_page_{re.escape(name)}"):
            failures.append(("gallery_page", f"samples/gallery/{name}.c must include ui/controls/{name}.h and define gallery_page_{name}"))

    # 13. matrix_row (cases[] schema with case_group == name and >= 2 states, in cases/ or template_cases/)
    if cases is None or ref_mode not in {"winui_package", "compiled_template"} or name not in case_groups or len(case_states) < 2:
        failures.append(("matrix_row", f"missing valid cases[] matrix entries for case_group={name!r} in reference/{{cases,template_cases}}/{name}.json"))

    return failures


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


def extract_generic_xaml_templates(generic_path: pathlib.Path) -> list[str]:
    """Extract every <ControlTemplate> element in generic.xaml with a stable occurrence identity."""
    root = ET.fromstring(generic_path.read_text(encoding="utf-8-sig"))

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


def discover_winui_inventory(winui_root: pathlib.Path, commit: str) -> tuple[list[str], list[str], set[str] | None]:
    """Return (controls_dev_folders, generic_xaml_template_ids, charts_entries) from pinned WinUI checkout."""
    if not winui_root.is_dir():
        raise FileNotFoundError(f"WinUI checkout directory does not exist: {winui_root}")

    charts_entries: set[str] | None = None
    folders: list[str] = []
    if (winui_root / ".git").exists():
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
        for ln in tree_proc.stdout.splitlines():
            ln = ln.strip()
            if ln.startswith("controls/dev/"):
                folders.append(ln.split("/", 2)[2])

        charts_proc = subprocess.run(
            ["git", "-C", str(winui_root), "ls-tree", "--name-only", commit, "controls/dev/Charts/"],
            capture_output=True,
            text=True,
            check=False,
        )
        if charts_proc.returncode == 0:
            charts_entries = {
                ln.strip().split("/", 3)[3]
                for ln in charts_proc.stdout.splitlines()
                if ln.strip().startswith("controls/dev/Charts/")
            }
    else:
        dev_dir = winui_root / "controls" / "dev"
        if not dev_dir.is_dir():
            raise FileNotFoundError(f"incomplete WinUI checkout (missing controls/dev): {winui_root}")
        folders = sorted(p.name for p in dev_dir.iterdir() if p.is_dir())
        charts_dir = dev_dir / "Charts"
        if charts_dir.is_dir():
            charts_entries = {p.name for p in charts_dir.iterdir()}

    if not folders:
        raise RuntimeError(f"no controls/dev folders discovered in {winui_root}")

    generic_path = winui_root / "dxaml" / "xcp" / "dxaml" / "themes" / "generic.xaml"
    if not generic_path.is_file():
        raise FileNotFoundError(f"incomplete WinUI checkout (missing generic.xaml): {generic_path}")
    templates = extract_generic_xaml_templates(generic_path)
    return sorted(set(folders)), templates, charts_entries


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
    if charts_entries is not None and charts_entries != CHARTS_EXPECTED_ENTRIES:
        errors.append(
            f"controls/dev/Charts changed contents ({sorted(charts_entries)} != {sorted(CHARTS_EXPECTED_ENTRIES)}); re-evaluate Charts exclusion"
        )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify control contract points and WinUI coverage.")
    parser.add_argument("control", nargs="?", help="Control name (e.g. sample_widget)")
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

    if not args.control:
        parser.error("provide a control name or --winui-coverage")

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

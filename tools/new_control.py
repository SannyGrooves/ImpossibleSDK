#!/usr/bin/env python3
"""Scaffold a new control's files and red-first test stub following docs/control-contract.md."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def validate_name(name: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise ValueError(f"invalid control name {name!r}: expected lowercase snake_case")
    return name


def scaffold_control(
    root: pathlib.Path,
    name: str,
    inventory_id: str,
    reference_mode: str = "winui_package",
) -> list[pathlib.Path]:
    validate_name(name)
    if reference_mode not in {"winui_package", "compiled_template"}:
        raise ValueError(f"invalid reference_mode {reference_mode!r}")

    upper = name.upper()
    camel = "".join(part.capitalize() for part in name.split("_"))

    h_path = root / "ui" / "controls" / f"{name}.h"
    c_path = root / "ui" / "controls" / f"{name}.c"
    gallery_path = root / "samples" / "gallery" / f"{name}.c"
    case_dir = "cases" if reference_mode == "winui_package" else "template_cases"
    case_path = root / "reference" / case_dir / f"{name}.json"
    test_path = root / "tests" / "fixtures" / f"test_control_{name}.py"

    for p in (h_path, c_path, gallery_path, case_path, test_path):
        if p.exists():
            raise FileExistsError(f"refusing to overwrite existing file: {p}")
        p.parent.mkdir(parents=True, exist_ok=True)

    h_path.write_text(
        f"#ifndef IMPOSSIBLE_UI_CONTROL_{upper}_H\n"
        f"#define IMPOSSIBLE_UI_CONTROL_{upper}_H\n\n"
        f"#include <stdbool.h>\n"
        f"#include <stdint.h>\n\n"
        f"#define IM_CONTROL_INVENTORY_ID \"{inventory_id}\"\n"
        f"#define IM_TOUCH_MIN_DIP 40\n\n"
        f"typedef struct im_{name} {{\n"
        f"    const char *inventory_id;\n"
        f"    int visual_state;\n"
        f"    int density;\n"
        f"    int flow_rtl;\n"
        f"    int text_scale;\n"
        f"}} im_{name};\n\n"
        f"void im_{name}_init(im_{name} *ctl);\n\n"
        f"#endif\n",
        encoding="utf-8",
    )

    c_path.write_text(
        f"#include \"ui/controls/{name}.h\"\n\n"
        f"static const char *im_template_{name}(void) {{\n"
        f"    return \"{camel}\";\n"
        f"}}\n\n"
        f"static int im_state_{name}(const im_{name} *ctl) {{\n"
        f"    return ctl ? ctl->visual_state : 0;\n"
        f"}}\n\n"
        f"static int on_key(im_{name} *ctl, int key) {{\n"
        f"    (void)ctl; (void)key;\n"
        f"    return 0;\n"
        f"}}\n\n"
        f"static int on_pointer(im_{name} *ctl, int kind) {{\n"
        f"    if (!ctl) return 0;\n"
        f"    if (kind == 1) return IM_TOUCH_MIN_DIP;\n"
        f"    return 1;\n"
        f"}}\n\n"
        f"static int on_touch(im_{name} *ctl) {{\n"
        f"    return ctl ? IM_TOUCH_MIN_DIP : 0;\n"
        f"}}\n\n"
        f"static int on_pen(im_{name} *ctl) {{\n"
        f"    return on_pointer(ctl, 2);\n"
        f"}}\n\n"
        f"static const char *automation_peer(const im_{name} *ctl) {{\n"
        f"    return ctl ? ctl->inventory_id : IM_CONTROL_INVENTORY_ID;\n"
        f"}}\n\n"
        f"static int im_theme_{name}_token(int density, int flow_rtl, int text_scale) {{\n"
        f"    return density + flow_rtl + text_scale;\n"
        f"}}\n\n"
        f"void im_{name}_init(im_{name} *ctl) {{\n"
        f"    if (!ctl) return;\n"
        f"    ctl->inventory_id = IM_CONTROL_INVENTORY_ID;\n"
        f"    ctl->visual_state = im_state_{name}(ctl);\n"
        f"    ctl->density = 0;\n"
        f"    ctl->flow_rtl = 0;\n"
        f"    ctl->text_scale = 100;\n"
        f"    (void)im_template_{name}();\n"
        f"    (void)on_key(ctl, 0);\n"
        f"    (void)on_touch(ctl);\n"
        f"    (void)on_pen(ctl);\n"
        f"    (void)automation_peer(ctl);\n"
        f"    (void)im_theme_{name}_token(ctl->density, ctl->flow_rtl, ctl->text_scale);\n"
        f"}}\n",
        encoding="utf-8",
    )

    gallery_path.write_text(
        f"/* Gallery page stub for {name}. */\n"
        f"#include \"ui/controls/{name}.h\"\n\n"
        f"void gallery_page_{name}(void) {{\n"
        f"    im_{name} ctl;\n"
        f"    im_{name}_init(&ctl);\n"
        f"}}\n",
        encoding="utf-8",
    )

    states = ["Normal", "PointerOver", "Pressed", "Disabled", "Focused"]
    cases_list = [
        {
            "id": f"{name}-{st}-Dark",
            "case_group": name,
            "control": camel,
            "theme": "Dark",
            "scale": 1.0,
            "flow_direction": "LeftToRight",
            "state": st,
            "frame": {"width": 160, "height": 64},
            "properties": {"Width": 120, "Height": 32},
        }
        for st in states
    ]
    cases_list.extend([
        {
            "id": f"{name}-Normal-Light",
            "case_group": name,
            "control": camel,
            "theme": "Light",
            "scale": 1.5,
            "flow_direction": "LeftToRight",
            "state": "Normal",
            "frame": {"width": 160, "height": 64},
            "properties": {"Width": 120, "Height": 32},
        },
        {
            "id": f"{name}-Normal-HighContrast",
            "case_group": name,
            "control": camel,
            "theme": "HighContrast",
            "scale": 2.0,
            "flow_direction": "LeftToRight",
            "state": "Normal",
            "frame": {"width": 160, "height": 64},
            "properties": {"Width": 120, "Height": 32},
        },
        {
            "id": f"{name}-Normal-RTL-300",
            "case_group": name,
            "control": camel,
            "theme": "Light",
            "scale": 3.0,
            "flow_direction": "RightToLeft",
            "state": "Normal",
            "frame": {"width": 160, "height": 64},
            "properties": {"Width": 120, "Height": 32},
        },
    ])
    case_obj = {"cases": cases_list}
    case_path.write_text(json.dumps(case_obj, indent=2) + "\n", encoding="utf-8")

    test_path.write_text(
        f"import unittest\n\n\n"
        f"class TestControl{camel}(unittest.TestCase):\n"
        f"    def test_{name}_implemented(self):\n"
        f"        self.fail(\"control '{name}' is a scaffold stub and has not been implemented yet\")\n\n\n"
        f"if __name__ == \"__main__\":\n"
        f"    unittest.main()\n",
        encoding="utf-8",
    )

    return [h_path, c_path, gallery_path, case_path, test_path]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a new control skeleton matching docs/control-contract.md.")
    parser.add_argument("name", help="Control name in lowercase snake_case")
    parser.add_argument("--inventory-id", help="Inventory id from inventory.json (defaults to PascalCase name)")
    parser.add_argument(
        "--reference-mode",
        choices=["winui_package", "compiled_template"],
        default="winui_package",
        help="Whether verified against WinUI reference package or compiled template",
    )
    parser.add_argument("--root", type=pathlib.Path, default=ROOT, help="Repository root")
    args = parser.parse_args(argv)

    inv_id = args.inventory_id or "controls:" + "".join(p.capitalize() for p in args.name.split("_"))
    try:
        created = scaffold_control(args.root, args.name, inv_id, args.reference_mode)
    except (FileExistsError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    for p in created:
        print(f"created {p.relative_to(args.root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

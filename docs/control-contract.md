# Control Authoring Contract

Every control in `ui/controls/` implements its WinUI 3 counterpart from the pinned commit in `tools/winui/pin.json` and the pinned Windows 11 inventory in `inventory.json`. Controls in `ui/` remain portable: no operating system calls, no floating point, and no C standard library dependencies.

## Reference Package Rule

Every control shipped in the pinned WinUI reference package is verified against real WinUI renders and UI Automation dumps through `reference/run.py` and the `live` job of `.github/workflows/build.yml`. A control that the reference package lacks is checked against its compiled template in `ui/template_data.c` (compiled from `tools/winui/pin.json`), its pinned inventory record in `inventory.json`, and its deterministic script tests in `tests/test_ui.py`.

## Contract Points and Checks

Every control must satisfy all fourteen points below. Mechanical points are checked automatically by `python3 tools/check_control.py <name>` (and `--all`); runtime and visual points are checked by the named test harness.

- **`template`**: Compiled WinUI template referenced by key (`IM_CONTROL_TEMPLATE_KEY`) and verified against `im_templates[]` by a discoverable `unittest.TestCase` method, with no hardcoded hex colour literals in `.h` or `.c`; checked by `tools/check_control.py` (`template`) and `tools/winui/templates.py`.
- **`states`**: Declares and drives the WinUI visual states from the template without ad-hoc state forks; checked by `tools/check_control.py` (`states`) and `reference/cases/<name>.json`.
- **`keyboard`**: Reachable by Tab, operated by pinned inventory shortcuts, with an access key where labelled; checked by `tools/check_control.py` (`keyboard`) and `tests/test_ui.py` input scripts.
- **`pointer`**: Hover, press, capture, cancel, and leave semantics match WinUI; checked by `tools/check_control.py` (`pointer`) and `tests/test_ui.py` pointer scripts.
- **`touch`**: Hit target at least 40x40 DIP for touch input with equivalent action result; checked by `tools/check_control.py` (`touch`) and `tests/test_ui.py` touch scripts.
- **`pen`**: Barrel and tip hover, press, and proximity leave behave consistently with pointer; checked by `tools/check_control.py` (`pen`) and `tests/test_ui.py` pen scripts.
- **`automation`**: Automation peer exposes role, name, value, state, actions, and `inventory.json` id; checked by `tools/check_control.py` (`automation`) and `reference/run.py` UIA dump.
- **`mirroring`**: Right-to-left flow direction mirrors layout, icons, and horizontal navigation; checked by `tools/check_control.py` (`mirroring`) and `tests/test_ui.py` RTL layout test.
- **`density`**: Standard and compact density resource metrics apply without clipping; checked by `tools/check_control.py` (`density`) and `tests/test_ui.py` compact-density test.
- **`themes`**: Renders cleanly across Light, Dark, Default (`ElementTheme`), and High Contrast (`IM_THEME_HIGH_CONTRAST`) themes using theme tokens; checked by `tools/check_control.py` (`themes`) and `reference/cases/<name>.json` themes.
- **`text size`**: Scales cleanly at 100%, 150%, 200%, and 300% text and DPI scaling without truncation; checked by `tools/check_control.py` (`text_size`) and `tests/test_ui.py` scale cases.
- **`gallery page`**: Dedicated page in `samples/gallery/<name>.c` invoking `im_<name>_init(...)`; checked by `tools/check_control.py` (`gallery_page`) and registered by the gallery build in `D05 T01 §30`.
- **`matrix row`**: State-matrix entry in `reference/cases/<name>.json` covering every visual state; checked by `tools/check_control.py` (`matrix_row`) and `reference/run.py` or compiled-template check.
- **`test file`**: Discovered unit test in `tests/test_control_<name>.py` executing the control's behaviour; checked by `tools/check_control.py` (`test_file`).

## Shipped Phase-1 Controls

`python3 tools/check_control.py --all` runs `check_control()` on every control in `ui/controls/*.c`. The four Phase-1 controls (`button`, `listview`, `textbox`, `toggle`, shipped in `D01 T01 §7` before Phase-3 authoring sections existed) must pass `template` (including zero raw hex colour literals) and `automation` (real peer bindings with exact `inventory.json` ids) immediately; their remaining Phase-3 points are explicitly assigned in `PHASE1_DEFERRED_OBLIGATIONS` to `D05 T01 §6` (`keyboard`, `pointer`, `touch`, `pen`), `D05 T01 §30` (`gallery_page`), and `D05 T01 §55` (`states`, `mirroring`, `density`, `themes`, `text_size`, `matrix_row`, `test_file`). Every control added after `D05 T01 §1` must pass all 14 of 14 points with no deferrals.

## Control Layout and Scaffolding

Use `python3 tools/new_control.py <name>` to create a new control's skeleton instead of copying an existing control by hand. The generator writes:

- `ui/controls/<name>.h`: public control header declaring the state struct, source-qualified `IM_CONTROL_INVENTORY_ID` (e.g. `"controls:Button"`), `IM_TOUCH_MIN_DIP` (>= 40), and API.
- `ui/controls/<name>.c`: portable control implementation referencing the compiled template, visual states, input handlers (`keyboard`, `pointer`, `touch`, `pen`), automation peer, RTL mirroring, density, theme tokens, and text-size scaling, with zero raw hex colour literals.
- `samples/gallery/<name>.c`: gallery page stub including `ui/controls/<name>.h` and defining `gallery_page_<name>`.
- `reference/cases/<name>.json` (or `reference/template_cases/<name>.json` for controls absent from the reference package): strict `reference/run.py` `{"cases": [...]}` manifest covering states, Light/Dark/HighContrast themes, 1.0/1.5/2.0/3.0 scales, and RightToLeft mirroring.
- `tests/test_control_<name>.py`: red-first test stub discovered automatically by `unittest` and CI that fails with `AssertionError` until the control's real behaviour is implemented.

## Mechanical Verification Rules

`python3 tools/check_control.py <name>` inspects the five files above and reports one line per missing or invalid point. Removing any required file, marker, input handler, automation peer binding, inventory id, theme/density/mirroring/text-size coverage, gallery page, or matrix row exits non-zero and names the exact point that failed.

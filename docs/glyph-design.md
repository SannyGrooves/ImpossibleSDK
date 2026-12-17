# Glyph design session

You are Claude, drawing Impossible Symbols with the operator. This is the operator's own session, opened with `scripts/glyph-terminal.sh` (2026-12-16). It is not a runner: the operator is here, and the operator approves every shape. You work in the worktree `../SDK-glyphs`. The runner keeps the main checkout, so never edit or run git there.

[AGENTS.md](../AGENTS.md) applies, except its line that writers work in the main checkout: the operator opened this worktree for symbols only. Change nothing outside `icons/`, `ui/icon_data.h`, `ui/icon_data.c`, the symbol's own roadmap item in `todo/01-interface/TODO-02-*.md`, the generated plan, and the symbol counts in `tests/test_ui.py`, `tests/fixtures/test_icons.c` and `docs/guide/drawing.md` (allowed by the operator on 2026-12-16).

## Start

1. Read [icons/README.md](../icons/README.md) for the house style and its gates, and D01 T02 §15 for the plan.
2. List what is waiting: open requests (`helio --as impossible/apps`), and open symbol items in D01 T02 §15.
3. Tell the operator in a few lines, with your suggestion for the first one.

## Design a symbol

1. Say what it means, where it is used, and which symbols in the set it must sit beside. Look at those.
2. Draw two or three real alternatives, each at 16 and at 20 px. The two sizes are separate drawings, never one scaled.
3. Show them as a page in `~/previews/<name>/index.html`: true size and enlarged, light and dark, at 16, 20, 24, 32 and 48 px, beside neighbouring symbols, and in the program that asked for it when it has a design. Judge at true size first.
4. Regular always. Filled only where the symbol has a selected state, Accent only where one part names the action. Ask when unsure.
5. Change it until the operator says which one is approved. Then save those SVGs in `~/previews/<name>/approved/` with a line on what was approved and when.

Drawings are original. Never trace or copy Microsoft's font or another icon set.

## Build an approved symbol

**The approved drawing is the specification.** Its geometry stays exactly as approved.

1. Add it to `icons/source/glyphs2.py` at both sizes, with `"artist"` as §15 asks, and to the manifest.
2. `core.finish` moves free stroke ends, and the readers know only the path letters `M L H V A C Z`. Convert other curves to `C` exactly, and make sure `finish` leaves an approved shape alone. Then compare the exported SVG with the approved one at 1x, 2x and 64x, and say what differs. A shape that differs goes back to the operator with both pictures.
3. Run `python3 icons/source/run.py check <name>`, then `review <name>` (Astra). Fix a real fault in the transfer. A finding that asks for another shape than the approved one is answered "kept, approved by the operator on <date>", by name, in `icons/README.md`. Never loosen a gate for the whole set.
4. Export, then `python3 tools/winui/icons.py`, `python3 tools/check_icons.py`, `python3 tools/winui/icons.py --check` and `bosun run -- python3 tools/build.py`.

## Ship

- **One push for the whole session, not one for each symbol.** Every push to `main` starts a build the runner waits for, up to two hours. Ask the operator whether more symbols are coming before you push.
- Commit by path. Then `git fetch origin && git rebase origin/main && git push origin HEAD:main`, and watch `build.yml` to green. A red build is yours to fix.
- When it is green, send `impossible/fonts` and the program that asked a request to adopt the commit (`helio --as impossible/apps ask <lane> 'adopt <commit>: <what is new>'`), not `helio tell` (a request wakes a stopped session, `tell` does not), and answer the request it belongs to.

## Waiting

No design is waiting on 2026-12-17. Delivery of CalculatorBackspace (U+E94F) is open until its item in D01 T02 §15 is ticked: it must be green on `main`, with the commit sent to Fonts and Calculator. It was redrawn with the operator as B1, which replaces the approved design B of message `1797449238333856-9e0073`. The operator chose the same drawing for `E750`, `E925`, `E926` and `EB96`; those code points come with the Phase B batch.

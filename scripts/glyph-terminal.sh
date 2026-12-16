#!/usr/bin/env bash
# The operator's own Claude session for drawing Impossible Symbols, beside the SDK's runner (operator, 2026-12-16).
#   bash scripts/glyph-terminal.sh            open or attach (detach: Ctrl-b d)
#   bash scripts/glyph-terminal.sh install [<Windows folder>]   its shortcut; the desktop when no folder is named
# It works in its own worktree, ../SDK-glyphs, so the runner's checkout keeps its one writer. The brief is
# docs/glyph-design.md. Claude Opus draws the symbols (D01 T02 §15), so the model is named here.
set -uo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
WT="${GLYPH_WORKTREE:-${ROOT%/*}/SDK-glyphs}"
SESSION=impossible-sdk-glyphs
NAME="Impossible SDK - Glyph design"
SOCKET="/tmp/tmux-$(id -u)/default"
tm() { tmux -S "$SOCKET" "$@"; }

worktree() {
  timeout 30 git -C "$ROOT" fetch -q origin main || echo "could not reach origin: using the main already here" >&2
  [ -e "$WT" ] || { git -C "$ROOT" worktree add -q --detach "$WT" origin/main; return; }
  [ "$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)" = \
    "$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir)" ] \
    || { echo "$WT is not a worktree of this repository" >&2; return 1; }
  # Work of any kind in it, an edit or a commit main does not hold, stays exactly as it is.
  if [ -z "$(git -C "$WT" status --porcelain)" ] && git -C "$WT" merge-base --is-ancestor HEAD origin/main; then
    git -C "$WT" checkout -q --detach origin/main
  else
    echo "$WT holds work that is not on main yet: left as it is"
  fi
}

open() {
  if ! tm has-session -t "=$SESSION" 2>/dev/null; then
    command -v claude >/dev/null || { echo "claude is not installed" >&2; return 1; }
    worktree || return 1
    [ -d "${SOCKET%/*}" ] || mkdir -m 700 "${SOCKET%/*}" || return 1       # tmux makes it for -L, not for -S
    # A runner's variables may sit in the tmux server's environment; this session is nobody's runner.
    tm new-session -d -s "$SESSION" -c "$WT" -- env -u RUN_ENGINE -u CODEX_RUNNER_SESSION -u CODEX_RUNNER_ROOT \
      -u CODEX_THREAD_ID -u ANTIGRAVITY_CONVERSATION_ID -u ANTIGRAVITY_AGENT -u CLAUDE_PROJECT_DIR \
      claude --model opus "Read docs/glyph-design.md and follow it. Then tell me which symbols are waiting, and let us begin." \
      || return 1
  fi
  exec tmux -S "$SOCKET" attach -t "=$SESSION"
}

install() {
  local distro=${WSL_DISTRO_NAME:-Ubuntu} wtexe folder appdata dir tmp ico
  # shellcheck disable=SC2016  # PowerShell source
  wtexe=$(powershell.exe -NoProfile -Command '$a = Join-Path $env:LOCALAPPDATA "Microsoft\WindowsApps\wt.exe"; if (Test-Path $a) { $a }' | tr -d '\r')
  folder=${1:-$(powershell.exe -NoProfile -Command '[Environment]::GetFolderPath("Desktop")' | tr -d '\r')}
  appdata=$(powershell.exe -NoProfile -Command '[Environment]::GetFolderPath("LocalApplicationData")' | tr -d '\r')
  [ -n "$wtexe" ] && [ -n "$folder" ] && [ -n "$appdata" ] || { echo "Windows Terminal, the folder or AppData not found" >&2; return 1; }
  dir=$(wslpath -u "$appdata\\impossible-sdk") && mkdir -p "$dir" && tmp=$(mktemp -d) || return 1
  if ! { python3 "$ROOT/scripts/campaign-icon.py" frames "$ROOT/brand/png/icon-256.png" "$ROOT/brand/png/icon-16.png" "$tmp/base.ico" \
      && python3 "$ROOT/scripts/campaign-icon.py" overlay "$tmp/base.ico" claude "$tmp/glyphs.ico"; } >/dev/null; then
    rm -rf "$tmp"; echo "the icon could not be made, nothing installed" >&2; return 1
  fi
  ico="glyphs-$(sha256sum "$tmp/glyphs.ico" | cut -c1-8).ico"       # Windows caches an icon by its path
  mv "$tmp/glyphs.ico" "$dir/$ico" && rm -rf "$tmp" || return 1
  # shellcheck disable=SC2016  # PowerShell source: its $env: names are PowerShell's
  SC_PATH="$folder\\$NAME.lnk" SC_TARGET="$wtexe" SC_ICON="$appdata\\impossible-sdk\\$ico,0" \
  SC_TIP="Draw Impossible Symbols with Claude (detach: Ctrl-b d)" \
  SC_ARGS="--title \"$NAME\" wsl.exe -d $distro --cd \"$ROOT\" -- bash -l scripts/glyph-terminal.sh" \
  WSLENV="SC_PATH/w:SC_TARGET/w:SC_ARGS/w:SC_TIP/w:SC_ICON/w" \
    powershell.exe -NoProfile -Command '
      $s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:SC_PATH)
      $s.TargetPath = $env:SC_TARGET; $s.Arguments = $env:SC_ARGS; $s.Description = $env:SC_TIP
      $s.IconLocation = $env:SC_ICON; $s.Save()' || { echo "could not create: $NAME" >&2; return 1; }
  echo "created: $folder\\$NAME.lnk"
}

case "${1:-open}" in
  open) open || { rc=$?; read -r -p "Press Enter to close." _ || true; exit "$rc"; } ;;
  install) install "${2:-}" ;;
  *) echo "usage: glyph-terminal.sh [open|install [<Windows folder>]]" >&2; exit 2 ;;
esac

#!/usr/bin/env bash
# codex-runner.sh start|attach|stop|status|install -- the Codex runner: a Codex session (the model and effort in
# ~/.codex/config.toml) that builds this repository's ready TODO rows beside Claude, in its own worktree
# ../SDK-codex on a detached HEAD, with the brief docs/codex-runner-prompt.md. It commits there and pushes to main
# itself; Astra reviews its sections (owner, 2026-12-12; the same shape as Impossible OS's Codex lanes 5 and 14).
# Only the operator starts it; nothing restarts it.
#
#   bash scripts/codex-runner.sh start      # worktree + tmux session, then attach (detach: Ctrl-b d)
#   bash scripts/codex-runner.sh attach     # attach to the live session
#   bash scripts/codex-runner.sh stop       # end the session (the worktree and its work stay)
#   bash scripts/codex-runner.sh status
#   bash scripts/codex-runner.sh install    # the "Impossible SDK Codex runner" desktop shortcut
set -uo pipefail
# The shortcut starts this script from the runner's own worktree, which start moves to origin/main, so each start runs
# the launcher of main as of the start before it. bash reads a script as it runs, so it runs from a copy, never the
# file the checkout replaces.
if [ -z "${CODEX_RUNNER_COPY:-}" ]; then
  copy=$(mktemp) && cp "${BASH_SOURCE[0]}" "$copy" || exit 1
  CODEX_RUNNER_COPY=$copy CODEX_RUNNER_HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P) exec bash "$copy" "$@"
fi
trap 'rm -f "$CODEX_RUNNER_COPY"' EXIT
HERE=$CODEX_RUNNER_HERE
ROOT=$(cd "$HERE" && git rev-parse --path-format=absolute --git-common-dir) || exit 1; ROOT=${ROOT%/.git}
BRIEF=docs/codex-runner-prompt.md
WT=${CODEX_RUNNER_WORKTREE:-$(cd "$ROOT/.." && pwd -P)/SDK-codex}
SESSION=${CODEX_RUNNER_SESSION:-impossible-sdk-codex}
NAME="Impossible SDK Codex runner"
LANE=15  # the number on the shortcut's icon, as Impossible OS's lanes carry theirs
T() { tmux -S "/tmp/tmux-$(id -u)/default" "$@"; }
# 0 the session is alive, 1 it is not, 2 tmux could not be asked (missing, or its socket refused) or a session of
# that name is not this runner's (it carries no CODEX_RUNNER_WORKTREE of this worktree). Targets are exact (`=name`):
# tmux would otherwise match a sibling session whose name starts with this one.
# On 0 it sets SID, the session's tmux id ($N), which later commands target, so a session that replaced this one
# under the same name between the check and the act is never the one attached to or killed.
SID=
session() {
  local err
  if err=$(T has-session -t "=$SESSION" 2>&1 >/dev/null); then
    SID=$(T display-message -p -t "=$SESSION:" '#{session_id}' 2>/dev/null)
    [ -n "$SID" ] && [ "$(T show-environment -t "$SID" CODEX_RUNNER_WORKTREE 2>/dev/null)" = "CODEX_RUNNER_WORKTREE=$WT" ] \
      && return 0
    echo "a tmux session named $SESSION is not this runner's (worktree $WT), left alone" >&2; return 2
  fi
  case $err in
    *"can't find session"* | *"no server running"* | *"error connecting to"*"No such file or directory"*) return 1 ;;
  esac
  echo "could not ask tmux about $SESSION: ${err:-no answer}" >&2; return 2
}

# The worktree is kept between sessions. One with nothing of its own (no uncommitted change, no commit main lacks) is
# moved to origin/main at start; one with work in it is left as it is and reported, never reset. `create` only makes a
# missing one, so install never moves a live runner. Only a worktree this launcher made is the runner's: it carries
# the marker `codex-runner-owner` in its own git directory, and any other path is refused.
worktree() {
  git -C "$ROOT" fetch -q origin main || { echo "could not fetch origin/main" >&2; return 1; }
  if [ ! -e "$WT" ]; then
    # Made under a temporary name and moved into place only once marked, so an interrupted start leaves no unmarked
    # worktree at $WT for the next start to refuse.
    local part="$WT.partial-$$"
    git -C "$ROOT" worktree add -q --detach "$part" origin/main || return 1
    if ! { echo "$SESSION" > "$(git -C "$part" rev-parse --path-format=absolute --git-dir)/codex-runner-owner" \
           && git -C "$ROOT" worktree move "$part" "$WT"; }; then
      git -C "$ROOT" worktree remove --force "$part"; return 1
    fi
    return 0
  fi
  local common top
  common=$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
  top=$(git -C "$WT" rev-parse --show-toplevel 2>/dev/null)
  if [ "${common%/.git}" != "$ROOT" ] || [ "$top" != "$(cd "$WT" && pwd -P)" ] || [ "$top" = "$ROOT" ]; then
    echo "not a worktree of $ROOT beside its main tree, left alone: $WT" >&2; return 1
  fi
  if git -C "$WT" symbolic-ref -q HEAD >/dev/null; then
    echo "a worktree on a branch is another writer's, left alone: $WT ($(git -C "$WT" symbolic-ref --short HEAD))" >&2
    return 1
  fi
  local gitdir owner
  gitdir=$(git -C "$WT" rev-parse --path-format=absolute --git-dir)
  owner=$(cat "$gitdir/codex-runner-owner" 2>/dev/null) \
    || { echo "a worktree the Codex runner did not make, left alone: $WT" >&2; return 1; }
  [ "$owner" = "$SESSION" ] || { echo "the worktree belongs to session $owner, not $SESSION, left alone: $WT" >&2; return 1; }
  [ "${1:-}" = create ] && return 0
  # A row on file is unfinished even when everything is pushed (between a candidate's push and its review).
  local dirty ahead
  if ! dirty=$(git -C "$WT" status --porcelain) || ! ahead=$(git -C "$WT" rev-list -1 HEAD --not origin/main); then
    echo "could not read the worktree's state, left as it is: $WT" >&2; return 1
  fi
  if [ -n "$dirty" ] || [ -n "$ahead" ] || [ -s "$gitdir/codex-runner-row" ]; then
    echo "the Codex runner's worktree has work in it; left as it is:"
    [ -s "$gitdir/codex-runner-row" ] && echo "row in progress: $(cat "$gitdir/codex-runner-row")"
    git -C "$WT" status --short | head -10; git -C "$WT" log --oneline HEAD --not origin/main | head -10
  else
    git -C "$WT" checkout -q --no-overwrite-ignore --detach origin/main || return 1
  fi
}

install() {
  command -v powershell.exe >/dev/null 2>&1 || { echo "powershell.exe not found: run this from WSL on Windows" >&2; return 1; }
  local distro=${WSL_DISTRO_NAME:-Ubuntu} wtexe desktop appdata icodir icon tmp ico
  # shellcheck disable=SC2016  # PowerShell source
  wtexe=$(powershell.exe -NoProfile -Command '$a = Join-Path $env:LOCALAPPDATA "Microsoft\WindowsApps\wt.exe"; if (Test-Path $a) { $a }' | tr -d '\r')
  desktop=$(powershell.exe -NoProfile -Command '[Environment]::GetFolderPath("Desktop")' | tr -d '\r')
  appdata=$(powershell.exe -NoProfile -Command '[Environment]::GetFolderPath("LocalApplicationData")' | tr -d '\r')
  [ -n "$wtexe" ] && [ -n "$desktop" ] && [ -n "$appdata" ] || { echo "Windows Terminal, Desktop or AppData not found" >&2; return 1; }
  worktree create || return 1
  # The SDK icon with Codex's corner mark and its lane number 15 (operator, 2026-12-12: Impossible OS's lanes run to
  # 14, the SDK is 15 and Impossible Brand 16), beside the project's other campaign icons.
  # A failed icon fails the install: a shortcut without its number is not the shortcut. The old icon is removed only
  # after the new shortcut is saved, so an interrupted install leaves the old shortcut and its icon whole.
  icodir=$(wslpath -u "$appdata\\impossible-sdk"); tmp=$(mktemp -d)
  if mkdir -p "$icodir" && python3 "$ROOT/scripts/campaign-icon.py" frames "$ROOT/brand/png/icon-256.png" \
       "$ROOT/brand/png/icon-16.png" "$tmp/base.ico" >/dev/null \
     && python3 "$ROOT/scripts/campaign-icon.py" badge "$tmp/base.ico" codex "$tmp/badged.ico" >/dev/null \
     && python3 "$ROOT/scripts/campaign-icon.py" number "$tmp/badged.ico" codex "$LANE" "$tmp/runner.ico" >/dev/null; then
    # Windows caches a shortcut's icon by its path, so the icon is named for its content: a changed one shows.
    ico="codex-runner-$(sha256sum "$tmp/runner.ico" | cut -c1-8).ico"
    if ! { mv "$tmp/runner.ico" "$icodir/$ico.tmp" && mv "$icodir/$ico.tmp" "$icodir/$ico"; }; then
      rm -rf "$tmp"; echo "could not place the icon in $icodir" >&2; return 1
    fi
    icon="$appdata\\impossible-sdk\\$ico,0"
  else
    rm -rf "$tmp"; echo "the icon could not be made, nothing installed" >&2; return 1
  fi
  rm -rf "$tmp"
  # shellcheck disable=SC2016  # PowerShell source: its $env: names are PowerShell's
  SC_PATH="$desktop\\$NAME.lnk" SC_TARGET="$wtexe" SC_ICON="$icon" \
  SC_TIP="Start or attach the Codex runner (detach: Ctrl-b d)" \
  SC_ARGS="--title \"$NAME\" wsl.exe -d $distro --cd \"$WT\" -- env \"CODEX_RUNNER_WORKTREE=$WT\" \"CODEX_RUNNER_SESSION=$SESSION\" bash -l scripts/codex-runner.sh start" \
  WSLENV="SC_PATH/w:SC_TARGET/w:SC_ARGS/w:SC_TIP/w:SC_ICON/w" \
    powershell.exe -NoProfile -Command '
      $s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:SC_PATH)
      $s.TargetPath = $env:SC_TARGET
      $s.Arguments = $env:SC_ARGS
      $s.Description = $env:SC_TIP
      $s.IconLocation = $env:SC_ICON
      $s.Save()' || { echo "could not create: $NAME" >&2; return 1; }
  find "$icodir" -maxdepth 1 -name 'codex-runner-*.ico' ! -name "$ico" -delete
  echo "created: $desktop\\$NAME.lnk"
}

case "${1:-}" in
  start)
    session; alive=$?
    [ "$alive" = 2 ] && exit 1
    if [ "$alive" = 1 ]; then
      worktree || exit 1
      [ -f "$WT/$BRIEF" ] || { echo "no brief in the worktree: $WT/$BRIEF" >&2; exit 2; }
      # The new session's own id, so the attach below reaches it and never whichever session tmux would pick.
      SID=$(T new-session -d -P -F '#{session_id}' -s "$SESSION" -x 200 -y 50 -c "$WT" -e RUN_ENGINE=codex \
        -e "CODEX_RUNNER_WORKTREE=$WT" -e "CODEX_RUNNER_SESSION=$SESSION" \
        "codex 'Read $BRIEF and work as it says.'") && [ -n "$SID" ] || { echo "could not start $SESSION" >&2; exit 1; }
    fi
    T attach -t "$SID" ;;
  attach)
    session; alive=$?
    [ "$alive" = 1 ] && { echo "the Codex runner is not running ($SESSION)" >&2; exit 1; }
    [ "$alive" = 0 ] || exit 1
    T attach -t "$SID" ;;
  stop)
    session; alive=$?
    if [ "$alive" = 1 ]; then echo "the Codex runner is not running ($SESSION)"
    elif [ "$alive" = 0 ] && T kill-session -t "$SID"; then echo "the Codex runner stopped (its worktree stays: $WT)"
    else echo "could not stop the Codex runner ($SESSION)" >&2; exit 1; fi ;;
  status)
    session; alive=$?
    case $alive in 0) echo "session: alive ($SESSION)" ;; 1) echo "session: dead ($SESSION)" ;; *) exit 1 ;; esac
    if [ -e "$WT/.git" ]; then echo "worktree: $WT at $(git -C "$WT" log --oneline -1 2>/dev/null)"; else echo "worktree: none ($WT)"; fi ;;
  install) install ;;
  *) sed -n 2,12p "$CODEX_RUNNER_HERE/codex-runner.sh"; exit 2 ;;
esac

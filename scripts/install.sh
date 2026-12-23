#!/usr/bin/env sh
# Install the schematic skill into one or more agents' skill folders.
#
#   ./scripts/install.sh                       # every detected agent, user scope, copy
#   ./scripts/install.sh --agent claude        # one agent (repeatable)
#   ./scripts/install.sh --project ~/code/app  # project scope instead of user scope
#   ./scripts/install.sh --dest ~/some/skills  # any other agent: copy into this skills folder
#   ./scripts/install.sh --link                # symlink instead of copy (for development)
#   ./scripts/install.sh --uninstall
#
# Agents: claude, cursor, codex, opencode, agents (shared ~/.agents/skills), all
set -eu

NAME="schematic"
HERE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
SRC="$HERE/skills/$NAME"
MODE=copy; SCOPE=user; PROJECT=""; AGENTS=""; DESTS=""; UNINSTALL=0

while [ $# -gt 0 ]; do
  case "$1" in
    --agent) AGENTS="$AGENTS $2"; shift 2 ;;
    --project) SCOPE=project; PROJECT="$2"; shift 2 ;;
    --dest) DESTS="$DESTS $2"; shift 2 ;;
    --link) MODE=link; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

dir_for() {
  if [ "$SCOPE" = project ]; then
    case "$1" in
      claude) echo "$PROJECT/.claude/skills" ;; cursor) echo "$PROJECT/.cursor/skills" ;;
      opencode) echo "$PROJECT/.opencode/skills" ;; codex|agents) echo "$PROJECT/.agents/skills" ;;
    esac
  else
    case "$1" in
      claude) echo "$HOME/.claude/skills" ;; cursor) echo "$HOME/.cursor/skills" ;;
      opencode) echo "$HOME/.config/opencode/skills" ;; codex|agents) echo "$HOME/.agents/skills" ;;
    esac
  fi
}

detected() {
  [ -d "$HOME/.claude" ] && echo claude
  [ -d "$HOME/.cursor" ] && echo cursor
  [ -d "$HOME/.config/opencode" ] && echo opencode
  echo agents
}

install_into() {
  base="$1"; target="$base/$NAME"
  if [ "$UNINSTALL" = 1 ]; then
    rm -rf "$target" && echo "removed $target"; return
  fi
  mkdir -p "$base"
  rm -rf "$target"
  if [ "$MODE" = link ]; then ln -s "$SRC" "$target"; else cp -R "$SRC" "$target"; fi
  find "$target" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
  echo "installed $NAME -> $target ($MODE)"
}

[ -f "$SRC/SKILL.md" ] || { echo "missing $SRC/SKILL.md" >&2; exit 1; }
case " $AGENTS " in *" all "*) AGENTS="claude cursor opencode agents" ;; esac
[ -n "$AGENTS$DESTS" ] || AGENTS=$(detected)
[ "$SCOPE" = user ] || [ -d "$PROJECT" ] || { echo "project dir not found: $PROJECT" >&2; exit 1; }

DONE=""
for a in $AGENTS; do
  base=$(dir_for "$a")
  [ -n "$base" ] || { echo "unknown agent: $a (use --dest for other agents)" >&2; exit 2; }
  case " $DONE " in *" $base "*) continue ;; esac
  DONE="$DONE $base"
  install_into "$base"
done
for base in $DESTS; do install_into "$base"; done
echo "Start a new agent session so the skill list is reloaded."

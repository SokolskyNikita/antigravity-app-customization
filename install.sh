#!/bin/sh
# Installs the agy-guard hooks.
#
#   ./install.sh project [DIR]   into DIR/.agents (default: this folder); applies to that project only
#   ./install.sh global          into ~/.gemini/config; applies to every project, app and CLI,
#                                and also writes the shadow-skill stubs (gemini/config/skills/names.txt)
#                                and the global rules (gemini/AGENTS.md -> ~/.gemini/AGENTS.md)
#   ./install.sh uninstall project [DIR] | uninstall global
#
# hooks.json is merged: only the "agy-guard" entry is added, replaced or removed.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
action=install
if [ "${1:-}" = "uninstall" ]; then action=uninstall; shift; fi

case "${1:-}" in
  project) dest="$(cd "${2:-$here}" && pwd)/.agents" ;;
  global)  dest="$HOME/.gemini/config" ;;
  *) sed -n '2,9p' "$0"; exit 2 ;;
esac

mkdir -p "$dest/hooks"
python3 - "$action" "$here/gemini/config/hooks.json" "$dest/hooks.json" <<'EOF'
import json, os, sys
action, source, target = sys.argv[1:]
ours = json.load(open(source))
try:
    current = json.load(open(target))
except FileNotFoundError:
    current = {}
for name in ours:
    current.pop(name, None)
if action == "install":
    current.update(ours)
if current:
    with open(target, "w") as f:
        json.dump(current, f, indent=2)
        f.write("\n")
elif os.path.exists(target):
    os.remove(target)
EOF

if [ "$action" = install ]; then
  cp "$here/gemini/config/hooks/agy_guard.py" "$dest/hooks/agy_guard.py"
  # Keep an existing guard.json: it holds the user's own settings.
  [ -f "$dest/hooks/guard.json" ] || cp "$here/gemini/config/hooks/guard.json" "$dest/hooks/guard.json"
  echo "Installed agy-guard into $dest"
else
  rm -f "$dest/hooks/agy_guard.py" "$dest/hooks/guard.json"
  rmdir "$dest/hooks" 2>/dev/null || true
  echo "Removed agy-guard from $dest"
fi

# Shadow skills (global only): stubs that hide the built-in skills listed in gemini/config/skills/names.txt.
if [ "$dest" = "$HOME/.gemini/config" ]; then
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    stub="$dest/skills/$name/SKILL.md"
    want=$(sed "s/{{name}}/$name/" "$here/gemini/config/skills/SKILL.template.md")
    if [ "$action" = install ]; then
      mkdir -p "$dest/skills/$name"
      printf '%s\n' "$want" > "$stub"
    elif [ -f "$stub" ] && [ "$(cat "$stub")" = "$want" ]; then
      # Remove only our own stub, never a skill the user wrote.
      rm "$stub"
      rmdir "$dest/skills/$name" 2>/dev/null || true
    fi
  done < "$here/gemini/config/skills/names.txt"
  echo "Shadow skills: $action done for $(grep -c . "$here/gemini/config/skills/names.txt") names"
fi

# Global rules (global install only). An existing different file is kept as AGENTS.md.bak.
# Uninstall leaves the rules in place: they may hold the user's own edits.
if [ "$dest" = "$HOME/.gemini/config" ] && [ "$action" = install ]; then
  rules="$HOME/.gemini/AGENTS.md"
  if [ -f "$rules" ] && ! cmp -s "$here/gemini/AGENTS.md" "$rules"; then
    cp "$rules" "$rules.bak"
    echo "Kept the previous global rules as $rules.bak"
  fi
  cp "$here/gemini/AGENTS.md" "$rules"
  echo "Installed global rules into $rules"
fi

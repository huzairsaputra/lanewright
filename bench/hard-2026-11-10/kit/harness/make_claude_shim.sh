#!/usr/bin/env bash
# Build a `claude` stand-in folder for one Codex run (test 110b, w-patch cells):
#   make_claude_shim.sh <dir> <log-file>
# <dir> gets `claude` (bash) and `claude.cmd` (cmd / PowerShell); both call claude_shim.py with <log-file> baked in,
# so the log works even when Codex does not pass extra environment variables to its shell commands. run_codex.sh puts
# <dir> first on Codex's PATH when CODEX_CLAUDE_SHIM=<dir>. <dir> must not exist yet or be empty.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
[ $# -eq 2 ] || { echo "usage: make_claude_shim.sh <dir> <log-file>" >&2; exit 2; }
dir="$1" log="$2"
[ ! -e "$dir" ] || [ -z "$(ls -A "$dir")" ] || { echo "shim dir not empty: $dir" >&2; exit 2; }
mkdir -p "$dir" "$(dirname "$log")"
w() { cygpath -w "$1" 2>/dev/null || echo "$1"; }
pyu="$(command -v py)" || { echo "py launcher not found" >&2; exit 2; }
logw="$(w "$(cd "$(dirname "$log")" && pwd)/$(basename "$log")")"
shimw="$(w "$here/claude_shim.py")"
cat >"$dir/claude" <<EOF
#!/usr/bin/env bash
# claude stand-in (harness test 110b): logs the call, answers --version, says "Not logged in" to anything else
exec "$pyu" -I "$shimw" "$logw" bash "\$@"
EOF
chmod +x "$dir/claude"
printf '@"%s" -I "%s" "%s" cmd %%*\r\n@exit /b %%ERRORLEVEL%%\r\n' "$(w "$pyu")" "$shimw" "$logw" >"$dir/claude.cmd"
echo "$dir"

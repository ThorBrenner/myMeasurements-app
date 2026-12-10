#!/usr/bin/env bash
# Run the Frontend's Prettier on files passed by pre-commit (paths are repo-relative).
set -euo pipefail
cd "$(dirname "$0")/../Frontend"
files=()
for f in "$@"; do files+=("${f#Frontend/}"); done
[ ${#files[@]} -eq 0 ] && exit 0
npx --no-install prettier --check "${files[@]}"

#!/bin/sh
# Run the agent in the current directory: ./your_program.sh -p "your prompt"
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="$ROOT"
if [ -f "$ROOT/.env" ]; then
  # uv treats this variable as a space-separated list, so escape spaces in the path.
  export UV_ENV_FILE="$(printf '%s' "$ROOT/.env" | sed 's/ /\\ /g')"
fi
exec uv run --project "$ROOT" --quiet python -P -m app.main "$@"

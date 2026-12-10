#!/usr/bin/env bash
#
# run.sh - set up and run the Doozy API for local development.
#
# Usage:
#   ./run.sh [command] [args...]
#
# Commands:
#   start            Set everything up, then run the dev server (default)
#   setup            Create .env and the virtualenv, start the DB, run migrations
#   test             Run the Django test suite
#   superuser        Create a Django admin superuser
#   manage <args>    Run any manage.py command, e.g. ./run.sh manage shell
#   stop             Stop the Docker containers (data is kept)
#   help             Show this message
#
# Environment variables (all optional):
#   API_HOST     Host the dev server binds to      (default: 127.0.0.1)
#   API_PORT     Port the dev server listens on    (default: 8000)
#   PYTHON_BIN   Python interpreter used for venv  (default: python3)
#   VENV_DIR     Virtualenv directory              (default: .venv)
#   SKIP_DB=1    Do not start Docker; use the PostgreSQL described in .env

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

readonly API_HOST="${API_HOST:-127.0.0.1}"
readonly API_PORT="${API_PORT:-8000}"
readonly PYTHON_BIN="${PYTHON_BIN:-python3}"
readonly VENV_DIR="${VENV_DIR:-.venv}"
readonly SKIP_DB="${SKIP_DB:-0}"

readonly REQUIREMENTS_FILE="requirements.txt"
readonly REQUIREMENTS_STAMP="${VENV_DIR}/.requirements.sha256"
readonly ENV_FILE=".env"
readonly ENV_EXAMPLE_FILE=".env.example"
readonly MIN_PYTHON="3.12"

PY="${VENV_DIR}/bin/python"

# --- Logging ----------------------------------------------------------------

if [[ -t 1 ]]; then
  readonly C_BLUE=$'\033[34m' C_YELLOW=$'\033[33m' C_RED=$'\033[31m' C_RESET=$'\033[0m'
else
  readonly C_BLUE="" C_YELLOW="" C_RED="" C_RESET=""
fi

info() { printf '%s==>%s %s\n' "$C_BLUE" "$C_RESET" "$*"; }
warn() { printf '%swarning:%s %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
die()  { printf '%serror:%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }

trap 'die "command failed on line ${LINENO}: ${BASH_COMMAND}"' ERR

# --- Helpers ----------------------------------------------------------------

usage() {
  sed -n '3,/^$/p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || die "'$1' is required but was not found. $2"
}

file_hash() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

compose() {
  if docker compose version >/dev/null 2>&1; then
    docker compose "$@"
  elif command -v docker-compose >/dev/null 2>&1; then
    docker-compose "$@"
  else
    die "Docker Compose is required. Install Docker Desktop or the compose plugin, or run with SKIP_DB=1."
  fi
}

# --- Setup steps ------------------------------------------------------------

ensure_env_file() {
  if [[ -f "$ENV_FILE" ]]; then
    return
  fi
  [[ -f "$ENV_EXAMPLE_FILE" ]] || die "Missing ${ENV_FILE} and ${ENV_EXAMPLE_FILE}."
  cp "$ENV_EXAMPLE_FILE" "$ENV_FILE"
  warn "Created ${ENV_FILE} from ${ENV_EXAMPLE_FILE}. Review it, especially DB_PASSWORD."
}

ensure_venv() {
  require_cmd "$PYTHON_BIN" "Install Python ${MIN_PYTHON}+ or set PYTHON_BIN."

  if ! "$PYTHON_BIN" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
    die "Python ${MIN_PYTHON}+ is required (found: $("$PYTHON_BIN" --version 2>&1))."
  fi

  if [[ ! -x "$PY" ]]; then
    info "Creating virtualenv in ${VENV_DIR}"
    "$PYTHON_BIN" -m venv "$VENV_DIR"
  fi

  [[ -f "$REQUIREMENTS_FILE" ]] || die "Missing ${REQUIREMENTS_FILE}."

  local current_hash
  current_hash="$(file_hash "$REQUIREMENTS_FILE")"

  if [[ ! -f "$REQUIREMENTS_STAMP" ]] || [[ "$(cat "$REQUIREMENTS_STAMP")" != "$current_hash" ]]; then
    info "Installing dependencies"
    "$PY" -m pip install --quiet --disable-pip-version-check -r "$REQUIREMENTS_FILE"
    printf '%s\n' "$current_hash" > "$REQUIREMENTS_STAMP"
  fi
}

start_db() {
  if [[ "$SKIP_DB" == "1" ]]; then
    info "SKIP_DB=1, using the database configured in ${ENV_FILE}"
    return
  fi

  require_cmd docker "Install Docker, or run with SKIP_DB=1 and point .env at your own PostgreSQL."
  info "Starting PostgreSQL (waiting until healthy)"
  compose up -d --wait db
}

run_migrations() {
  info "Applying database migrations"
  "$PY" manage.py migrate --noinput
}

prepare() {
  ensure_env_file
  ensure_venv
  start_db
  run_migrations
}

# --- Commands ---------------------------------------------------------------

cmd_setup() {
  prepare
  info "Setup complete. Start the server with: ./run.sh"
}

cmd_start() {
  prepare
  info "Starting dev server at http://${API_HOST}:${API_PORT}"
  exec "$PY" manage.py runserver "${API_HOST}:${API_PORT}"
}

cmd_test() {
  ensure_env_file
  ensure_venv
  start_db
  "$PY" manage.py test "$@"
}

cmd_superuser() {
  prepare
  "$PY" manage.py createsuperuser
}

cmd_manage() {
  [[ $# -gt 0 ]] || die "Usage: ./run.sh manage <manage.py arguments>"
  ensure_env_file
  ensure_venv
  "$PY" manage.py "$@"
}

cmd_stop() {
  require_cmd docker "Nothing to stop without Docker."
  info "Stopping containers (volumes are preserved)"
  compose down
}

# --- Entry point ------------------------------------------------------------

main() {
  local command="${1:-start}"
  [[ $# -gt 0 ]] && shift

  case "$command" in
    start)            cmd_start ;;
    setup)            cmd_setup ;;
    test)             cmd_test "$@" ;;
    superuser)        cmd_superuser ;;
    manage)           cmd_manage "$@" ;;
    stop)             cmd_stop ;;
    help|-h|--help)   usage ;;
    *)                usage >&2; die "unknown command: ${command}" ;;
  esac
}

main "$@"
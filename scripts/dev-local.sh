#!/usr/bin/env bash
# Run the whole stack locally without Docker: PostgreSQL (pgvector), Redis, backend, Celery worker
# and beat, ai-service and the Next.js dev server.
#
#   scripts/dev-local.sh up        start everything that is not running yet
#   scripts/dev-local.sh status    show every process and health URL
#   scripts/dev-local.sh logs [x]  follow all logs, or only one service
#   scripts/dev-local.sh down      stop every process; data stays under $MVA_DEV_ROOT
#
# A second stack can run next to the first one: set MVA_DEV_ROOT, MVA_ENV_FILE and the
# MVA_{PG,REDIS,BACKEND,AI,FRONTEND}_PORT variables (and NEXT_DIST_DIR for the frontend).
#
# All state lives under $MVA_DEV_ROOT (default /tmp/mva_dev). To start from scratch, run `down`
# and remove that directory yourself; this script never deletes data.
#
# Needs: .venv at the repository root (backend + ai-service requirements installed), PostgreSQL
# with pgvector (initdb, pg_ctl, psql, createdb), redis-server, ffprobe and ffmpeg, curl, and
# frontend/node_modules (pnpm install) unless MVA_SKIP_FRONTEND=1.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

DEV_ROOT="${MVA_DEV_ROOT:-/tmp/mva_dev}"
PG_DIR="$DEV_ROOT/pg"
REDIS_DIR="$DEV_ROOT/redis"
LOG_DIR="$DEV_ROOT/logs"
PID_DIR="$DEV_ROOT/pids"
ENV_FILE="${MVA_ENV_FILE:-$REPO_DIR/.env.development}"
ENV_EXAMPLE="$REPO_DIR/.env.development.example"

PG_PORT="${MVA_PG_PORT:-55432}"
REDIS_PORT="${MVA_REDIS_PORT:-6380}"
DB_NAME=meeting_dev
BACKEND_PORT="${MVA_BACKEND_PORT:-8000}"
AI_PORT="${MVA_AI_PORT:-8001}"
FRONTEND_PORT="${MVA_FRONTEND_PORT:-3100}"

VENV_BIN="$REPO_DIR/.venv/bin"
SERVICES="backend worker beat ai-service frontend"
READY_TIMEOUT_SECONDS=120
STOP_TIMEOUT_SECONDS=20

log() { printf '[dev-local] %s\n' "$*"; }
fail() { printf '[dev-local] ERROR: %s\n' "$*" >&2; exit 1; }

require_command() {
  command -v "$1" >/dev/null 2>&1 || fail "'$1' is not installed. $2"
}

pid_file() { printf '%s/%s.pid' "$PID_DIR" "$1"; }
log_file() { printf '%s/%s.log' "$LOG_DIR" "$1"; }

# Command-line fragment that identifies each service, so a stale pid file never kills a stranger.
marker_for() {
  case "$1" in
    backend) printf 'uvicorn app.main:app --port %s' "$BACKEND_PORT" ;;
    ai-service) printf 'uvicorn app.main:app --port %s' "$AI_PORT" ;;
    worker) printf 'celery_app worker' ;;
    beat) printf 'celery_app beat' ;;
    frontend) printf 'next' ;;
    *) fail "unknown service '$1'" ;;
  esac
}

is_running() {
  local file pid
  file="$(pid_file "$1")"
  [ -f "$file" ] || return 1
  pid="$(cat "$file")"
  kill -0 "$pid" 2>/dev/null || return 1
  ps -o command= -p "$pid" 2>/dev/null | grep -q -- "$(marker_for "$1")"
}

stop_tree() {
  local pid="$1" child
  for child in $(pgrep -P "$pid" 2>/dev/null || true); do
    stop_tree "$child"
  done
  kill "$pid" 2>/dev/null || true
}

# Wait for a process to exit after SIGTERM (Celery finishes its current task first), then force it.
wait_exit() {
  local pid="$1" waited=0
  while kill -0 "$pid" 2>/dev/null; do
    if [ "$waited" -ge "$STOP_TIMEOUT_SECONDS" ]; then
      log "pid $pid ignored SIGTERM for ${STOP_TIMEOUT_SECONDS}s, sending SIGKILL"
      kill -9 "$pid" 2>/dev/null || true
      return
    fi
    sleep 1
    waited=$((waited + 1))
  done
}

load_env() {
  if [ ! -f "$ENV_FILE" ]; then
    cp "$ENV_EXAMPLE" "$ENV_FILE"
    log "created $ENV_FILE from the example (mock mode; edit it to use real providers)"
  fi
  set -a
  # shellcheck disable=SC1090
  . "$ENV_FILE"
  set +a
}

check_prerequisites() {
  [ -x "$VENV_BIN/python" ] || fail "missing $REPO_DIR/.venv. Create it with: python3 -m venv .venv && .venv/bin/pip install -r backend-api/requirements-dev.txt -r ai-service/requirements.txt"
  require_command initdb "Install PostgreSQL with pgvector (brew install postgresql@14 pgvector)."
  require_command pg_ctl "Install PostgreSQL with pgvector."
  require_command psql "Install PostgreSQL with pgvector."
  require_command createdb "Install PostgreSQL with pgvector."
  require_command redis-server "Install Redis (brew install redis)."
  require_command redis-cli "Install Redis (brew install redis)."
  require_command ffprobe "Install ffmpeg (brew install ffmpeg); the worker probes every upload."
  require_command ffmpeg "Install ffmpeg (brew install ffmpeg); the worker repairs browser recordings."
  require_command curl "Install curl."
  if [ "${MVA_SKIP_FRONTEND:-0}" != "1" ] && [ ! -d "$REPO_DIR/frontend/node_modules" ]; then
    fail "frontend/node_modules is missing. Run 'pnpm install' in frontend, or set MVA_SKIP_FRONTEND=1."
  fi
}

utf8_locale() {
  if locale -a 2>/dev/null | grep -qi '^en_US\.utf-\?8$'; then
    printf 'en_US.UTF-8'
  else
    printf 'C.UTF-8'
  fi
}

start_postgres() {
  if [ ! -f "$PG_DIR/PG_VERSION" ]; then
    log "creating the PostgreSQL cluster in $PG_DIR"
    # UTF8 is required: the shell's C locale would otherwise create an SQL_ASCII cluster and any
    # Vietnamese text (registration included) fails with "conversion between UTF8 and SQL_ASCII".
    initdb -D "$PG_DIR" -U postgres --auth=trust -E UTF8 --locale="$(utf8_locale)" >"$LOG_DIR/initdb.log" 2>&1 \
      || fail "initdb failed, see $LOG_DIR/initdb.log"
  fi
  if ! pg_ctl -D "$PG_DIR" status >/dev/null 2>&1; then
    log "starting PostgreSQL on port $PG_PORT"
    pg_ctl -D "$PG_DIR" -o "-p $PG_PORT -k $DEV_ROOT -c listen_addresses=127.0.0.1" \
      -l "$LOG_DIR/postgres.log" -w start >/dev/null || fail "PostgreSQL did not start, see $LOG_DIR/postgres.log"
  fi

  local encoding
  encoding="$(psql -h 127.0.0.1 -p "$PG_PORT" -U postgres -d template1 -Atc \
    "select pg_encoding_to_char(encoding) from pg_database where datname = 'template1'")"
  [ "$encoding" = "UTF8" ] || fail "the cluster in $PG_DIR uses $encoding, not UTF8. Run '$0 down', remove $PG_DIR yourself and run 'up' again."

  local exists
  exists="$(psql -h 127.0.0.1 -p "$PG_PORT" -U postgres -d template1 -Atc \
    "select 1 from pg_database where datname = '$DB_NAME'")"
  [ "$exists" = "1" ] || createdb -h 127.0.0.1 -p "$PG_PORT" -U postgres "$DB_NAME"
  psql -h 127.0.0.1 -p "$PG_PORT" -U postgres -d "$DB_NAME" -qc "CREATE EXTENSION IF NOT EXISTS vector" \
    || fail "the pgvector extension is not available. Install it (brew install pgvector)."
}

start_redis() {
  if redis-cli -p "$REDIS_PORT" ping >/dev/null 2>&1; then
    return
  fi
  log "starting Redis on port $REDIS_PORT"
  redis-server --port "$REDIS_PORT" --bind 127.0.0.1 --daemonize yes --save "" \
    --dir "$REDIS_DIR" --logfile "$LOG_DIR/redis.log" >/dev/null
}

migrate() {
  log "applying database migrations"
  (cd "$REPO_DIR/backend-api" && "$VENV_BIN/alembic" upgrade head) >"$LOG_DIR/alembic.log" 2>&1 \
    || fail "alembic failed, see $LOG_DIR/alembic.log"
}

# Start one service in the background unless it already runs.
#   spawn <name> <directory> <command...>
spawn() {
  local name="$1" directory="$2"
  shift 2
  if is_running "$name"; then
    log "$name is already running"
    return
  fi
  log "starting $name (log: $(log_file "$name"))"
  (cd "$directory" && exec "$@") >"$(log_file "$name")" 2>&1 &
  printf '%s' "$!" >"$(pid_file "$name")"
}

start_services() {
  spawn ai-service "$REPO_DIR/ai-service" \
    "$VENV_BIN/python" -m uvicorn app.main:app --port "$AI_PORT" --log-level warning
  spawn backend "$REPO_DIR/backend-api" \
    "$VENV_BIN/python" -m uvicorn app.main:app --port "$BACKEND_PORT" --log-level warning
  spawn worker "$REPO_DIR/backend-api" \
    "$VENV_BIN/celery" -A app.workers.celery_app.celery_app worker --loglevel=info -c 2
  spawn beat "$REPO_DIR/backend-api" \
    "$VENV_BIN/celery" -A app.workers.celery_app.celery_app beat --loglevel=info \
    -s "$DEV_ROOT/celerybeat-schedule"
  if [ "${MVA_SKIP_FRONTEND:-0}" != "1" ]; then
    spawn frontend "$REPO_DIR/frontend" \
      "$REPO_DIR/frontend/node_modules/.bin/next" dev -p "$FRONTEND_PORT"
  fi
}

wait_for() {
  local name="$1" url="$2" waited=0
  until curl -fsS "$url" >/dev/null 2>&1; do
    if [ "$waited" -ge "$READY_TIMEOUT_SECONDS" ]; then
      fail "$name did not become ready within ${READY_TIMEOUT_SECONDS}s ($url). See $(log_file "$name")"
    fi
    sleep 1
    waited=$((waited + 1))
  done
  log "$name is ready ($url)"
}

cmd_up() {
  check_prerequisites
  mkdir -p "$LOG_DIR" "$PID_DIR" "$REDIS_DIR"
  load_env
  export STORAGE_ROOT="${STORAGE_ROOT:-/tmp/mva_storage}"
  mkdir -p "$STORAGE_ROOT"
  start_postgres
  start_redis
  migrate
  start_services
  wait_for ai-service "http://127.0.0.1:$AI_PORT/health/ready"
  wait_for backend "http://127.0.0.1:$BACKEND_PORT/health/ready"
  if [ "${MVA_SKIP_FRONTEND:-0}" != "1" ]; then
    wait_for frontend "http://127.0.0.1:$FRONTEND_PORT/login"
  fi
  if [ "${MVA_SKIP_FRONTEND:-0}" = "1" ]; then
    log "stack is up (frontend skipped). Backend http://localhost:$BACKEND_PORT/docs"
  else
    log "stack is up. Frontend http://localhost:$FRONTEND_PORT  Backend http://localhost:$BACKEND_PORT/docs"
  fi
}

cmd_status() {
  local name state
  for name in $SERVICES; do
    if is_running "$name"; then state="running (pid $(cat "$(pid_file "$name")"))"; else state="stopped"; fi
    printf '%-11s %s\n' "$name" "$state"
  done
  if pg_ctl -D "$PG_DIR" status >/dev/null 2>&1; then
    printf '%-11s running (port %s)\n' postgres "$PG_PORT"
  else
    printf '%-11s stopped\n' postgres
  fi
  if redis-cli -p "$REDIS_PORT" ping >/dev/null 2>&1; then
    printf '%-11s running (port %s)\n' redis "$REDIS_PORT"
  else
    printf '%-11s stopped\n' redis
  fi
  curl -fsS "http://127.0.0.1:$BACKEND_PORT/health/ready" 2>/dev/null && echo || echo "backend /health/ready: unreachable"
  curl -fsS "http://127.0.0.1:$AI_PORT/health/ready" 2>/dev/null && echo || echo "ai-service /health/ready: unreachable"
}

cmd_logs() {
  local target="${1:-}"
  if [ -n "$target" ]; then
    [ -f "$(log_file "$target")" ] || fail "no log for '$target'. Services: $SERVICES"
    exec tail -n 100 -f "$(log_file "$target")"
  fi
  exec tail -n 20 -f "$LOG_DIR"/*.log
}

cmd_down() {
  local name pid
  for name in $SERVICES; do
    if is_running "$name"; then
      pid="$(cat "$(pid_file "$name")")"
      log "stopping $name"
      stop_tree "$pid"
      wait_exit "$pid"
    fi
    rm -f "$(pid_file "$name")"
  done
  redis-cli -p "$REDIS_PORT" shutdown nosave >/dev/null 2>&1 || true
  pg_ctl -D "$PG_DIR" stop -m fast >/dev/null 2>&1 || true
  log "stopped. Data is kept in $DEV_ROOT"
}

case "${1:-}" in
  up) cmd_up ;;
  status) cmd_status ;;
  logs) cmd_logs "${2:-}" ;;
  down) cmd_down ;;
  *) printf 'Usage: %s {up|status|logs [service]|down}\n' "$0" >&2; exit 2 ;;
esac

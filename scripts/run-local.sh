#!/usr/bin/env bash
# Run the whole app on this machine for hands-on use. Docker only hosts PostgreSQL (pgvector) and
# MinIO (docker-compose.infra.yml); Redis, backend, Celery worker and beat, ai-service and the
# Next.js dev server all run directly from the repository.
#
#   scripts/run-local.sh up        start everything that is not running yet, then print the URLs
#   scripts/run-local.sh status    show every process, container and health URL
#   scripts/run-local.sh logs [x]  follow all logs, or only one service
#   scripts/run-local.sh down      stop the processes and containers; all data is kept
#
# Providers: settings come from .env.development (copied from .env.development.example on the first
# run, mock mode). Put GLADIA_API_KEY and OPENAI_API_KEY there to use the real providers. Ports,
# database and MinIO settings are set by this script and override whatever the file says.
#
# State lives in $MVA_STATE_DIR (default <repo>/.local-run, git-ignored): logs, pids, Redis dump,
# temp files and, optionally, the live ASR model. Database and object data live in the Docker
# volumes mva-local_postgres_data and mva-local_minio_data. To wipe them:
#   docker compose -p mva-local -f docker-compose.infra.yml down -v
#
# Needs: .venv at the repository root (backend + ai-service requirements), frontend/node_modules
# (pnpm install), Docker running, redis-server, ffmpeg, ffprobe, curl.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

STATE_DIR="${MVA_STATE_DIR:-$REPO_DIR/.local-run}"
LOG_DIR="$STATE_DIR/logs"
PID_DIR="$STATE_DIR/pids"
REDIS_DIR="$STATE_DIR/redis"
TMP_DIR="$STATE_DIR/tmp"
ASR_MODEL_DIR="${MVA_ASR_MODEL_DIR:-$STATE_DIR/asr_models/vietnote-int8/streaming/int8}"
ENV_FILE="${MVA_ENV_FILE:-$REPO_DIR/.env.development}"
ENV_EXAMPLE="$REPO_DIR/.env.development.example"
COMPOSE_FILE="$REPO_DIR/docker-compose.infra.yml"

PG_PORT="${MVA_PG_PORT:-55432}"
PG_USER="${MVA_PG_USER:-postgres}"
PG_PASSWORD="${MVA_PG_PASSWORD:-postgres}"
PG_DB="${MVA_PG_DB:-meeting_dev}"
MINIO_PORT="${MVA_MINIO_PORT:-59000}"
MINIO_CONSOLE_PORT="${MVA_MINIO_CONSOLE_PORT:-59001}"
MINIO_USER="${MVA_MINIO_USER:-minioadmin}"
MINIO_PASSWORD="${MVA_MINIO_PASSWORD:-minioadmin}"
REDIS_PORT="${MVA_REDIS_PORT:-6390}"
BACKEND_PORT="${MVA_BACKEND_PORT:-8000}"
AI_PORT="${MVA_AI_PORT:-8001}"
FRONTEND_PORT="${MVA_FRONTEND_PORT:-3000}"

VENV_BIN="$REPO_DIR/.venv/bin"
SEED_EMAIL="${MVA_SEED_EMAIL:-admin@transcript.com}"
SEED_PASSWORD="${MVA_SEED_PASSWORD:-admin123}"
SEED_NAME="${MVA_SEED_NAME:-Admin}"
SERVICES="backend worker beat ai-service frontend"
READY_TIMEOUT_SECONDS=120
STOP_TIMEOUT_SECONDS=20

log() { printf '[run-local] %s\n' "$*"; }
fail() { printf '[run-local] ERROR: %s\n' "$*" >&2; exit 1; }

require_command() {
  command -v "$1" >/dev/null 2>&1 || fail "'$1' is not installed. $2"
}

pid_file() { printf '%s/%s.pid' "$PID_DIR" "$1"; }
log_file() { printf '%s/%s.log' "$LOG_DIR" "$1"; }

compose() {
  MVA_PG_PORT="$PG_PORT" MVA_PG_USER="$PG_USER" MVA_PG_PASSWORD="$PG_PASSWORD" MVA_PG_DB="$PG_DB" \
    MVA_MINIO_PORT="$MINIO_PORT" MVA_MINIO_CONSOLE_PORT="$MINIO_CONSOLE_PORT" \
    MVA_MINIO_USER="$MINIO_USER" MVA_MINIO_PASSWORD="$MINIO_PASSWORD" \
    docker compose -p mva-local -f "$COMPOSE_FILE" "$@"
}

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

port_in_use() { lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1; }

# A port taken by one of our own services is fine (the service is reused); anything else is not.
check_free_ports() {
  local name port
  for name in backend:$BACKEND_PORT ai-service:$AI_PORT frontend:$FRONTEND_PORT; do
    port="${name#*:}"
    name="${name%%:*}"
    if port_in_use "$port" && ! is_running "$name"; then
      fail "port $port is used by another process (needed by $name). Free it or set MVA_$(printf '%s' "$name" | tr 'a-z-' 'A-Z_')_PORT."
    fi
  done
}

check_prerequisites() {
  [ -x "$VENV_BIN/python" ] || fail "missing $REPO_DIR/.venv. Create it with: python3 -m venv .venv && .venv/bin/pip install -r backend-api/requirements-dev.txt -r ai-service/requirements.txt"
  [ -d "$REPO_DIR/frontend/node_modules" ] || fail "frontend/node_modules is missing. Run 'pnpm install' in frontend."
  require_command docker "Install and start Docker Desktop or OrbStack; it hosts PostgreSQL and MinIO."
  require_command redis-server "Install Redis (brew install redis)."
  require_command redis-cli "Install Redis (brew install redis)."
  require_command ffprobe "Install ffmpeg (brew install ffmpeg); the worker probes every upload."
  require_command ffmpeg "Install ffmpeg (brew install ffmpeg); the worker repairs browser recordings."
  require_command curl "Install curl."
  require_command lsof "lsof is needed to detect port conflicts."
  docker info >/dev/null 2>&1 || fail "the Docker daemon is not running. Start Docker Desktop or OrbStack and retry."
}

# Load the provider settings, then force every address this script controls.
load_env() {
  if [ ! -f "$ENV_FILE" ]; then
    cp "$ENV_EXAMPLE" "$ENV_FILE"
    log "created $ENV_FILE from the example (mock mode; add API keys there to use real providers)"
  fi
  set -a
  # shellcheck disable=SC1090
  . "$ENV_FILE"
  set +a

  export STORAGE_ROOT="$TMP_DIR"
  export DATABASE_URL="postgresql+asyncpg://$PG_USER:$PG_PASSWORD@127.0.0.1:$PG_PORT/$PG_DB"
  export AGENT_CHECKPOINT_DB_URL="postgresql://$PG_USER:$PG_PASSWORD@127.0.0.1:$PG_PORT/$PG_DB"
  export REDIS_URL="redis://127.0.0.1:$REDIS_PORT/0"
  export MINIO_ENDPOINT="127.0.0.1:$MINIO_PORT"
  export MINIO_ACCESS_KEY="$MINIO_USER"
  export MINIO_SECRET_KEY="$MINIO_PASSWORD"
  export MINIO_SECURE=false
  export AI_SERVICE_URL="http://127.0.0.1:$AI_PORT"
  export BACKEND_API_URL="http://127.0.0.1:$BACKEND_PORT"
  export NEXT_PUBLIC_BACKEND_API_URL="http://localhost:$BACKEND_PORT"
  export CORS_ORIGINS="http://localhost:$FRONTEND_PORT,http://127.0.0.1:$FRONTEND_PORT"

  if [ -z "${LIVE_ASR_ENCODER:-}" ] && [ -f "$ASR_MODEL_DIR/encoder.int8.onnx" ]; then
    export LIVE_ASR_ENGINE=sherpa
    export LIVE_ASR_ENCODER="$ASR_MODEL_DIR/encoder.int8.onnx"
    export LIVE_ASR_DECODER="$ASR_MODEL_DIR/decoder.int8.onnx"
    export LIVE_ASR_JOINER="$ASR_MODEL_DIR/joiner.int8.onnx"
    export LIVE_ASR_TOKENS="$ASR_MODEL_DIR/tokens.txt"
    log "live draft transcript: using the model in $ASR_MODEL_DIR"
  elif [ -z "${LIVE_ASR_ENCODER:-}" ]; then
    log "live draft transcript is off (no ASR model). To enable it:"
    log "  .venv/bin/python scripts/download_asr_model.py vietnote-int8 $STATE_DIR/asr_models"
  fi
}

start_infra() {
  log "starting PostgreSQL and MinIO in Docker (the first run pulls the images)"
  compose up -d --wait postgres minio >"$LOG_DIR/docker.log" 2>&1 \
    || fail "docker compose failed, see $LOG_DIR/docker.log"
  psql_enable_vector
}

# The pgvector image ships the extension; creating it here keeps migrations independent of the role.
psql_enable_vector() {
  docker exec mva_local_postgres psql -U "$PG_USER" -d "$PG_DB" -qc "CREATE EXTENSION IF NOT EXISTS vector" \
    >>"$LOG_DIR/docker.log" 2>&1 || fail "could not enable pgvector, see $LOG_DIR/docker.log"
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
    -s "$STATE_DIR/celerybeat-schedule"
  spawn frontend "$REPO_DIR/frontend" \
    "$REPO_DIR/frontend/node_modules/.bin/next" dev -p "$FRONTEND_PORT"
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

# Create the demo login and put it on the Pro plan (the assistant's editing tools need Pro).
seed_user() {
  "$VENV_BIN/python" "$SCRIPT_DIR/seed_local_user.py" "http://127.0.0.1:$BACKEND_PORT" \
    "$SEED_EMAIL" "$SEED_PASSWORD" "$SEED_NAME" 2>&1 | while read -r line; do log "$line"; done
}

cmd_up() {
  check_prerequisites
  mkdir -p "$LOG_DIR" "$PID_DIR" "$REDIS_DIR" "$TMP_DIR"
  check_free_ports
  load_env
  start_infra
  start_redis
  migrate
  start_services
  wait_for ai-service "http://127.0.0.1:$AI_PORT/health/ready"
  wait_for backend "http://127.0.0.1:$BACKEND_PORT/health/ready"
  wait_for frontend "http://127.0.0.1:$FRONTEND_PORT/login"
  seed_user
  cat <<EOF

  App        http://localhost:$FRONTEND_PORT
  API docs   http://localhost:$BACKEND_PORT/docs
  Login      $SEED_EMAIL / $SEED_PASSWORD
  MinIO      http://localhost:$MINIO_CONSOLE_PORT  (user $MINIO_USER)
  Logs       scripts/run-local.sh logs [backend|worker|beat|ai-service|frontend]
  Stop       scripts/run-local.sh down

EOF
}

cmd_status() {
  local name state
  for name in $SERVICES; do
    if is_running "$name"; then state="running (pid $(cat "$(pid_file "$name")"))"; else state="stopped"; fi
    printf '%-11s %s\n' "$name" "$state"
  done
  if redis-cli -p "$REDIS_PORT" ping >/dev/null 2>&1; then
    printf '%-11s running (port %s)\n' redis "$REDIS_PORT"
  else
    printf '%-11s stopped\n' redis
  fi
  if docker info >/dev/null 2>&1; then
    compose ps --format '{{.Service}} {{.Status}}' 2>/dev/null | while read -r service status; do
      printf '%-11s %s (docker)\n' "$service" "$status"
    done
  else
    echo "docker      daemon not running"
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
  if docker info >/dev/null 2>&1; then
    compose stop >/dev/null 2>&1 || true
  fi
  log "stopped. Data is kept in the Docker volumes and in $STATE_DIR"
}

case "${1:-}" in
  up) cmd_up ;;
  status) cmd_status ;;
  logs) cmd_logs "${2:-}" ;;
  down) cmd_down ;;
  *) printf 'Usage: %s {up|status|logs [service]|down}\n' "$0" >&2; exit 2 ;;
esac

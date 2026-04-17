#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
BACKEND_VENV="$BACKEND_DIR/.venv"
BACKEND_REQ="$BACKEND_DIR/requirements.txt"
BACKEND_STAMP="$BACKEND_VENV/.requirements_installed"
FRONTEND_STAMP="$FRONTEND_DIR/node_modules/.install-stamp"

ensure_backend_deps() {
  if [ ! -d "$BACKEND_VENV" ]; then
    echo "[backend] Creating virtual environment..."
    python3 -m venv "$BACKEND_VENV"
  fi

  if [ ! -f "$BACKEND_STAMP" ] || [ "$BACKEND_REQ" -nt "$BACKEND_STAMP" ]; then
    echo "[backend] Installing Python dependencies..."
    "$BACKEND_VENV/bin/pip" install -r "$BACKEND_REQ"
    touch "$BACKEND_STAMP"
  fi
}

ensure_frontend_deps() {
  if [ ! -d "$FRONTEND_DIR/node_modules" ] || [ ! -f "$FRONTEND_STAMP" ] || [ "$FRONTEND_DIR/package.json" -nt "$FRONTEND_STAMP" ] || [ "$FRONTEND_DIR/package-lock.json" -nt "$FRONTEND_STAMP" ]; then
    echo "[frontend] Installing Node dependencies..."
    (cd "$FRONTEND_DIR" && npm install)
    mkdir -p "$FRONTEND_DIR/node_modules"
    touch "$FRONTEND_STAMP"
  fi
}

cleanup() {
  echo ""
  echo "Stopping services..."
  if [ -n "${BACK_PID:-}" ] && kill -0 "$BACK_PID" 2>/dev/null; then
    kill "$BACK_PID" 2>/dev/null || true
  fi
  if [ -n "${FRONT_PID:-}" ] && kill -0 "$FRONT_PID" 2>/dev/null; then
    kill "$FRONT_PID" 2>/dev/null || true
  fi
}

trap cleanup INT TERM EXIT

ensure_backend_deps
ensure_frontend_deps

echo "Starting backend on http://localhost:8000 ..."
(
  cd "$BACKEND_DIR"
  "$BACKEND_VENV/bin/python" manage.py runserver 8000
) &
BACK_PID=$!

echo "Starting frontend on http://localhost:5173 ..."
(
  cd "$FRONTEND_DIR"
  npm run dev
) &
FRONT_PID=$!

echo ""
echo "App running:"
echo "- Frontend: http://localhost:5173"
echo "- Backend:  http://localhost:8000"
echo "Press Ctrl+C to stop both"
echo ""

while true; do
  if ! kill -0 "$BACK_PID" 2>/dev/null; then
    wait "$BACK_PID" || true
    break
  fi

  if ! kill -0 "$FRONT_PID" 2>/dev/null; then
    wait "$FRONT_PID" || true
    break
  fi

  sleep 1
done

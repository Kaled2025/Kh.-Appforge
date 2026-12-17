#!/bin/bash
# KH AppForge v1.1 — one-command local run.
#   ./run.sh            -> http://127.0.0.1:8877
#   PORT=9000 ./run.sh  -> custom port
set -e
cd "$(dirname "$0")"
PY=python3
# This VM's system Python stdlib is broken; prefer the workspace Python.
[ -x "$HOME/workspace/tools/bin/python3" ] && PY="$HOME/workspace/tools/bin/python3"
export PORT="${PORT:-8877}"
exec "$PY" server.py

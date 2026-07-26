#!/usr/bin/env bash
# RCR s2t Launcher

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    python3 app.py
else
    echo "Error: Virtual environment not found in $DIR/venv"
    exit 1
fi

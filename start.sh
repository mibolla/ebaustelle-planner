#!/bin/sh
# E-Baustellen-Planer starten → http://127.0.0.1:8050
cd "$(dirname "$0")"
python3 -c "import flask, numpy" 2>/dev/null || pip3 install -r requirements.txt
( sleep 1.5; open "http://127.0.0.1:8050" 2>/dev/null || xdg-open "http://127.0.0.1:8050" 2>/dev/null ) &
exec python3 app/backend/server.py

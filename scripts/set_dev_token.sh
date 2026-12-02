#!/usr/bin/env bash
set -euo pipefail

root=/opt/kotanta-dev
umask 077
exec 9>"$root/deploy.lock"
flock -w 300 9

python3 -c '
import json
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.request import urlopen

path = Path(sys.argv[1])
token = sys.stdin.readline(256).strip()
if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]{15,128}", token):
    sys.exit("Invalid Telegram token format.")
try:
    with urlopen(f"https://api.telegram.org/bot{token}/getMe", timeout=10) as response:
        identity = json.load(response)
except (URLError, ValueError, TimeoutError):
    sys.exit("Telegram could not verify the token.")
if not identity.get("ok"):
    sys.exit("Telegram rejected the token.")
lines = path.read_text().splitlines()
for index, line in enumerate(lines):
    if line.startswith("SANTA_TELEGRAM_BOT_TOKEN="):
        lines[index] = "SANTA_TELEGRAM_BOT_TOKEN=" + token
        break
else:
    lines.append("SANTA_TELEGRAM_BOT_TOKEN=" + token)
with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as file:
    file.write("\n".join(lines) + "\n")
Path(file.name).replace(path)
' "$root/.env"

if [[ -L "$root/current" ]]; then
    cd "$root/current"
    docker compose --env-file "$root/.env" -p kotanta-dev -f infra/compose.yaml +        -f infra/compose.dev.yaml --profile media --profile bot up --build --wait api worker bot
    printf 'Telegram token saved and dev services updated.\n'
else
    printf 'Telegram token saved. The first deployment will start the bot.\n'
fi

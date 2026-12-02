#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
    dev) stack=dev; other=prod ;;
    prod) stack=prod; other=dev ;;
    *) printf 'Expected dev or prod\n' >&2; exit 2 ;;
esac
if [[ $(id -u) != 0 ]]; then
    printf 'Run this command as root on the VPS\n' >&2
    exit 2
fi
root=/opt/kotanta-$stack
umask 077
exec 9>"$root/deploy.lock"
flock -w 300 9

python3 -c '
import json
import os
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.request import urlopen

path = Path(sys.argv[1])
other = Path(sys.argv[2])
token = sys.stdin.readline(256).strip()
if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]{15,128}", token):
    sys.exit("Invalid Telegram token format.")
if other.exists() and any(
    line.partition("=")[2].partition(":")[0] == token.partition(":")[0]
    for line in other.read_text().splitlines()
    if line.startswith("SANTA_TELEGRAM_BOT_TOKEN=")
):
    sys.exit("Use a different Telegram bot for each environment.")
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
    owner = path.stat()
    os.fchown(file.fileno(), owner.st_uid, owner.st_gid)
Path(file.name).replace(path)
' "$root/.env" "/opt/kotanta-$other/.env"

flock -u 9
if [[ -f "$root/current/infra/compose.hosted.yaml" && ! -e "$root/stopped" ]]; then
    owner=$(stat -c '%U' "$root/.env")
    runuser -u "$owner" -- env SSH_ORIGINAL_COMMAND=up /usr/local/sbin/kotanta-stack "$stack"
else
    printf 'Telegram token saved for %s. It will be used at startup.\n' "$stack"
fi

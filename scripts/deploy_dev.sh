#!/usr/bin/env bash
set -euo pipefail

root=/opt/kotanta-dev
if [[ ! ${SSH_ORIGINAL_COMMAND:-} =~ ^deploy\ ([0-9a-f]{40})$ ]]; then
    printf 'Expected deploy followed by a Git commit SHA\n' >&2
    exit 2
fi
sha=${BASH_REMATCH[1]}

umask 022
exec 9>"$root/deploy.lock"
flock -w 300 9

release=$(mktemp -d "$root/releases/$sha.XXXXXX")
chmod 755 "$release"
tar --extract --gzip --directory "$release" --no-same-owner --no-same-permissions
test -s "$release/web/dist/index.html"
test -f "$release/infra/compose.dev.yaml"

compose=(
    docker compose --env-file "$root/.env" -p kotanta-dev
    -f "$release/infra/compose.yaml" -f "$release/infra/compose.dev.yaml"
    --profile media --profile bot
)

"${compose[@]}" build api migrate
"${compose[@]}" up --wait db s3
"${compose[@]}" run --rm --no-deps migrate
"${compose[@]}" up --wait api caddy worker

if "${compose[@]}" config --format json | python3 -c '
import json, sys
token = json.load(sys.stdin)["services"]["bot"]["environment"]["SANTA_TELEGRAM_BOT_TOKEN"]
sys.exit(0 if token else 1)
'; then
    "${compose[@]}" up --build --no-deps --wait bot
else
    "${compose[@]}" stop bot
fi

ln -sfn "$release" "$root/current"
printf 'Deployed %s\n' "$sha"

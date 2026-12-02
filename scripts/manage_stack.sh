#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
    dev|prod) stack=$1 ;;
    *) printf 'Expected dev or prod\n' >&2; exit 2 ;;
esac
root=/opt/kotanta-$stack
project=kotanta-$stack
command=${SSH_ORIGINAL_COMMAND:-}
if [[ "$command" != up && "$command" != down && ! "$command" =~ ^deploy\ ([0-9a-f]{40})$ ]]; then
    printf 'Expected up, down, or deploy followed by a Git commit SHA\n' >&2
    exit 2
fi

umask 022
exec 9>"$root/deploy.lock"
flock -w 300 9

if [[ "$command" == down ]]; then
    touch "$root/stopped"
    # Filter by the project label so stopping also works before the first hosted release.
    running=$(docker ps -q --filter "label=com.docker.compose.project=$project")
    if [[ -n "$running" ]]; then
        mapfile -t containers <<< "$running"
        docker stop "${containers[@]}"
    fi
    printf '%s stopped\n' "$project"
    exit 0
fi

if [[ "$command" =~ ^deploy\ ([0-9a-f]{40})$ ]]; then
    sha=${BASH_REMATCH[1]}
    release=$(mktemp -d "$root/releases/$sha.XXXXXX")
    chmod 755 "$release"
    tar --extract --gzip --directory "$release" --no-same-owner --no-same-permissions
    test -s "$release/web/dist/index.html"
else
    release=$(realpath -e "$root/current")
fi
test -f "$release/infra/compose.hosted.yaml"

if [[ "$command" != up && -e "$root/stopped" ]]; then
    ln -sfn "$release" "$root/current"
    printf 'Staged %s while %s is stopped\n' "$sha" "$project"
    printf 'STAGED\n'
    exit 0
fi

compose=(
    docker compose --env-file "$root/.env" -p "$project"
    -f "$release/infra/compose.yaml" -f "$release/infra/compose.monitoring.yaml"
    -f "$release/infra/compose.hosted.yaml" --profile media --profile bot
)

"${compose[@]}" build api migrate
"${compose[@]}" up --wait db s3
"${compose[@]}" run --rm --no-deps migrate
"${compose[@]}" up --wait api caddy worker prometheus grafana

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
if [[ "$command" == up ]]; then
    rm -f "$root/stopped"
fi
printf '%s running release %s\n' "$project" "${release##*/}"

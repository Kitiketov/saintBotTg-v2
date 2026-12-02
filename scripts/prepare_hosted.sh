#!/usr/bin/env bash
set -euo pipefail

if [[ $(id -u) != 0 || ! ${1:-} =~ ^[0-9]+$ ]]; then
    printf 'Run as root with the owner Telegram ID\n' >&2
    exit 2
fi

source_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
install -d -m 755 /opt/kotanta-edge/caddy
install -m 644 "$source_root/infra/compose.edge.yaml" /opt/kotanta-edge/compose.edge.yaml
install -m 644 "$source_root/infra/caddy/edge.Caddyfile" /opt/kotanta-edge/caddy/edge.Caddyfile
install -m 755 "$source_root/scripts/manage_stack.sh" /usr/local/sbin/kotanta-stack
install -m 755 "$source_root/scripts/set_stack_token.sh" /usr/local/sbin/kotanta-set-token

if ! id kotanta-prod-deploy >/dev/null 2>&1; then
    useradd --create-home --shell /bin/bash --groups docker kotanta-prod-deploy
fi
install -d -m 750 -o kotanta-prod-deploy -g kotanta-prod-deploy /opt/kotanta-prod
install -d -m 755 -o kotanta-prod-deploy -g kotanta-prod-deploy /opt/kotanta-prod/releases
if [[ ! -L /opt/kotanta-prod/current ]]; then
    install -m 644 -o kotanta-prod-deploy -g kotanta-prod-deploy /dev/null /opt/kotanta-prod/stopped
fi

python3 - "$1" <<'PY'
import os
import pwd
import secrets
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

owner_id = sys.argv[1]
for stack, host, port, grafana_port, subnet, account in (
    ("dev", "dev.kotanta.ru", 8080, 3001, "172.31.247", "kotanta-deploy"),
    ("prod", "kotanta.ru", 8081, 3002, "172.31.248", "kotanta-prod-deploy"),
):
    root = Path(f"/opt/kotanta-{stack}")
    path = root / ".env"
    if stack == "dev" and not path.is_file():
        sys.exit("Existing dev configuration was not found.")
    lines = path.read_text().splitlines() if path.exists() else []
    existing = {line.partition("=")[0]: line.partition("=")[2] for line in lines if "=" in line}
    database_password = existing.get("POSTGRES_PASSWORD") or secrets.token_hex(24)
    defaults = {
        "POSTGRES_PASSWORD": database_password,
        "SANTA_DATABASE_URL": f"postgresql+asyncpg://santa:{database_password}@db:5432/santa",
        "SANTA_BOT_SERVICE_TOKEN": secrets.token_hex(32),
        "SANTA_TELEGRAM_BOT_TOKEN": "",
        "SANTA_S3_ENDPOINT_URL": "http://s3:8333",
        "SANTA_S3_REGION": "us-east-1",
        "SANTA_S3_BUCKET": f"kotanta-{stack}-media",
        "SANTA_S3_ACCESS_KEY_ID": secrets.token_hex(16),
        "SANTA_S3_SECRET_ACCESS_KEY": secrets.token_hex(32),
        "SANTA_GRAFANA_ADMIN_PASSWORD": secrets.token_hex(24),
        "SANTA_GRAFANA_ANONYMOUS": "true",
        "SANTA_SYSTEM_ADMIN_TELEGRAM_IDS": owner_id,
        "SANTA_TELEGRAM_PUBLICATION_OWNER_ID": owner_id,
    }
    changes = {key: value for key, value in defaults.items() if not existing.get(key)}
    changes.update({
        "SANTA_HOSTNAME": host,
        "SANTA_WEB_ORIGIN": f"https://{host}",
        "SANTA_HTTP_PORT": str(port),
        "SANTA_PROXY_CIDR": f"{subnet}.0/28",
        "SANTA_PROXY_CADDY_IP": f"{subnet}.2",
        "SANTA_PROXY_API_IP": f"{subnet}.3",
        "SANTA_GRAFANA_URL": f"https://{host}/grafana/",
        "SANTA_GRAFANA_PORT": str(grafana_port),
    })
    kept = [line for line in lines if line.partition("=")[0] not in changes]
    profile = pwd.getpwnam(account)
    with NamedTemporaryFile(mode="w", dir=root, delete=False) as file:
        os.fchown(file.fileno(), profile.pw_uid, profile.pw_gid)
        file.write("\n".join([*kept, *(f"{key}={value}" for key, value in changes.items())]) + "\n")
    Path(file.name).replace(path)
    lock = root / "deploy.lock"
    lock.touch(exist_ok=True)
    os.chown(lock, profile.pw_uid, profile.pw_gid)
    os.chmod(lock, 0o640)
PY

# Preserve the command already pinned in the dev deployment key.
cat > /usr/local/sbin/kotanta-dev-deploy <<'EOF'
#!/usr/bin/env bash
exec /usr/local/sbin/kotanta-stack dev
EOF
chmod 755 /usr/local/sbin/kotanta-dev-deploy

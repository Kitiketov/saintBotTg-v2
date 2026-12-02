"""Back up or restore PostgreSQL and S3 media as one private archive."""

import argparse
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def aws(profile: str, *args: str, capture: bool = False) -> str:
    executable = shutil.which("aws")
    if executable is None:
        raise SystemExit("Install AWS CLI and make it available on PATH")
    result = subprocess.run(
        [executable, "--profile", profile, *args],
        check=True,
        stdout=subprocess.PIPE if capture else None,
    )
    return result.stdout.decode("utf-8") if capture else ""


def backup(compose: list[str], args: argparse.Namespace, workspace: Path) -> None:
    database = workspace / "database.dump"
    media = workspace / "media"
    media.mkdir()
    with database.open("xb") as output:
        subprocess.run(
            [
                *compose,
                "pg_dump",
                "--format=custom",
                "--no-owner",
                "--no-privileges",
                "-U",
                "santa",
                "-d",
                "santa",
            ],
            check=True,
            stdout=output,
        )
    aws(
        args.media_profile,
        "s3",
        "sync",
        args.media_bucket,
        str(media),
        "--only-show-errors",
    )
    archive = workspace / "backup.tar.gz"
    with tarfile.open(archive, "x:gz") as bundle:
        bundle.add(database, arcname=database.name)
        bundle.add(media, arcname=media.name)
    aws(
        args.backup_profile,
        "s3",
        "cp",
        str(archive),
        args.archive,
        "--only-show-errors",
    )


def restore(compose: list[str], args: argparse.Namespace, workspace: Path) -> None:
    database_tables = subprocess.check_output(
        [
            *compose,
            "psql",
            "-XAt",
            "--set",
            "ON_ERROR_STOP=1",
            "-U",
            "santa",
            "-d",
            "santa",
            "-c",
            "SELECT count(*) FROM pg_catalog.pg_tables WHERE schemaname = 'public'",
        ],
        text=True,
    )
    if database_tables.strip() != "0":
        raise SystemExit("Restore requires an empty PostgreSQL database")
    media_bucket = args.media_bucket.removeprefix("s3://").rstrip("/")
    existing = aws(
        args.media_profile,
        "s3api",
        "list-objects-v2",
        "--bucket",
        media_bucket,
        "--max-keys",
        "1",
        "--output",
        "json",
        capture=True,
    )
    if json.loads(existing).get("Contents"):
        raise SystemExit("Restore requires an empty media bucket")

    archive = workspace / "backup.tar.gz"
    aws(
        args.backup_profile,
        "s3",
        "cp",
        args.archive,
        str(archive),
        "--only-show-errors",
    )
    with tarfile.open(archive, "r:gz") as bundle:
        bundle.extractall(workspace, filter="data")
    database = workspace / "database.dump"
    media = workspace / "media"
    if not database.is_file() or not media.is_dir():
        raise SystemExit("Backup archive must contain database.dump and media/")
    aws(
        args.media_profile,
        "s3",
        "sync",
        str(media),
        args.media_bucket,
        "--no-follow-symlinks",
        "--only-show-errors",
    )
    with database.open("rb") as source:
        subprocess.run(
            [
                *compose,
                "pg_restore",
                "--single-transaction",
                "--no-owner",
                "--no-privileges",
                "-U",
                "santa",
                "-d",
                "santa",
            ],
            check=True,
            stdin=source,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["backup", "restore"])
    parser.add_argument("--project", required=True, help="Name of the Compose project")
    parser.add_argument("--env-file", type=Path, default=ROOT / "infra" / ".env")
    parser.add_argument(
        "--media-bucket", required=True, help="S3 URI of the media bucket"
    )
    parser.add_argument("--media-profile", required=True)
    parser.add_argument(
        "--archive", required=True, help="S3 URI of a specific .tar.gz object"
    )
    parser.add_argument("--backup-profile", required=True)
    args = parser.parse_args()
    archive_path = args.archive.removeprefix("s3://").split("/", 1)
    if (
        not args.media_bucket.startswith("s3://")
        or not args.media_bucket.removeprefix("s3://").rstrip("/")
        or "/" in args.media_bucket.removeprefix("s3://").rstrip("/")
        or not args.archive.startswith("s3://")
        or len(archive_path) != 2
        or not archive_path[0]
        or not archive_path[1].endswith(".tar.gz")
        or archive_path[0] == args.media_bucket.removeprefix("s3://").rstrip("/")
    ):
        parser.error("Use separate S3 buckets and a .tar.gz archive key")
    compose = [
        "docker",
        "compose",
        "-p",
        args.project,
        "--env-file",
        str(args.env_file.resolve()),
        "-f",
        str(ROOT / "infra" / "compose.yaml"),
        "exec",
        "-T",
        "db",
    ]
    os.umask(0o077)
    with TemporaryDirectory(prefix="santa-release-backup-") as directory:
        work = Path(directory)
        if args.command == "backup":
            backup(compose, args, work)
        else:
            restore(compose, args, work)
    print(f"{args.command} complete")


if __name__ == "__main__":
    main()

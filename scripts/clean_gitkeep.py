"""Remove redundant .gitkeep files, considering only non-ignored Git files."""

import argparse
from pathlib import Path
import subprocess


def clean_gitkeep(root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
        check=True,
        stdout=subprocess.PIPE,
    )
    files = {Path(name.decode("utf-8", errors="surrogateescape")) for name in result.stdout.split(b"\0") if name}
    existing = {path for path in files if (root / path).is_file() or (root / path).is_symlink()}
    removed = []
    for path in sorted(existing):
        if path.name != ".gitkeep":
            continue
        placeholder = root / path
        if placeholder.is_symlink() or any(parent.is_symlink() for parent in placeholder.parents):
            continue
        if any(other != path and other.is_relative_to(path.parent) for other in existing):
            placeholder.unlink()
            removed.append(path)
            print(f"Removed redundant placeholder: {path.as_posix()}")
    return removed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hook", action="store_true", help="Fail after fixing files so the commit can be reviewed.")
    args = parser.parse_args()
    removed = clean_gitkeep(Path(__file__).resolve().parents[1])
    return int(args.hook and bool(removed))


if __name__ == "__main__":
    raise SystemExit(main())

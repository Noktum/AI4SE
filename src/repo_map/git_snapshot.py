"""Git snapshot access for the impact report."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


class ImpactError(Exception):
    """A runtime failure while reading Git data or writing the report (exit code 1)."""


class ImpactUsageError(Exception):
    """Invalid root/package arguments for impact (exit code 2)."""


@dataclass
class DiffInfo:
    added_lines: dict[str, list[int]] = field(default_factory=dict)
    deleted_lines: dict[str, list[int]] = field(default_factory=dict)
    added_files: set[str] = field(default_factory=set)
    deleted_files: set[str] = field(default_factory=set)


def _run_git(repo_root: Path, args: list[str]) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", "-C", str(repo_root), *args],
            capture_output=True,
            check=False,
        )
    except OSError as error:
        raise ImpactError(f"cannot run git: {error}") from error


def resolve_repository(root: Path) -> tuple[Path, str, str]:
    """Return (repo_root, git-relative package path, package directory name)."""
    root_abs = root.expanduser().resolve(strict=False)
    probe = root_abs
    while not probe.is_dir():
        if probe.parent == probe:
            break
        probe = probe.parent
    proc = _run_git(probe, ["rev-parse", "--show-toplevel"])
    if proc.returncode != 0 or not proc.stdout.strip():
        raise ImpactUsageError(f"--root is not inside a Git repository: {root}")
    repo_root = Path(proc.stdout.decode("utf-8", "replace").strip()).resolve()
    try:
        relative = root_abs.relative_to(repo_root)
    except ValueError as error:
        raise ImpactUsageError(f"--root is not inside a Git repository: {root}") from error
    package_rel = relative.as_posix()
    if package_rel == ".":
        package_rel = ""
    package_name = root_abs.name if root_abs.name else repo_root.name
    return repo_root, package_rel, package_name


def resolve_commit(repo_root: Path, revision: str) -> str:
    proc = _run_git(repo_root, ["rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}"])
    if proc.returncode != 0 or not proc.stdout.strip():
        raise ImpactError(f"unknown revision: {revision}")
    return proc.stdout.decode("utf-8", "replace").strip()


def path_is_directory(repo_root: Path, commit: str, package_rel: str) -> bool:
    if not package_rel:
        return True
    proc = _run_git(repo_root, ["cat-file", "-t", f"{commit}:{package_rel}"])
    return proc.returncode == 0 and proc.stdout.decode("utf-8", "replace").strip() == "tree"


def ensure_package_in_revisions(repo_root: Path, package_rel: str, base: str, head: str) -> None:
    if path_is_directory(repo_root, base, package_rel) or path_is_directory(
        repo_root, head, package_rel
    ):
        return
    shown = package_rel or "."
    raise ImpactUsageError(f"package path is not a directory in either revision: {shown}")


def _relative_to_package(path: str, package_rel: str) -> str | None:
    if package_rel:
        prefix = f"{package_rel}/"
        if not path.startswith(prefix):
            return None
        return path[len(prefix) :]
    return path


def _is_indexed_python(relative: str) -> bool:
    if not relative.endswith(".py"):
        return False
    parts = relative.split("/")
    return not any(part.startswith(".") or part == "__pycache__" for part in parts)


def list_python_files(repo_root: Path, commit: str, package_rel: str) -> list[str]:
    args = ["ls-tree", "-r", "--name-only", "-z", commit]
    if package_rel:
        args.extend(["--", package_rel])
    proc = _run_git(repo_root, args)
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip()
        raise ImpactError(f"cannot list files at {commit}: {message}")
    paths = proc.stdout.decode("utf-8", "surrogateescape").split("\0")
    result = []
    for path in paths:
        if not path:
            continue
        relative = _relative_to_package(path, package_rel)
        if relative is not None and _is_indexed_python(relative):
            result.append(path)
    return sorted(result)


def read_snapshot(repo_root: Path, commit: str, package_rel: str) -> dict[str, bytes]:
    sources: dict[str, bytes] = {}
    for path in list_python_files(repo_root, commit, package_rel):
        proc = _run_git(repo_root, ["show", f"{commit}:{path}"])
        if proc.returncode != 0:
            message = proc.stderr.decode("utf-8", "replace").strip()
            raise ImpactError(f"cannot read {path} at {commit}: {message}")
        sources[path] = proc.stdout
    return sources


_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _parse_header_path(raw: str) -> str | None:
    path = raw.strip()
    if path == "/dev/null":
        return None
    if path.startswith('"') and path.endswith('"'):
        path = path[1:-1]
    return path


def diff_snapshots(repo_root: Path, base: str, head: str, package_rel: str) -> DiffInfo:
    args = [
        "-c",
        "core.quotePath=false",
        "diff",
        "--unified=0",
        "--no-color",
        "--no-ext-diff",
        "--no-renames",
        "--no-prefix",
        "--text",
        base,
        head,
    ]
    if package_rel:
        args.extend(["--", package_rel])
    proc = _run_git(repo_root, args)
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip()
        raise ImpactError(f"cannot read git diff: {message}")

    info = DiffInfo()
    lines = proc.stdout.decode("utf-8", "replace").splitlines()
    old_path: str | None = None
    new_path: str | None = None
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("diff --git "):
            old_path = None
            new_path = None
            index += 1
            continue
        if line.startswith("--- "):
            old_path = _parse_header_path(line[4:])
            index += 1
            continue
        if line.startswith("+++ "):
            new_path = _parse_header_path(line[4:])
            if old_path is None and new_path is not None:
                info.added_files.add(new_path)
            if new_path is None and old_path is not None:
                info.deleted_files.add(old_path)
            index += 1
            continue
        match = _HUNK_RE.match(line)
        if match is None:
            index += 1
            continue

        old_start = int(match.group(1))
        old_count = int(match.group(2) or "1")
        new_start = int(match.group(3))
        new_count = int(match.group(4) or "1")
        path = new_path if new_path is not None else old_path
        old_line = old_start
        new_line = new_start
        old_left = old_count
        new_left = new_count
        index += 1
        while index < len(lines) and (old_left > 0 or new_left > 0):
            body = lines[index]
            if body.startswith("\\"):
                index += 1
                continue
            if body.startswith("+") and new_left > 0:
                if path is not None:
                    info.added_lines.setdefault(path, []).append(new_line)
                new_line += 1
                new_left -= 1
            elif body.startswith("-") and old_left > 0:
                if path is not None:
                    info.deleted_lines.setdefault(path, []).append(old_line)
                old_line += 1
                old_left -= 1
            elif body.startswith(" ") and old_left > 0 and new_left > 0:
                old_line += 1
                new_line += 1
                old_left -= 1
                new_left -= 1
            else:
                break
            index += 1
    for numbers in info.added_lines.values():
        numbers.sort()
    for numbers in info.deleted_lines.values():
        numbers.sort()
    return info

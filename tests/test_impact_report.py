"""Tests for the impact report command (lab 2.1)."""

import json
import subprocess
from pathlib import Path

import pytest

from repo_map.impact import build_impact_report, write_html_report


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> tuple[Path, str, str]:
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "config", "user.name", "Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    tools = package / "tools.py"
    tools.write_text(
        "def helper():\n    return 1\n\n\ndef caller():\n    return helper()\n",
        encoding="utf-8",
    )
    git(tmp_path, "add", "pkg")
    git(tmp_path, "commit", "--quiet", "--no-gpg-sign", "-m", "base")
    base = git(tmp_path, "rev-parse", "HEAD")
    tools.write_text(
        "def helper():\n    return 2\n\n\ndef caller():\n    return helper()\n",
        encoding="utf-8",
    )
    git(tmp_path, "add", "pkg")
    git(tmp_path, "commit", "--quiet", "--no-gpg-sign", "-m", "head")
    head = git(tmp_path, "rev-parse", "HEAD")
    return package, base, head


def test_report_shape_and_determinism(repo: tuple[Path, str, str]) -> None:
    package, base, head = repo
    first = build_impact_report(package, base, head)
    assert first == build_impact_report(package, base, head)
    assert (first["schema_version"], first["base"], first["head"]) == (1, base, head)
    nodes = {node["qualified_name"]: node for node in first["nodes"]}
    assert nodes["pkg.tools.helper"]["change"] == "modified"
    assert nodes["pkg.tools.helper"]["snippet"] == {"line": 2, "text": "    return 2"}
    caller = nodes["pkg.tools.caller"]
    assert (caller["change"], caller["depth"], caller["revision"]) == ("context", 1, "head")
    assert first["edges"] == [{"from": caller["id"], "to": nodes["pkg.tools.helper"]["id"]}]


def test_html_is_offline_and_contains_details(repo: tuple[Path, str, str], tmp_path: Path) -> None:
    package, base, head = repo
    data = build_impact_report(package, base, head)
    target = tmp_path / "report.html"
    write_html_report(data, target)
    markup = target.read_text(encoding="utf-8")
    assert "<script src" not in markup and 'href="http' not in markup
    assert "<style>" in markup and "<script>" in markup
    assert "modified" in markup and "context" in markup
    assert "pkg.tools.helper" in markup
    assert "Snippet line: 2" in markup
    assert base in markup and head in markup


def test_cli_rejects_unknown_revision(
    repo: tuple[Path, str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    from repo_map.cli import main

    package, base, _ = repo
    code = main(["impact", "--root", str(package), "--base", base, "--head", "does-not-exist"])
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err


def test_empty_diff(repo: tuple[Path, str, str]) -> None:
    package, base, _ = repo
    data = build_impact_report(package, base, base)
    assert data == {
        "schema_version": 1,
        "base": base,
        "head": base,
        "nodes": [],
        "edges": [],
    }
    assert json.dumps(data)

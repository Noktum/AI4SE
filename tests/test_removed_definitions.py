"""Regression tests for removed definitions (lab 2.2)."""

import subprocess
from pathlib import Path

import pytest

from repo_map.impact import build_impact_report, write_html_report


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def removed_repo(tmp_path: Path) -> tuple[Path, str, str]:
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "config", "user.name", "Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    tools = package / "tools.py"
    tools.write_text(
        "def old_helper():\n"
        "    return 1\n"
        "\n"
        "\n"
        "def caller():\n"
        "    return old_helper()\n"
        "\n"
        "\n"
        "def stable():\n"
        "    return 2\n",
        encoding="utf-8",
    )
    git(tmp_path, "add", "pkg")
    git(tmp_path, "commit", "--quiet", "--no-gpg-sign", "-m", "base")
    base = git(tmp_path, "rev-parse", "HEAD")
    tools.write_text(
        "def caller():\n"
        "    return 0\n"
        "\n"
        "\n"
        "def stable():\n"
        "    return 2\n",
        encoding="utf-8",
    )
    git(tmp_path, "add", "pkg")
    git(tmp_path, "commit", "--quiet", "--no-gpg-sign", "-m", "head")
    head = git(tmp_path, "rev-parse", "HEAD")
    return package, base, head


def test_removed_definition_uses_base_graph_and_source(
    removed_repo: tuple[Path, str, str],
) -> None:
    package, base, head = removed_repo
    data = build_impact_report(package, base, head)
    nodes = {
        (node["qualified_name"], node["revision"]): node for node in data["nodes"]
    }
    removed = nodes[("pkg.tools.old_helper", "base")]
    assert (removed["change"], removed["depth"], removed["file"]) == (
        "removed",
        0,
        "pkg/tools.py",
    )
    assert removed["snippet"] == {"line": 1, "text": "def old_helper():"}
    caller = nodes[("pkg.tools.caller", "base")]
    assert (caller["change"], caller["depth"], caller["revision"]) == (
        "context",
        1,
        "base",
    )
    assert {"from": caller["id"], "to": removed["id"]} in data["edges"]
    # HEAD's modified caller remains a separate node and edge.
    head_caller = nodes[("pkg.tools.caller", "head")]
    assert (head_caller["change"], head_caller["depth"]) == ("modified", 0)


def test_removed_definition_shows_commit_in_html(
    removed_repo: tuple[Path, str, str], tmp_path: Path
) -> None:
    package, base, head = removed_repo
    data = build_impact_report(package, base, head)
    target = tmp_path / "impact.html"
    write_html_report(data, target)
    markup = target.read_text(encoding="utf-8")
    assert base in markup and head in markup
    assert "pkg.tools.old_helper" in markup
    assert "def old_helper():" in markup
    assert "Snippet line: 1" not in markup


def test_deleted_file_reports_module_even_if_it_starts_with_definition(
    tmp_path: Path,
) -> None:
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "config", "user.name", "Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "only.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    git(tmp_path, "add", "pkg")
    git(tmp_path, "commit", "--quiet", "--no-gpg-sign", "-m", "base")
    base = git(tmp_path, "rev-parse", "HEAD")
    (package / "only.py").unlink()
    git(tmp_path, "add", "-A", "pkg")
    git(tmp_path, "commit", "--quiet", "--no-gpg-sign", "-m", "head")
    head = git(tmp_path, "rev-parse", "HEAD")

    data = build_impact_report(package, base, head)
    modules = [
        node
        for node in data["nodes"]
        if node["qualified_name"] == "pkg.only" and node["change"] == "removed"
    ]
    assert len(modules) == 1
    assert modules[0]["revision"] == "base"
    assert modules[0]["depth"] == 0

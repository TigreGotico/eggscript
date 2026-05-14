"""CLI tests — subcommand exit codes and outputs."""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "example_scripts")


def run(*args, **kw):
    return subprocess.run(
        [sys.executable, "-m", "eggscript.cli", *args],
        cwd=ROOT, capture_output=True, text=True, **kw)


def test_version():
    r = run("version")
    assert r.returncode == 0
    assert "eggscript" in r.stdout
    assert "language spec" in r.stdout


def test_parse_dumps_ast():
    r = run("parse", os.path.join(EXAMPLES, "parrot.eggscript"))
    assert r.returncode == 0
    assert "skill_name = 'parrot'" in r.stdout
    assert "intent" in r.stdout.lower()
    assert "phrase:str" in r.stdout


def test_parse_error_returns_nonzero():
    bad = os.path.join(EXAMPLES, "_bad_for_test.eggscript")
    with open(bad, "w") as f:
        f.write("# x\n+ hi\n- {missing}\n")
    try:
        r = run("parse", bad)
        assert r.returncode == 2
        assert "no matching slot" in r.stderr
    finally:
        os.remove(bad)


def test_lint_clean_returns_zero():
    r = run("lint", "--no-info", os.path.join(EXAMPLES, "hello.eggscript"))
    assert r.returncode == 0


def test_lint_json_format_parseable():
    bad = os.path.join(EXAMPLES, "_bad_lint.eggscript")
    with open(bad, "w") as f:
        f.write("# silent\n+ ping\n")
    try:
        r = run("lint", "--format", "json", "--no-info", bad)
        # warnings-only → exit 1
        assert r.returncode == 1
        parsed = json.loads(r.stdout)
        assert any(d["code"] == "no-response" for d in parsed)
    finally:
        os.remove(bad)


def test_lint_werror_promotes_warnings():
    bad = os.path.join(EXAMPLES, "_bad_lint.eggscript")
    with open(bad, "w") as f:
        f.write("# silent\n+ ping\n")
    try:
        r = run("lint", "-Werror", "--no-info", bad)
        assert r.returncode == 2
    finally:
        os.remove(bad)


def test_compile_cli_target(tmp_path):
    r = run("compile", os.path.join(EXAMPLES, "hello.eggscript"),
            "-t", "cli", "-o", str(tmp_path))
    assert r.returncode == 0
    assert (tmp_path / "chatbot.py").exists()


def test_compile_ovos_target(tmp_path):
    r = run("compile", os.path.join(EXAMPLES, "hello.eggscript"),
            "-t", "ovos", "-o", str(tmp_path))
    assert r.returncode == 0
    assert (tmp_path / "__init__.py").exists()
    assert (tmp_path / "pyproject.toml").exists()
    assert (tmp_path / "tests").is_dir()


def test_unknown_subcommand_fails():
    r = run("notathing")
    assert r.returncode != 0

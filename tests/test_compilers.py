"""Compiler tests — generated code is syntactically valid and complete."""
import glob
import os
import py_compile
import sys

import pytest

from eggscript import CliCompiler, OVOSSkillCompiler

try:
    import tomllib
except ImportError:  # py<3.11
    import tomli as tomllib  # type: ignore


EXAMPLES = sorted(glob.glob(
    os.path.join(os.path.dirname(__file__), "..", "example_scripts", "*.eggscript")))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: os.path.basename(p))
def test_cli_compiler_produces_valid_python(path, tmp_path):
    c = CliCompiler()
    c.load_eggscript_file(path)
    c.export(str(tmp_path))
    py_compile.compile(str(tmp_path / "chatbot.py"), doraise=True)


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: os.path.basename(p))
def test_ovos_compiler_produces_valid_skill(path, tmp_path):
    c = OVOSSkillCompiler()
    c.load_eggscript_file(path)
    c.export(str(tmp_path))

    # generated python is syntactically valid
    py_compile.compile(str(tmp_path / "__init__.py"), doraise=True)
    test_files = [f for f in os.listdir(tmp_path / "tests") if f.startswith("test_")]
    assert test_files, f"no test file emitted for {path}"
    py_compile.compile(str(tmp_path / "tests" / test_files[0]), doraise=True)

    # pyproject.toml is valid TOML and has the OVOS plugin entry point
    with open(tmp_path / "pyproject.toml", "rb") as f:
        meta = tomllib.load(f)
    assert "build-system" in meta
    assert meta["project"]["name"].startswith("ovos-")
    ep = meta["project"]["entry-points"]["ovos.plugin.skill"]
    assert ep, "no plugin entry point registered"

    # dialog/vocab folders exist and are non-empty
    lang = c.lang
    assert (tmp_path / "dialog" / lang).is_dir()
    assert (tmp_path / "vocab" / lang).is_dir()
    assert any((tmp_path / "vocab" / lang).iterdir()), "no intent files emitted"


def test_generated_test_has_at_least_one_test_method(tmp_path):
    """Every script with at least one + utterance produces at least one test."""
    here = os.path.dirname(__file__)
    src = os.path.join(here, "..", "example_scripts", "hello.eggscript")
    c = OVOSSkillCompiler()
    c.load_eggscript_file(src)
    c.export(str(tmp_path))
    test_file = next((tmp_path / "tests").glob("test_*.py"))
    content = test_file.read_text()
    assert "def test_" in content
    assert "End2EndTest" in content
    assert "recognizer_loop:utterance" in content


def test_layer_intent_emits_skip_decorator(tmp_path):
    """Layer >1 intents should be @unittest.skip in the generated tests."""
    src = os.path.join(os.path.dirname(__file__), "..",
                       "example_scripts", "joke.eggscript")
    c = OVOSSkillCompiler()
    c.load_eggscript_file(src)
    c.export(str(tmp_path))
    test_file = next((tmp_path / "tests").glob("test_*.py"))
    content = test_file.read_text()
    assert "@unittest.skip" in content
    assert "layer-2" in content


def test_typed_slot_materialized_with_concrete_value(tmp_path):
    """A {n:int} slot should appear as `42` (not `{n}`) in the test utterance."""
    src = os.path.join(os.path.dirname(__file__), "..",
                       "example_scripts", "math.eggscript")
    c = OVOSSkillCompiler()
    c.load_eggscript_file(src)
    c.export(str(tmp_path))
    test_file = next((tmp_path / "tests").glob("test_*.py"))
    content = test_file.read_text()
    # `add {a:int} and {b:int}` becomes `add 42 and 42`
    assert "add 42 and 42" in content

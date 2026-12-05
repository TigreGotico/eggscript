"""End-to-end test: compile an eggscript → load the generated OVOS skill
into MiniCroft → send an utterance → assert the skill speaks.

This exercises the full chain: parser, compiler, generated `__init__.py`,
OVOS skill loader, pipeline plugin, dialog renderer. If this passes, the
compiled skill works inside a real OVOS host.

We skip the pip-install step by using MiniCroft's ``extra_skills=`` hook,
which accepts a {skill_id: SkillClass} mapping. The compiled skill module
is loaded directly from the temp directory via importlib.
"""
from __future__ import annotations

import importlib.util
import os
import sys

import pytest

from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovoscope import End2EndTest, MiniCroft, get_minicroft

from eggscript import OVOSSkillCompiler


HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "example_scripts")


def _load_compiled_skill_class(skill_dir: str, skill_import: str, skill_class: str):
    """Import the compiled skill module from disk and return its class.

    The generated package has ``package-dir = {skill_import: ""}`` so the
    skill_dir IS the package — we just need to point importlib at its
    ``__init__.py``.
    """
    init_py = os.path.join(skill_dir, "__init__.py")
    spec = importlib.util.spec_from_file_location(
        skill_import, init_py, submodule_search_locations=[skill_dir])
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not import compiled skill at {init_py}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[skill_import] = module
    spec.loader.exec_module(module)
    return getattr(module, skill_class)


def _materialize_skill(tmp_path, script: str):
    """Compile <script> into tmp_path and return (skill_id, skill_class)."""
    src = os.path.join(EXAMPLES, script)
    c = OVOSSkillCompiler()
    c.load_eggscript_file(src)
    c.export(str(tmp_path))
    cls = _load_compiled_skill_class(str(tmp_path), c.skill_import, c.skill_class)
    return c.skill_id, cls


@pytest.fixture(scope="module")
def hello_skill(tmp_path_factory):
    """Compile hello.eggscript once, share the class across tests."""
    tmp = tmp_path_factory.mktemp("hello_skill")
    return _materialize_skill(tmp, "hello.eggscript")


@pytest.fixture(scope="module")
def minicroft_hello(hello_skill):
    skill_id, skill_cls = hello_skill
    croft = get_minicroft(
        skill_ids=[],
        extra_skills={skill_id: skill_cls},
        enable_skill_api=False,
        max_wait=30,
    )
    yield croft
    try:
        croft.stop()
    except Exception:
        pass


def test_compiled_skill_loads_into_minicroft(minicroft_hello, hello_skill):
    """MiniCroft accepted the generated skill class and registered it."""
    skill_id, _ = hello_skill
    # ovoscope tracks loaded skills under .plugin_skills
    assert skill_id in minicroft_hello.plugin_skills, (
        f"skill {skill_id!r} not loaded; loaded: "
        f"{list(minicroft_hello.plugin_skills)}")


def _build_e2e(skill_id, intent_handler, utterance_text, *, session_id, minicroft):
    """Construct a baseline End2EndTest expecting the standard 4-message sequence."""
    session = Session(session_id)
    utterance = Message(
        "recognizer_loop:utterance",
        {"utterances": [utterance_text], "lang": "en-US"},
        {"session": session.serialize(), "source": "A", "destination": "B"},
    )
    return utterance, End2EndTest(
        skill_ids=[],
        source_message=utterance,
        expected_messages=[
            utterance,
            Message(f"{skill_id}.activate", data={},
                    context={"skill_id": skill_id}),
            Message("ovos.intent.matched", data={}, context={"skill_id": skill_id}),
            Message("ovos.intent.handler.start", data={}, context={"skill_id": skill_id}),
            Message(f"{skill_id}:{intent_handler}",
                    data={}, context={"skill_id": skill_id}),
            Message("ovos.utterance.speak", data={}, context={"skill_id": skill_id}),
            Message("ovos.utterance.handled", data={},
                    context={"skill_id": skill_id}),
        ],
        ignore_messages=[
            "ovos.skills.settings_changed",
            "mycroft.skill.handler.start",
            "mycroft.skill.handler.complete",
            "enclosure.active_skill",
            "recognizer_loop:audio_output_start",
            "ovos.intent.handler.complete",
        ],
        minicroft=minicroft,
        managed=True,
        test_msg_data=False,
        test_msg_context=False,
        test_routing=False,
        test_message_number=False,
        test_active_skills=False,
        test_final_session=False,
    )


def test_hello_utterance_triggers_speak(minicroft_hello, hello_skill):
    """Send 'hello world' to MiniCroft and assert the skill speaks."""
    skill_id, _ = hello_skill
    _, test = _build_e2e(skill_id, "hello_world", "hello world",
                         session_id="test-hello", minicroft=minicroft_hello)
    test.execute(timeout=15)


def test_parrot_slot_capture_e2e(tmp_path_factory):
    """End-to-end slot capture: 'say banana' → speak with phrase=banana."""
    tmp = tmp_path_factory.mktemp("parrot_skill")
    skill_id, skill_cls = _materialize_skill(tmp, "parrot.eggscript")
    croft = get_minicroft(
        skill_ids=[],
        extra_skills={skill_id: skill_cls},
        enable_skill_api=False,
        max_wait=30,
    )
    try:
        _, test = _build_e2e(skill_id, "repeat", "say banana",
                             session_id="test-parrot", minicroft=croft)
        messages = test.execute(timeout=15)
        # additionally inspect: at least one speak with utterance containing 'banana'
        speaks = [m for m in messages
                  if m.msg_type == "ovos.utterance.speak"
                  and m.context.get("skill_id") == skill_id]
        assert speaks, "no speak emitted from parrot skill"
        spoken = " ".join(m.data.get("utterance", "") for m in speaks).lower()
        assert "banana" in spoken, (
            f"slot 'banana' not interpolated into speak; got: {spoken!r}")
    finally:
        try:
            croft.stop()
        except Exception:
            pass

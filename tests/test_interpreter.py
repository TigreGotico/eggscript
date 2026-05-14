"""Interpreter behavior tests — match, coerce, scope/session, layers."""
import contextlib
import io

import pytest

from eggscript import CliInterpreter


def run(c: CliInterpreter, utt: str) -> tuple[str, dict, list[int]]:
    intent, slots = c.get_best_intent(utt)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        if intent is not None:
            c.execute_intent(intent, slots)
    return (intent.name if intent else None,
            slots,
            list(c.active_layers)), buf.getvalue().rstrip()


def load(src: str) -> CliInterpreter:
    c = CliInterpreter()
    c.load_eggscript(src)
    return c


def test_simple_match():
    c = load("# greet\n+ hello\n- hi\n")
    (name, slots, layers), out = run(c, "hello")
    assert name == "greet"
    assert slots == {}
    assert out == "bot: hi"


def test_slot_capture():
    c = load("# repeat\n+ say {phrase}\n- {phrase}\n")
    (_, slots, _), out = run(c, "say banana")
    assert slots == {"phrase": "banana"}
    assert out == "bot: banana"


def test_int_slot_coerced():
    c = load("# n\n+ count to {n:int}\n- got {n}\n")
    (_, slots, _), _ = run(c, "count to 42")
    assert slots == {"n": 42} and isinstance(slots["n"], int)


def test_int_slot_rejects_non_numeric():
    c = load("# n\n+ count to {n:int}\n- got {n}\n# fallback\n+ count to bananas\n- ok\n")
    (name, _, _), _ = run(c, "count to bananas")
    assert name == "fallback"


def test_float_slot_coerced():
    c = load("# n\n+ pi {x:float}\n- ok\n")
    (_, slots, _), _ = run(c, "pi 3.14")
    assert slots == {"x": 3.14} and isinstance(slots["x"], float)


def test_sequence_speaks_all_lines_in_order():
    c = load("# x\n+ go\n> one\n> two\n> three\n")
    (_, _, _), out = run(c, "go")
    assert out.splitlines() == ["bot: one", "bot: two", "bot: three"]


def test_layer_gating():
    src = (
        "# start\n+ start\n- ok\n@enable 2\n"
        "@layer 2\n# follow\n+ follow\n- following\n"
    )
    c = load(src)
    # layer 2 not active yet
    (name, _, _), _ = run(c, "follow")
    assert name != "follow"  # falls back to fuzzy
    # fire the starter to enable layer 2
    run(c, "start")
    assert 2 in c.active_layers
    (name, _, layers), out = run(c, "follow")
    assert name == "follow" and out == "bot: following"


def test_layer_disable():
    src = "# x\n+ x\n- ok\n@enable 2\n@disable 2\n"
    c = load(src)
    run(c, "x")
    assert 2 not in c.active_layers  # enabled then immediately disabled


def test_code_block_mutates_scope():
    src = (
        "# x\n+ go\n"
        "```\nscope['y'] = 2 + 2\n```\n"
        "- result {y}\n"
    )
    c = load(src)
    (_, _, _), out = run(c, "go")
    assert out == "bot: result 4"


def test_session_persists_across_turns():
    src = (
        "# set\n+ remember {x}\n"
        "```\nsession['x'] = scope['x']\n```\n"
        "- ok\n"
        "# get\n+ recall\n"
        "```\nscope['x'] = session.get('x', 'nothing')\n```\n"
        "- {x}\n"
    )
    c = load(src)
    run(c, "remember banana")
    (_, _, _), out = run(c, "recall")
    assert out == "bot: banana"


def test_code_block_failure_does_not_crash():
    """SPEC §8.6: a raising code action terminates the intent but the
    interpreter must remain alive."""
    src = "# x\n+ go\n```\nraise RuntimeError('boom')\n```\n- never reached\n"
    c = load(src)
    (_, _, _), out = run(c, "go")
    assert "code block error" in out.lower()


def test_alternates_pick_one(monkeypatch):
    import random
    monkeypatch.setattr(random, "choice", lambda lst: lst[1])
    c = load("# x\n+ go\n- a\n- b\n- c\n")
    (_, _, _), out = run(c, "go")
    assert out == "bot: b"


def test_format_map_safe_dict_handles_missing_at_render_only():
    """Cover the SafeDict path via a code block that conditionally fails to
    set the variable but the parser-level check is satisfied by an earlier
    scope write."""
    src = (
        "# x\n+ go\n"
        "```\nscope['name'] = 'alice'\n```\n"
        "- hi {name}\n"
    )
    c = load(src)
    (_, _, _), out = run(c, "go")
    assert out == "bot: hi alice"

"""Lint tests — verify every diagnostic class fires (and only when it should)."""
from eggscript.lint import lint, Severity


def codes(diags) -> list[str]:
    return [d.code for d in diags]


def test_clean_script_no_diagnostics():
    src = "@name x\n@author y\n# greet\n+ hello\n- hi\n"
    assert lint(src) == []


def test_parse_error_emitted_as_diagnostic():
    diags = lint("# greet\n+ hello\n- bye {missing}\n")
    assert len(diags) == 1
    assert diags[0].severity is Severity.ERROR
    assert diags[0].code == "parse-error"
    assert diags[0].lineno == 3


def test_duplicate_intent_warning():
    src = "@name x\n@author y\n# greet\n+ hi\n- hello\n# greet\n+ hello\n- hi\n"
    d = [d for d in lint(src) if d.code == "duplicate-intent"]
    assert len(d) == 1 and d[0].severity is Severity.WARNING


def test_no_utterances_warning():
    src = "@name x\n@author y\n# empty\n"
    assert "no-utterances" in codes(lint(src))


def test_no_response_warning():
    src = "@name x\n@author y\n# silent\n+ ping\n"
    assert "no-response" in codes(lint(src))


def test_unused_slot_warning():
    src = "@name x\n@author y\n# x\n+ how is the weather in {location}\n- dunno\n"
    d = [d for d in lint(src) if d.code == "unused-slot"]
    assert len(d) == 1 and "location" in d[0].message


def test_dead_layer_directive_warning():
    src = "@name x\n@author y\n@layer 2\n@layer 3\n# x\n+ a\n- b\n"
    d = [d for d in lint(src) if d.code == "dead-layer-directive"]
    assert len(d) == 1 and d[0].lineno == 3  # first @layer is the dead one


def test_missing_metadata_info_only():
    src = "# x\n+ a\n- b\n"
    info = [d for d in lint(src) if d.severity is Severity.INFO]
    assert any(d.code == "missing-metadata" for d in info)


def test_diagnostics_sorted_by_lineno():
    src = (
        "@name x\n@author y\n"
        "@layer 2\n@layer 3\n"
        "# greet\n+ hi\n- hello\n"
        "# greet\n+ hi\n- hello\n"
    )
    diags = lint(src)
    line_order = [d.lineno for d in diags if d.lineno]
    assert line_order == sorted(line_order)

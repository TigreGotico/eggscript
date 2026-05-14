"""Parser tests — happy path + every error class in SPEC §11."""
import pytest

from eggscript.parse import EggParser, EggScriptError


def parse(src: str) -> EggParser:
    p = EggParser()
    p.load_eggscript(src)
    return p


# ---- happy path ----------------------------------------------------------


def test_metadata_directives():
    p = parse("@name hi\n@author me\n@email a@b.c\n@version 1.0\n@lang pt-pt\n")
    assert p.skill_name == "hi"
    assert p.skill_author == "me"
    assert p.author_email == "a@b.c"
    assert p.skill_version == "1.0"
    assert p.lang == "pt-pt"


def test_metadata_value_can_contain_keyword_text():
    """Regression: old parser used l.split('@name ')[-1] which broke values
    containing '@name'. Now uses split(None, 1)."""
    p = parse("@name skill @name in name\n")
    assert p.skill_name == "skill @name in name"


def test_minimal_intent():
    p = parse("# greet\n+ hello\n- hi\n")
    assert list(p.intents) == ["greet"]
    i = p.intents["greet"]
    assert i.layer == 1
    assert i.utterances == ["hello"]
    assert i.actions == [("speak", ["hi"])]


def test_alternates_collapse_into_one_speak():
    p = parse("# x\n+ a\n- one\n- two\n- three\n")
    assert p.intents["x"].actions == [("speak", ["one", "two", "three"])]


def test_sequence_collapses_into_one_sequence():
    p = parse("# x\n+ a\n> 1\n> 2\n> 3\n")
    assert p.intents["x"].actions == [("sequence", ["1", "2", "3"])]


def test_alternates_and_sequence_in_one_intent():
    p = parse("# x\n+ a\n- pick one\n- or this\n> then this\n> and this\n")
    actions = p.intents["x"].actions
    assert actions == [
        ("speak", ["pick one", "or this"]),
        ("sequence", ["then this", "and this"]),
    ]


def test_layer_directive_applies_to_next_intent_only():
    src = "@layer 2\n# a\n+ x\n- y\n# b\n+ z\n- w\n"
    p = parse(src)
    assert p.intents["a"].layer == 2
    assert p.intents["b"].layer == 1


def test_enable_disable_layer_actions():
    src = "# a\n+ x\n- y\n@enable 2\n@disable 3\n"
    p = parse(src)
    actions = p.intents["a"].actions
    assert ("enable_layer", 2) in actions
    assert ("disable_layer", 3) in actions


def test_slot_types_and_optional():
    p = parse("# x\n+ {a:int} {b:float} {c:str?} {d}\n- {a} {b} {c} {d}\n")
    slots = {s.name: s for s in p.intents["x"].slots}
    assert slots["a"].type == "int" and not slots["a"].optional
    assert slots["b"].type == "float" and not slots["b"].optional
    assert slots["c"].type == "str" and slots["c"].optional
    assert slots["d"].type == "str" and not slots["d"].optional


def test_utterance_template_normalized():
    """Type/optional annotations are stripped from the stored template."""
    p = parse("# x\n+ count to {n:int?}\n- ok {n}\n")
    assert p.intents["x"].utterances == ["count to {n}"]


def test_code_block_captured_verbatim():
    src = '# x\n+ hi\n```\nscope["y"] = 1\nprint("hi")\n```\n- {y}\n'
    p = parse(src)
    body = next(payload for kind, payload in p.intents["x"].actions
                if kind == "code")
    assert 'scope["y"] = 1' in body
    assert 'print("hi")' in body


def test_scope_assignment_satisfies_static_check():
    """A reference to a name written via scope[...] in a prior code block is OK."""
    src = '# x\n+ hi\n```\nscope["y"] = 1\n```\n- {y}\n'
    parse(src)  # must not raise


def test_comments_and_blanks_ignored():
    src = "// comment\n\n  // indented comment\n# x\n\n+ a\n- b\n"
    p = parse(src)
    assert "x" in p.intents


def test_indentation_not_significant():
    src = "    # x\n        + a\n            - b\n"
    p = parse(src)
    assert p.intents["x"].utterances == ["a"]
    assert p.intents["x"].actions == [("speak", ["b"])]


# ---- error classes (SPEC §11) -------------------------------------------


def test_unknown_directive():
    with pytest.raises(EggScriptError, match="unknown directive"):
        parse("@nope foo\n")


def test_layer_directive_needs_int():
    with pytest.raises(EggScriptError, match="integer argument"):
        parse("@layer foo\n# x\n+ a\n- b\n")


def test_enable_outside_intent():
    with pytest.raises(EggScriptError, match="outside any intent"):
        parse("@enable 2\n")


def test_intent_header_empty_name():
    with pytest.raises(EggScriptError, match="missing a name"):
        parse("#\n+ a\n- b\n")


def test_utterance_before_intent():
    with pytest.raises(EggScriptError, match="before any intent"):
        parse("+ stray\n")


def test_dialog_before_intent():
    with pytest.raises(EggScriptError, match="before any intent"):
        parse("- stray\n")


def test_unterminated_code_block():
    with pytest.raises(EggScriptError, match="unterminated"):
        parse("# x\n+ a\n```\nstuff\n")


def test_reserved_slot_name():
    with pytest.raises(EggScriptError, match="reserved"):
        parse("# x\n+ hi {scope}\n- {scope}\n")


def test_slot_redeclared_different_type():
    with pytest.raises(EggScriptError, match="different type"):
        parse("# x\n+ a {n:int}\n+ b {n:float}\n- {n}\n")


def test_undeclared_slot_reference_in_dialog():
    with pytest.raises(EggScriptError, match="no matching slot"):
        parse("# x\n+ hi\n- bye {missing}\n")


def test_unrecognized_line():
    with pytest.raises(EggScriptError, match="unrecognized"):
        parse("# x\n+ a\n%bad line\n- b\n")

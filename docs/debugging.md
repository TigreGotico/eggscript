# Debugging

When something isn't behaving, work down this list in order.

## 1. Lint first

```bash
eggscript-lint --no-info myskill.eggscript
```

Catches: duplicate intent names, intents with no utterances, intents with
no response, unused slots, overwritten `@layer` directives, every parse
error. **Lint cleanly before debugging behavior.**

## 2. Use the parser with `debug=True`

```python
from eggscript import EggParser
p = EggParser(debug=True)
p.load_eggscript_file("myskill.eggscript")
```

Prints every parsed intent: name, layer, slots (name/type/optional),
utterances, action list. If an action you expected isn't in the list, the
parser didn't see the line — check for a stray sigil or unclosed code block.

## 3. Run the interpreter on it

```python
from eggscript import CliInterpreter
c = CliInterpreter()
c.load_eggscript_file("myskill.eggscript")
c.run()
```

This is your fastest feedback loop. The interpreter uses the same matcher
and action engine as the compiled skill; if it works here, the compiled
skill should work too. **Reach for the interpreter before you reach for an
OVOS install.**

## 4. The utterance doesn't match anything

In order of likelihood:

- **The intent's layer isn't active.** Check `c.active_layers`. Layer 1 is
  always active; higher layers only fire after an `@enable N` action.
- **A typed slot is rejecting the input.** `{n:int}` matches only digits.
  `add seven and eight` does not match `add {a:int} and {b:int}`. Drop the
  type annotation, or write a separate word-form intent.
- **Whitespace.** Templates match the entire input (anchored). `"  hello"`
  with leading spaces won't match `hello` — strip before passing.
- **Capitalization.** Matching is case-insensitive. If this still seems off,
  inspect the generated regex by reading the relevant section of
  `eggscript/interpreters/cli.py`.

## 5. The wrong intent fires

A slot pattern (`.+?`) is permissive. `say count to 5` will match both
`# parrot` (`say {phrase}`) and `# count to 5`. Intent iteration order
follows **source order** in the script — earlier intents win ties. Reorder,
or tighten the patterns.

## 6. A `{name}` reference triggers a parse error

> `line 17: '{result}' has no matching slot or 'scope' assignment in intent 'add'`

The reference must either appear as `{name}` in a `+` line of the same
intent, OR be assigned via `scope["name"] = ...` in a code block that
appears **earlier** in the same intent. A code block after the `-` line
cannot satisfy a reference in that line. Move the code block above the
`-` line.

## 7. A code block doesn't seem to mutate `scope`

Only **subscript assignments** are visible — `scope["x"] = 1`, not `x = 1`.
The latter is a local Python variable inside the block; it disappears when
the block ends. Same for `session`.

## 8. `session` state is "leaking" between sessions

In the reference interpreter `session` is a single dict on the interpreter
instance — it lives for the entire process. In a compiled OVOS skill,
`session` is wired to `self.session_data` and is per-OVOS-session as the
host provides it. Two interpreter loops sharing state is expected; for
per-conversation isolation, instantiate a new `CliInterpreter` per
conversation.

## 9. The compiled skill differs from the interpreter

A few known places where the runtimes diverge:

- **Matching.** The interpreter uses regex+fuzzy fallback (see
  `interpreters/cli.py`). A compiled OVOS skill uses the OVOS NLU
  pipeline (Adapt / Padatious / etc.) on the generated `.intent` files,
  which is fuzzier and accepts more variants — but doesn't do typed-slot
  coercion. Number slots in OVOS skills come out as strings; the
  generated `__init__.py` coerces them in a try/except, falling back to 0.
- **Random alternates.** Same `random.choice` mechanism in both, but the
  seed isn't shared.
- **Code blocks.** Identical execution, both use `exec()` with `scope` and
  `session` injected.

If interpreter and skill disagree, generate ovoscope tests and run them
to pin down which side is wrong:

```bash
cd ovos-skill-mything
pip install -e '.[test]'
pytest tests/ -x -v
```

## 10. Where to look in the code

| Symptom                           | File                                         |
|-----------------------------------|----------------------------------------------|
| Parse error                       | `eggscript/parse.py`                         |
| Static reference check            | `eggscript/parse.py`, `_check_refs`          |
| Matching / coercion               | `eggscript/interpreters/cli.py`              |
| Lint rules                        | `eggscript/lint.py`                          |
| Generated OVOS skill code         | `eggscript/compilers/skills.py`              |
| Generated ovoscope tests          | `eggscript/compilers/skills.py`, `_one_test` |
| Generated standalone chatbot      | `eggscript/compilers/cli.py`                 |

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
parser did not see the line. Check for a stray sigil or an unclosed code block.

## 3. Run the interpreter on it

```python
from eggscript import CliInterpreter
c = CliInterpreter()
c.load_eggscript_file("myskill.eggscript")
c.run()
```

This is the fastest feedback loop. The interpreter uses the same matcher
and action engine as the compiled skill. If it works here, the compiled
skill should also work. Use the interpreter before you install on OVOS.

## 4. The utterance doesn't match anything

In order of likelihood:

- **The intent's layer is not active.** Check `c.active_layers`. Layer 1 is
  always active. Higher layers fire only after an `@enable N` action.
- **A typed slot rejects the input.** `{n:int}` matches only digits.
  `add seven and eight` does not match `add {a:int} and {b:int}`. Drop the
  type annotation, or write a separate word-form intent.
- **Whitespace.** Templates match the entire input (anchored). `"  hello"`
  with leading spaces does not match `hello`. Strip the input before you pass it.
- **Capitalization.** Matching is case-insensitive. If this still seems off,
  inspect the generated regex by reading the relevant section of
  `eggscript/interpreters/cli.py`.

## 5. The wrong intent fires

A slot pattern (`.+?`) is permissive. `say count to 5` will match both
`# parrot` (`say {phrase}`) and `# count to 5`. Intent iteration order
follows source order in the script, so earlier intents win ties. Reorder
the intents, or tighten the patterns.

## 6. A `{name}` reference triggers a parse error

> `line 17: '{result}' has no matching slot or 'scope' assignment in intent 'add'`

The reference must either appear as `{name}` in a `+` line of the same
intent, OR be assigned via `scope["name"] = ...` in a code block that
appears **earlier** in the same intent. A code block after the `-` line
cannot satisfy a reference in that line. Move the code block above the
`-` line.

## 7. A code block doesn't seem to mutate `scope`

Only **subscript assignments** are visible: `scope["x"] = 1`, not `x = 1`.
The latter is a local Python variable inside the block. It disappears when
the block ends. The same rule applies to `session`.

## 8. `session` state is "leaking" between sessions

In the reference interpreter, `session` is a single dict on the interpreter
instance, and it lives for the entire process. In a compiled OVOS skill,
`session` is wired to `self.session_data` and is per-OVOS-session, as the
host provides it. Two interpreter loops that share state behave this way
by design. For per-conversation isolation, create a new `CliInterpreter`
for each conversation.

## 9. The compiled skill differs from the interpreter

A few known places where the runtimes diverge:

- **Matching.** The interpreter uses regex+fuzzy fallback (see
  `interpreters/cli.py`). A compiled OVOS skill uses the OVOS NLU
  pipeline (Adapt / Padatious / etc.) on the generated `.intent` files.
  This pipeline is fuzzier and accepts more variants, but it does not do
  typed-slot coercion. Number slots in OVOS skills come out as strings.
  The generated `__init__.py` coerces them in a try/except, and falls
  back to 0 on failure.
- **Random alternates.** Both use the same `random.choice` mechanism, but
  they do not share a seed.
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

---
[← Cookbook](cookbook.md) · [Home](../README.md) · [Comparison →](comparison.md)

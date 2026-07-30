# Tutorial: from zero to an OVOS skill in 10 minutes

This walks through writing a small "greeter" skill end-to-end. You will:

1. Write a `.eggscript` file.
2. Run it in the terminal to debug interactively.
3. Compile it into a real OVOS skill package with tests.

## 1. Install

```bash
pip install -e .
```

This installs the `eggscript-lint` CLI and the `eggscript` Python package.

## 2. Your first script

Create `greet.eggscript`:

```eggscript
@name greet
@author you

# greet
+ hello
+ hi there
- hello there
- hi friend
```

Five lines, plus metadata. `#` declares an intent named `greet`. The two
`+` lines are training utterances, phrases that match this intent. The two
`-` lines are alternate responses. The bot picks one at random.

## 3. Run it

```python
from eggscript import CliInterpreter
c = CliInterpreter()
c.load_eggscript_file("greet.eggscript")
c.run()
```

```
input: hello
bot: hi friend
input: hi there
bot: hello there
```

Press `Ctrl-D` to exit.

## 4. Add a slot

Slots capture parts of the user's utterance. Edit the script:

```eggscript
# greet by name
+ hello my name is {name}
+ i am {name}
- nice to meet you {name}
```

`{name}` in a `+` line declares a slot. In a `-` line, it interpolates the
captured value. Re-run and try `hello my name is alice`. The bot replies
`nice to meet you alice`.

## 5. Add a typed slot

For numbers, declare the type so the value is coerced and non-numbers don't
match:

```eggscript
# add
+ add {a:int} and {b:int}
```
scope["result"] = scope["a"] + scope["b"]
```
- {a} plus {b} is {result}
```

The triple-backtick block is Python. It sees two dicts:

- `scope`: fresh per turn, prefilled with slot values. Mutate it to add
  variables visible to later `-` / `>` lines.
- `session`: persistent across turns. Use it to remember things between
  intents.

## 6. Multi-turn conversation with layers

Layer 1 is always active. Higher layers gate intents behind earlier ones:

```eggscript
# start
+ start the game
- ok, ask me anything
@enable 2

@layer 2
# question
+ what is {thing}
- {thing} is great
@disable 2
```

After `start the game`, layer 2 becomes active, so `what is X` matches. The
`@disable 2` action turns it off again, so the same utterance won't match
outside the conversation.

## 7. Lint it

```bash
eggscript-lint greet.eggscript
```

The linter catches duplicate intents, unused slots, intents with no response,
and every parse-time error from the language spec.

## 8. Compile to an OVOS skill

```python
from eggscript import OVOSSkillCompiler
c = OVOSSkillCompiler()
c.load_eggscript_file("greet.eggscript")
c.export("ovos-skill-greet/")
```

You now have:

```
ovos-skill-greet/
  __init__.py            ← OVOSSkill subclass with @layer_intent handlers
  pyproject.toml         ← PEP 621 packaging, OVOS plugin entry point
  LICENSE
  dialog/en-us/*.dialog  ← one file per response
  vocab/en-us/*.intent   ← one file per intent
  tests/
    __init__.py
    test_skill_greet.py  ← ovoscope end-to-end tests, one per `+` utterance
```

Install and try it locally:

```bash
cd ovos-skill-greet
pip install -e '.[test]'
pytest tests/
```

## 9. What to read next

- [language-reference.md](language-reference.md): every sigil, directive,
  and slot form in one page.
- [cookbook.md](cookbook.md): patterns for slots, layers, session state,
  Python interop, and OVOS-specific situations.
- [debugging.md](debugging.md): what to do when an utterance does not match.
- [transcripts/](transcripts/): actual interpreter output for every script
  in `example_scripts/`.

---
[Home](../README.md) · [Language reference →](language-reference.md)

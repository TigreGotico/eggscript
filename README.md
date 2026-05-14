# Eggscript

> A tiny markup language that compiles to an OVOS skill.

```eggscript
@name greet

# greet
+ hello
+ hi
- hello there
- hi friend

# greet by name
+ hello my name is {name}
+ i am {name}
- nice to meet you {name}
```

That's a full skill. Compile it:

```python
from eggscript import OVOSSkillCompiler
c = OVOSSkillCompiler()
c.load_eggscript_file("greet.eggscript")
c.export("ovos-skill-greet/")
```

You get a PEP 621 Python package with intent files, dialog files, and
auto-generated [ovoscope](https://github.com/OpenVoiceOS/ovoscope)
end-to-end tests — one per training utterance.

Or run it directly in the terminal:

```python
from eggscript import CliInterpreter
c = CliInterpreter()
c.load_eggscript_file("greet.eggscript")
c.run()
```

> **Status:** v0.2, experimental. Syntax is settled but the package isn't
> on PyPI yet. Install with `pip install -e .`.

## Documentation

| Doc                                                       | What it covers                                  |
|-----------------------------------------------------------|-------------------------------------------------|
| [docs/index.md](docs/index.md)                            | Documentation hub                               |
| [docs/tutorial.md](docs/tutorial.md)                      | Zero to a compiled OVOS skill in 10 minutes     |
| [docs/language-reference.md](docs/language-reference.md)  | All sigils, directives, slot forms              |
| [docs/cookbook.md](docs/cookbook.md)                      | Patterns: slots, layers, session, code blocks   |
| [docs/debugging.md](docs/debugging.md)                    | What to do when your script misbehaves          |
| [docs/comparison.md](docs/comparison.md)                  | When to use Eggscript vs. write a skill by hand |
| [docs/transcripts/](docs/transcripts/)                    | Captured interpreter output for every example   |
| [docs/spec/language.md](docs/spec/language.md)            | Normative language spec (v0.2)                  |
| [docs/spec/ide.md](docs/spec/ide.md)                      | Normative IDE spec                              |
| [docs/spec/visual-editor.md](docs/spec/visual-editor.md)  | Normative Blockly-style editor spec             |

## What's in the box

```
eggscript/
  parse.py                v0.2 parser → AST + static reference checking
  lint.py                 static analyzer with CLI
  interpreters/cli.py     run a script in the terminal
  compilers/cli.py        emit a standalone Python chatbot
  compilers/skills.py     emit an OVOS skill + pyproject.toml + ovoscope tests
example_scripts/          11 .eggscript files covering every language feature
docs/                     tutorial, cookbook, debugging, spec
```

## Examples

`example_scripts/` has 11 ports, every one running end-to-end:

| File                    | Demonstrates                                              |
|-------------------------|-----------------------------------------------------------|
| `hello.eggscript`       | the minimum viable script                                 |
| `dialogs.eggscript`     | alternates, sequences, typed slots                        |
| `layers.eggscript`      | layer gating with `@enable` / `@disable`                  |
| `time.eggscript`        | Python code block (`datetime`) + slot interpolation        |
| `coin_flip.eggscript`   | `random.choice` to a scope variable                       |
| `parrot.eggscript`      | capturing and echoing a slot                              |
| `joke.eggscript`        | multi-turn with two follow-up intents in layer 2          |
| `math.eggscript`        | typed int/float slots, arithmetic, divide-by-zero branch  |
| `guessing_game.eggscript` | session state across turns + layer toggle                |
| `shopping_list.eggscript` | session list mutated across turns                       |
| `greet_with_name.eggscript` | remembering a name in `session` and recalling it      |

See [`docs/transcripts/`](docs/transcripts/) for an actual interpreter
session against each one.

## Linter

```bash
pip install -e .
eggscript-lint example_scripts/*.eggscript
eggscript-lint -Werror --no-info myskill.eggscript     # CI-friendly
python -m eggscript.lint --format json myskill.eggscript   # without installing
```

Exit codes: `0` clean · `1` warnings · `2` errors (or `-Werror` + warnings) ·
`3` bad usage.

## v0.1 → v0.2 changes (breaking, pre-release)

- `##` / `###` for layers → `@layer N`.
- `++` / `--` for layer enable/disable → `@enable N` / `@disable N`.
- Indented `-` for sequential lines → explicit `>` prefix.
- Slots support `{name:type}` and `{name?}`.
- Python code blocks have a defined namespace: `scope` and `session`.
- Undeclared `{name}` references are a parse-time error.

## License

MIT

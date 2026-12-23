# AGENTS.md

Eggscript is a markup language for dialog skills. This package parses a `.eggscript` file, lints it, runs it in a terminal, and compiles it to an OVOS skill or a standalone chatbot.

## Map

| Path | Holds |
| :--- | :--- |
| `eggscript/parse.py` | parser, data model, static reference check |
| `eggscript/lint.py` | diagnostics and the `eggscript-lint` command |
| `eggscript/cli.py` | the `eggscript` command |
| `eggscript/interpreters/cli.py` | terminal interpreter |
| `eggscript/compilers/` | OVOS skill and standalone chatbot writers |
| `eggscript/licenses/` | license texts that the skill compiler copies |
| `example_scripts/` | one script for each language feature |
| `docs/` | user pages and the three specifications in `docs/spec/` |
| `tests/` | pytest suite |

## Setup and tests

```bash
uv venv && uv pip install --prerelease=allow -e '.[test]'
.venv/bin/pytest tests/
```

## Rules

- `version.py` is written by the release process. Do not edit it. `release.py` reads it as text, so the build does not import the package.
- `docs/spec/language.md` is the normative text for the parser and the runtimes.
- The interpreter and `chatbot.py` hold two copies of the matcher. Change both.
- `docs/examples.md` holds real interpreter output. Run its `verify` command after a change to the parser, the interpreter or a script.
- `docs/index.md` lists every page in `docs/`.

# Eggscript documentation

Eggscript is a small markup language that compiles to an OVOS skill. The goal
is **30 seconds to a working chatbot, 30 minutes to a real OVOS skill**.

This directory is organised around how you arrive:

| If you want to…                                            | Start here                                |
|------------------------------------------------------------|-------------------------------------------|
| Write your first script                                    | [tutorial.md](tutorial.md)                |
| Look up syntax / sigils / slot types                       | [language-reference.md](language-reference.md) |
| See a pattern (slots, layers, session state, Python interop) | [cookbook.md](cookbook.md)              |
| Figure out why your script isn't matching                  | [debugging.md](debugging.md)              |
| Compare to padatious / regex intents                       | [comparison.md](comparison.md)            |
| Read the normative spec                                    | [spec/language.md](spec/language.md)      |
| Build an IDE or a Blockly-style editor                     | [spec/ide.md](spec/ide.md), [spec/visual-editor.md](spec/visual-editor.md) |
| See real interpreter output for each example               | [transcripts/](transcripts/)              |
| Browse examples                                            | the [`example_scripts/`](../example_scripts) directory |

## What ships in this repo

```
eggscript/                package source
  parse.py                v0.2 parser → AST
  lint.py                 static analyzer (`python -m eggscript.lint`)
  interpreters/cli.py     run a script in the terminal
  compilers/cli.py        emit a standalone chatbot
  compilers/skills.py     emit an OVOS skill + pyproject.toml + ovoscope tests
example_scripts/          11 .eggscript files covering every language feature
docs/                     this directory
  spec/                   normative specs (language, IDE, visual editor)
  transcripts/            captured interpreter sessions, one per example
```

## At a glance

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
```
session["name"] = scope["name"]
```
- nice to meet you {name}
```

Compile it:

```python
from eggscript import OVOSSkillCompiler
c = OVOSSkillCompiler()
c.load_eggscript_file("greet.eggscript")
c.export("ovos-skill-greet/")   # skill + pyproject.toml + tests/test_*.py
```

Or run it in the terminal:

```python
from eggscript import CliInterpreter
c = CliInterpreter()
c.load_eggscript_file("greet.eggscript")
c.run()
```

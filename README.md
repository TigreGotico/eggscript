# Eggscript
<!-- agent-hint
covers: what Eggscript does and how to start
source: eggscript/parse.py, eggscript/cli.py, pyproject.toml
generated: no
verify: python3 -c "import re,io,sys,random;from eggscript import CliInterpreter as C;t=open('README.md').read();c=C();c.load_eggscript(chr(10).join(re.findall(r'(?ms)^\x60{4}eggscript\n(.*?)^\x60{4}$',t)));random.seed(0);p=[x for b in re.findall(r'(?ms)^\x60{3}text\n(input: .*?)^\x60{3}',t) for x in re.findall(r'input: (.*)\nbot: (.*)',b)];sys.stdin=io.StringIO(''.join(u+chr(10) for u,_ in p));b=io.StringIO();sys.stdout=b;c.run();sys.stdout=sys.__stdout__;assert p and b.getvalue()==''.join('input: bot: '+r+chr(10) for _,r in p)+'input: '+chr(10),b.getvalue()"
see: docs/index.md
-->

Eggscript is a small markup language for dialog skills. You write intents and replies in one text file. You run the file in a terminal, or you compile it into an OVOS skill package or a standalone Python chatbot. A compiled skill package needs [manual steps](docs/tutorial.md#7-compile-to-an-ovos-skill) before it installs.

The language version is 0.2 and it can change.

## Install

The release `ovos-eggscript` 0.0.0 on PyPI reads a different syntax. Install from a clone:

```bash
git clone https://github.com/TigreGotico/eggscript
cd eggscript
uv venv
uv pip install --prerelease=allow -e .
source .venv/bin/activate
```

## Quickstart

Save this as `greet.eggscript`:

````eggscript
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
````

Run it, and type at the `input:` prompt. Press `Ctrl-D` to exit.

```bash
eggscript run greet.eggscript
```

```text
input: hello my name is alice
bot: nice to meet you alice
```

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Index](docs/index.md) | The reading order |
| [Tutorial](docs/tutorial.md) | From an empty file to an OVOS skill |
| [Language reference](docs/language-reference.md) | Line sigils, directives, slots, commands and linter |
| [Cookbook](docs/cookbook.md) | Patterns for slots, layers, session state and Python code |
| [Examples](docs/examples.md) | The scripts in `example_scripts/` with their interpreter output |
| [Debugging](docs/debugging.md) | What to do when a script does not behave |
| [Comparison](docs/comparison.md) | When to use Eggscript |
| [Language specification](docs/spec/language.md) | The normative rules |

## License

MIT, as `pyproject.toml` declares.

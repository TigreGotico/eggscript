# Eggscript documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(cd docs && ls *.md spec/*.md | grep -v '^index.md' | sort) <(grep -o '([a-z/-]*\.md)' docs/index.md | tr -d '()' | sort -u) && python3 -c 'import re,sys,subprocess;t=open("docs/index.md").read();c,o=re.findall("```bash\n(.*?)```\n\n```text\n(.*?)```",t,re.S)[-1];r=subprocess.run(["bash","-c",c],capture_output=True,text=True).stdout;sys.exit(r!=o)'
see: ../README.md
-->

Eggscript turns one text file of intents and replies into a terminal chatbot or an OVOS skill.

```mermaid
flowchart LR
    A[.eggscript file] --> B[parser]
    B --> C[linter]
    B --> D[CLI interpreter]
    B --> E[standalone chatbot.py]
    B --> F[OVOS skill package and tests]
```

## Quickstart

Install from a clone, as the [README](../README.md#install) shows. Then run an example script from the root of the clone:

```bash
echo "say hello world" | eggscript run example_scripts/parrot.eggscript
```

```text
input: bot: you said hello world
input: 
```

## Pages

| Page | What you get there |
| :--- | :--- |
| [Tutorial](tutorial.md) | From an empty file to an OVOS skill |
| [Language reference](language-reference.md) | Line sigils, directives, slots, commands and linter |
| [Cookbook](cookbook.md) | Patterns for slots, layers, session state and Python code |
| [Examples](examples.md) | The scripts in `example_scripts/` with their interpreter output |
| [Debugging](debugging.md) | What to do when a script does not behave |
| [Comparison](comparison.md) | When to use Eggscript |
| [Language specification](spec/language.md) | The normative syntax and runtime rules |
| [IDE specification](spec/ide.md) | Requirements for a text editor and language server |
| [Visual editor specification](spec/visual-editor.md) | Requirements for a block editor |

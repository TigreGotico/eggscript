# Tutorial: from an empty file to an OVOS skill
<!-- agent-hint
covers: how to write, run, lint and compile a first script
source: eggscript/interpreters/cli.py, eggscript/compilers/skills.py, eggscript/lint.py
generated: no
verify: python3 -c 'import re,io,sys,os,random,subprocess,tempfile,contextlib;t=open("docs/tutorial.md").read();d=tempfile.mkdtemp();os.chdir(d);S="\n".join(re.findall("(?ms)^`{4}eggscript\n(.*?)^`{4}$",t));open("greet.eggscript","w").write(S);Y=re.findall("(?ms)^```python\n(.*?)^```",t);assert len(Y)==2;p=[x for b in re.findall("(?ms)^```text\n(input: .*?)^```",t) for x in re.findall("input: (.*)\nbot: (.*)",b)];random.seed(0);sys.stdin=io.StringIO("".join(u+"\n" for u,_ in p));f=io.StringIO();r=contextlib.redirect_stdout(f);r.__enter__();exec(Y[0],{});r.__exit__(None,None,None);assert p and f.getvalue()=="".join("input: bot: "+x+"\n" for _,x in p)+"input: \n",f.getvalue();R=lambda c:subprocess.run(["bash","-c",c],capture_output=True,text=True);l=R(re.findall("(?m)^eggscript-lint .*$",t)[0]);assert l.returncode==0 and not l.stdout,l;c,o=re.findall("(?ms)^```bash\n(eggscript compile .*?)^```\n\n```text\n(.*?)^```",t)[0];g=R(c);assert g.stdout==o,g;T=re.findall("(?ms)^```\n(ovos-skill-greet/.*?)^```",t)[0];W={x for _,_,k in os.walk("ovos-skill-greet") for x in k};N=set(re.findall(r"[\w]+[.](?:py|toml)|LICENSE",T));assert N=={x for x in W if not x.endswith((".intent",".dialog"))},(N,W);M=lambda:sorted(os.path.join(a,x) for a,_,k in os.walk("ovos-skill-greet") for x in k);q=M();R("mv ovos-skill-greet old");exec(Y[1],{});assert M()==q'
see: language-reference.md
-->

You write a greeter script, run it in the terminal, and compile it into an OVOS skill package with tests. First install Eggscript as the [README](../README.md#install) shows.

## 1. Write a script

Create `greet.eggscript`:

````eggscript
@name greet
@author you
@email you@example.com
@url https://example.com/greet

# greet
+ hello
+ hi there
- hello there
- hi friend
````

`#` declares an intent named `greet`. The `+` lines are training utterances. The `-` lines are alternate replies, and the bot picks one at random.

## 2. Run it

```bash
eggscript run greet.eggscript
```

The same from Python:

```python
from eggscript import CliInterpreter
c = CliInterpreter()
c.load_eggscript_file("greet.eggscript")
c.run()
```

Type `hello`. The bot replies `hello there` or `hi friend`. Press `Ctrl-D` to exit.

## 3. Add a slot

A slot captures a part of the utterance. Add this intent to the file:

````eggscript
# greet by name
+ hello my name is {name}
+ i am {name}
- nice to meet you {name}
````

`{name}` in a `+` line declares a slot. In a `-` line, it gives the captured value.

```text
input: hello my name is alice
bot: nice to meet you alice
```

## 4. Add a typed slot and code

A typed slot matches only numbers:

````eggscript
# add
+ add {a:int} and {b:int}
```
scope["result"] = scope["a"] + scope["b"]
```
- {a} plus {b} is {result}
````

```text
input: add 2 and 3
bot: 2 plus 3 is 5
```

The block between the triple backticks is Python. It sees two dictionaries:

- `scope` is for one turn. It starts with the session values and the slot values.
- `session` stays across turns.

## 5. Add a layer

Layer 1 is always active. An intent in a higher layer matches only after `@enable` turns its layer on:

````eggscript
# start
+ start the game
- ok, ask me anything
@enable 2

@layer 2
# question
+ what is {thing}
- {thing} is great
@disable 2
````

```text
input: start the game
bot: ok, ask me anything
```

```text
input: what is rain
bot: rain is great
```

`@disable 2` turns layer 2 off after the answer, so `question` does not match again. The interpreter then picks the closest intent that has no slots. See [Debugging](debugging.md).

## 6. Lint it

```bash
eggscript-lint greet.eggscript
```

The command prints nothing for this file and exits 0.

## 7. Compile to an OVOS skill

```bash
eggscript compile greet.eggscript --target ovos -o ovos-skill-greet
```

```text
compiled OVOS skill → ovos-skill-greet/
  install:  pip install -e 'ovos-skill-greet[test]'
  test:     pytest ovos-skill-greet/tests/
```

The folder holds:

```
ovos-skill-greet/
  __init__.py            OVOSSkill subclass with @layer_intent handlers
  pyproject.toml         packaging and the OVOS plugin entry point
  LICENSE
  dialog/en-us/*.dialog  one file for each reply group
  vocab/en-us/*.intent   one file for each intent
  tests/
    __init__.py
    test_skill_greet.py  one ovoscope test for each + utterance
```

The tests for intents in a layer above 1 carry `unittest.skip`.

The generated package does not install as written. Do these steps first:

1. Keep the `@email` and `@url` lines in the script. The packaging tools reject the empty values that the compiler writes without them.
2. Put quotes around the entry point name in `pyproject.toml`. The name holds a dot.
3. Create `README.md`, which `pyproject.toml` names and the compiler does not write.

```bash
sed -i 's/^greet\.you = /"greet.you" = /' ovos-skill-greet/pyproject.toml
echo "# greet" > ovos-skill-greet/README.md
uv pip install --prerelease=allow -e 'ovos-skill-greet[test]'
pytest ovos-skill-greet/tests/
```

The generated tests expect a message order that `ovoscope` 1.16.4a2 does not give: an `ovos.intent.matched` message comes before the intent message, and the tests fail there. Record your own fixtures, as the header of the test file shows.

The same compile from Python:

```python
from eggscript import OVOSSkillCompiler
c = OVOSSkillCompiler()
c.load_eggscript_file("greet.eggscript")
c.export("ovos-skill-greet/")
```

`--target cli` writes one `chatbot.py` that runs without the `eggscript` package.

---
[Home](index.md) · [Language reference →](language-reference.md)

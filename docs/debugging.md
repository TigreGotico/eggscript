# Debugging
<!-- agent-hint
covers: why a script does not match or reply as expected
source: eggscript/parse.py, eggscript/lint.py, eggscript/interpreters/cli.py, eggscript/compilers/skills.py
generated: no
verify: python3 -c 'import re,io,sys,os,tempfile,subprocess,contextlib;t=open("docs/debugging.md").read();os.chdir(tempfile.mkdtemp());open("myskill.eggscript","w").write("# hi\n+ hello\n- hey\n");Y=re.findall("(?ms)^```python\n(.*?)^```",t);assert len(Y)==2;sys.stdin=io.StringIO("hello\n");f=io.StringIO();r=contextlib.redirect_stdout(f);r.__enter__();[exec(y,{}) for y in Y];r.__exit__(None,None,None);v=f.getvalue();assert "hi" in v and "bot: hey" in v,v;l=subprocess.run(["bash","-c",re.findall("(?m)^eggscript-lint .*$",t)[0]],capture_output=True,text=True);assert l.returncode==0 and not l.stdout,l;import eggscript;D=os.path.dirname(eggscript.__file__);assert all(os.path.exists(os.path.join(D,p)) for p in re.findall(r"`eggscript/([\w/]+[.]py)`",t))'
see: comparison.md
-->

Use this list when a script does not behave. Do the steps in order.

## 1. Lint first

```bash
eggscript-lint --no-info myskill.eggscript
```

It finds duplicate intent names, intents with no utterance or no reply, unused slots, overwritten `@layer` directives and parse errors. Make the file lint clean before you debug behavior.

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

This is the fastest way to test a change. A compiled OVOS skill matches with the OVOS pipeline, so test it there too.

## 4. The utterance doesn't match anything

In order of likelihood:

- **The intent's layer is not active.** Check `c.active_layers`. Layer 1 is
  always active. Higher layers fire only after an `@enable N` action.
- **A typed slot rejects the input.** `{n:int}` matches only digits.
  `add seven and eight` does not match `add {a:int} and {b:int}`. Drop the
  type annotation, or write a separate word-form intent.
- **Extra text.** A template matches the whole input. The interpreter strips the ends of the input, but not the spaces inside it.
- **Capitalization.** Matching is case-insensitive. If this still seems off,
  read `_utterance_regex` in `eggscript/interpreters/cli.py`.

## 5. The wrong intent fires

A `str` slot accepts any text. `say count to five` matches both `say {phrase}` and `say count to five`. The first intent in the file wins. Change the order, or make the utterances more specific.

A reply to input that nothing matches comes from the fallback: the closest intent without slots answers, however far it is. See [Matching](language-reference.md#matching).

## 6. A `{name}` reference triggers a parse error

> ``line 17: '{result}' has no matching slot or `scope` assignment in intent 'add'``

The reference must either appear as `{name}` in a `+` line of the same
intent, OR be assigned via `scope["name"] = ...` in a code block that
appears **earlier** in the same intent. A code block after the `-` line
cannot satisfy a reference in that line. Move the code block above the
`-` line.

## 7. A code block does not change `scope`

Reply lines see only `scope`. `x = 1` makes a local Python variable, which the reply lines do not see. The parser also accepts a reference only for `scope["x"] = ...` written in that form. `scope.update(...)` does not count.

An `eggscript run` that stops with `KeyError` has a `{name}` with no value. Give `scope["name"]` a value on every path of the code block.

## 8. `session` keeps values from an earlier talk

In the interpreter, `session` is one dictionary on the `CliInterpreter` object, and it lasts as long as the object. Make a new object for each conversation. A compiled OVOS skill keeps one dictionary for each OVOS session id.

## 9. The compiled skill differs from the interpreter

- **Matching.** The interpreter uses a regular expression and then a fuzzy fallback. A compiled skill gives the `.intent` files to the OVOS pipeline.
- **Types.** The pipeline gives slot values as text. The generated code converts `int` and `float` slots, and uses `0` or `0.0` when that fails.
- **Exceptions.** The generated handler does not catch an exception from a code block.
- **Random replies.** The two runtimes do not share a seed.

If interpreter and skill disagree, test the installed skill on an OVOS system. [The tutorial](tutorial.md#7-compile-to-an-ovos-skill) lists the steps before the install, and the limits of the generated tests.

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
[← Examples](examples.md) · [Home](index.md) · [Comparison →](comparison.md)

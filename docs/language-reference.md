# Language reference
<!-- agent-hint
covers: the syntax, the runtime rules and the commands
source: eggscript/parse.py, eggscript/interpreters/cli.py, eggscript/lint.py, eggscript/cli.py
generated: no
verify: python3 -c "import re;from eggscript import lint;b=re.findall(r'(?ms)^\x60{4}eggscript\n(.*?)^\x60{4}$',open('docs/language-reference.md').read());assert b and not [d for x in b for d in lint(x) if d.severity=='error']"
see: cookbook.md
-->

This page lists the syntax, the runtime rules and the commands. The normative text is the [language specification](spec/language.md).

## Line sigils

Every non-comment, non-blank line starts with exactly one of:

| Sigil    | Purpose                                                            |
|----------|--------------------------------------------------------------------|
| `//`     | comment, ignored by the parser                                     |
| `@key v` | directive (metadata or structural)                                 |
| `#`      | intent header                                                      |
| `+`      | user utterance (may declare slots)                                 |

| Sigil    | Purpose                                                            |
|----------|--------------------------------------------------------------------|
| `-`      | bot reply. Consecutive `-` lines are **alternates** (pick one)  |
| `>`      | bot reply. Consecutive `>` lines are a **sequence** (say all)   |
| ` ``` `  | open or close a Python code block                                  |

Indentation is not significant. It is cosmetic only.

## Directives

### Metadata (anywhere in the file, the last value wins)

| Directive   | Effect                                       |
|-------------|----------------------------------------------|
| `@name`     | skill display name                           |
| `@author`   | skill author                                 |
| `@email`    | author email                                 |
| `@license`  | license identifier (`MIT`, `Apache-2.0`, …)  |

| Directive   | Effect                                       |
|-------------|----------------------------------------------|
| `@url`      | repository or project URL                    |
| `@version`  | skill version string                         |
| `@lang`     | language tag for the generated `dialog/` and `vocab/` folders (default `en-us`) |
| `@pkgname`  | name of the generated Python distribution    |

The OVOS skill compiler uses `Egg Script Skill` without `@name`, and the host name of the machine without `@author`. It copies the license text whose file name in `eggscript/licenses/` matches `@license` without case, for example `MIT` or `gpl3`. Another value gives only a copyright line.

### Structural (affect intents)

| Directive    | Effect                                                                     |
|--------------|----------------------------------------------------------------------------|
| `@layer N`   | place the **next** `#` intent in layer N (default: 1). Consumed once.      |
| `@enable N`  | when this intent fires, enable layer N                                     |
| `@disable N` | when this intent fires, disable layer N                                    |

## Intents

````eggscript
// optional: this intent is in layer 2
@layer 2
# my intent name
// training utterances
+ first training phrase
+ another phrase
// alternates
- a response
- alternative response
// sequence
> sequential line 1
> sequential line 2
// optional layer toggle
@enable 3
````

An intent without a `+` line never matches, and the linter warns. Two intents with one name keep only the later one.

## Slots

### Declaration (in `+` lines)

| Form           | Meaning                                              |
|----------------|------------------------------------------------------|
| `{name}`       | string slot (default)                                |
| `{name:int}`   | integer, coercion failure means no match              |
| `{name:float}` | float, coercion failure means no match                |

| Form           | Meaning                                              |
|----------------|------------------------------------------------------|
| `{name:str}`   | explicit string (same as `{name}`)                   |
| `{name?}`      | optional string                                      |
| `{name:int?}`  | optional and typed                                   |

Slot names match `[a-z_][a-z0-9_]*` and are **intent-local**. The parser reads an unknown type name, such as `{x:date}`, as `str`.

One utterance with `{name?}` still needs text for `name`. An optional slot is absent only when another utterance of the intent, without the slot, matches.

Reserved names (cannot be used as slots): `scope`, `session`, `lang`,
`intent`, `layer`.

### Reference (in `-` / `>` / code blocks)

`{name}` gives the value of `scope[name]`. A `{name}` that doesn't
match any declared slot **or** any `scope["name"] = …` assignment in a
prior code block of the same intent is a **parse-time error**. The check is a text search, so a `scope["name"] == value` comparison also satisfies it.

## Python code blocks

A block is fenced with triple backticks. It sees two dictionaries:

- `scope`: built for each turn from `session` and then the slot values. It lasts for the actions of one intent. Later `-` and `>` lines see its changes.
- `session`: stays across turns. The interpreter keeps one for each `CliInterpreter` object. A compiled OVOS skill keeps one for each OVOS session.

````eggscript
# count
+ count {n:int}
```
scope["double"] = scope["n"] * 2
session["last_count"] = scope["n"]
```
- {n} doubled is {double}
````

Bare local assignments (`x = …`) inside the block are **not** visible to
reply lines. Write to `scope[...]` to give a value to a reply line.

## Action execution order

Within an intent, actions run in **source order**. A code block between `+`
and `-` runs after slot fill but before the dialog speaks. A code block
after `-` runs after the dialog speaks.

## Layers

Layer 1 is always active. An intent in layer `N>1` can match only when its
layer is in the active set. `@enable` / `@disable` actions update the active
set when the intent fires.

## Matching

The interpreter strips the input, then matches it against each utterance of the active intents in source order. A match covers the whole input and ignores case. When nothing matches, it picks the active intent **without slots** that has the closest utterance. This fallback has no score threshold. You see `(no matching intent)` only when no active intent is slot-free.

A compiled OVOS skill gives the `.intent` files to the OVOS pipeline, which does its own matching.

## Failure modes

| When | Result |
| :--- | :--- |
| `{name}` reference has no source | parse-time error, the file does not load |
| A typed slot does not fit (`{n:int}` gets `five`) | the intent does not match, and the search continues |
| A code block raises an exception (interpreter and `chatbot.py`) | the remaining actions of the intent do not run |
| `{name}` has no value when a reply is said | `eggscript run` stops with `KeyError`. `chatbot.py` says `{name}` as text |

## Commands

```bash
eggscript lint myskill.eggscript           # static checks
eggscript parse myskill.eggscript          # print the parsed intents
eggscript run myskill.eggscript            # terminal chatbot
eggscript compile myskill.eggscript --target ovos -o out/   # or --target cli
eggscript version
```

## Linter

```bash
eggscript-lint myskill.eggscript
eggscript-lint --format json myskill.eggscript
eggscript-lint -Werror --no-info myskill.eggscript   # CI
python -m eggscript.lint myskill.eggscript
```

The linter reports parse errors, duplicate intent names, intents with no utterance, intents with no reply or code, unused slots, an `@layer` that a second `@layer` overwrites, and a missing `@name` or `@author` (info level). It stops at the first parse error.

Exit codes: `0` clean, `1` warnings, `2` errors, or warnings with `-Werror`. A file that cannot be read is an error. Wrong arguments also exit `2`.

## Forms that load with another meaning

| Do not write | Write |
| :--- | :--- |
| `##` or `###` for a layer | `@layer N` before `#`. A `##` line is read as a plain intent header |
| `++` or `--` to toggle a layer | `@enable N` or `@disable N`. The parser reads `++` as an utterance and `--` as a reply |
| an indented `-` for a sequence | a `>` prefix. Indentation has no effect |

---
[← Tutorial](tutorial.md) · [Home](index.md) · [Cookbook →](cookbook.md)

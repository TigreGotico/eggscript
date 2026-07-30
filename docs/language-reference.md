# Language reference

One-page cheat sheet. For the normative version see
[spec/language.md](spec/language.md).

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
| `-`      | bot response, consecutive `-` lines are **alternates** (pick one)  |
| `>`      | bot response, consecutive `>` lines are **sequential** (say all)   |
| ` ``` `  | open/close a Python code block                                     |

Indentation is not significant. It is cosmetic only.

## Directives

### Metadata (set once, anywhere)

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
| `@lang`     | BCP-47 language tag (default `en-us`)        |
| `@pkgname`  | override generated python package name       |

### Structural (affect intents)

| Directive    | Effect                                                                     |
|--------------|----------------------------------------------------------------------------|
| `@layer N`   | place the **next** `#` intent in layer N (default: 1). Consumed once.      |
| `@enable N`  | when this intent fires, enable layer N                                     |
| `@disable N` | when this intent fires, disable layer N                                    |

## Intents

```eggscript
@layer 2                 ← (optional) gate this intent behind layer 2
# my intent name         ← intent header
+ first training phrase  ← required: at least one + line
+ another phrase
- a response             ← optional: zero or more - or > or code-block lines
- alternative response
> sequential line 1      ← `>` lines speak all of them, in order
> sequential line 2
@enable 3                ← optional: layer toggles attached to this intent
```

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

Slot names match `[a-z_][a-z0-9_]*` and are **intent-local**.

Reserved names (cannot be used as slots): `scope`, `session`, `lang`,
`intent`, `layer`.

### Reference (in `-` / `>` / code blocks)

`{name}` interpolates the value of `scope[name]`. A `{name}` that doesn't
match any declared slot **or** any `scope["name"] = …` assignment in a
prior code block of the same intent is a **parse-time error**.

## Python code blocks

Fenced with triple backticks. Inside, two dicts are visible:

- `scope`: built fresh per turn from slot values, and it persists for the
  duration of one intent's actions. Mutations are visible to later `-` /
  `>` lines.
- `session`: persists across turns. Use it to remember user state.

```eggscript
+ count {n:int}
```
scope["double"] = scope["n"] * 2
session["last_count"] = scope["n"]
```
- {n} doubled is {double}
```

Bare local assignments (`x = …`) inside the block are **not** visible to
dialog lines. Only `scope[...]` and `session[...]` writes are.

## Action execution order

Within an intent, actions run in **source order**. A code block between `+`
and `-` runs after slot fill but before the dialog speaks. A code block
after `-` runs after the dialog speaks.

## Layers

Layer 1 is always active. An intent in layer `N>1` can match only when its
layer is in the active set. `@enable` / `@disable` actions update the active
set when the intent fires.

## Failure modes

| When                                                | What happens                                  |
|-----------------------------------------------------|-----------------------------------------------|
| `{name}` reference has no source                    | parse-time error (refuses to load)            |
| Typed slot coercion fails (`{n:int}` got "five")    | intent does not match, runtime keeps looking  |
| Python code block raises                            | remaining actions of this intent are skipped  |
| Missing `{name}` at render time (after the static check) | rendered literally as `{name}`            |

## CLI

```bash
eggscript-lint myskill.eggscript              # lint
eggscript-lint --format json myskill.eggscript
eggscript-lint -Werror --no-info myskill.eggscript   # CI
python -m eggscript.lint myskill.eggscript           # without installing
```

Exit codes: `0` clean, `1` warnings, `2` errors, `3` bad usage.

---
[← Tutorial](tutorial.md) · [Home](../README.md) · [Cookbook →](cookbook.md)

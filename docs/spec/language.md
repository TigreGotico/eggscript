# Eggscript Language Specification
<!-- agent-hint
covers: the normative syntax and runtime semantics of Eggscript
source: eggscript/parse.py, eggscript/interpreters/cli.py, eggscript/compilers/skills.py
generated: no
verify: python3 -c 'import re,unittest;from eggscript.parse import EggParser,_RESERVED;from eggscript import CliInterpreter as C;t=open("docs/spec/language.md").read();t=t[t.rindex("**Version:**"):];P=lambda s:(lambda e:(e.load_eggscript(s),e)[1])(EggParser());B="# i\n+ a\n- b\n";R=lambda s:unittest.TestCase().assertRaises(Exception,P,s);m=re.findall(r"(?m)^[|] `@(\w+)` ",t);s=re.findall(r"(?m)^[|] `@(\w+) N` ",t);assert len(m)==8 and len(s)==3;[P("@"+d+" x\n"+B) for d in m+["interpreter","compiler"]];assert P("@layer 2\n"+B).intents["i"].layer==2;assert [a for a,_ in P(B+"".join("@"+d+" 2\n" for d in s[1:])).intents["i"].actions][1:]==["enable_layer","disable_layer"];r=re.findall("(?s)The names (.*?) are reserved",t)[0];assert set(re.findall(r"`(\w+)`",r))==set(_RESERVED);R("@nope x\n"+B);R(B+"`"*3+"\nx\n");y=re.findall("(?s)`type` is one of (.*?)[.]",t)[0];assert re.findall(r"`(\w+)`",y)==["str","int","float"];c=C();c.load_eggscript("# i\n+ a\n+ a {n?}\n- b\n");assert c.get_best_intent("a")[1]=={} and "out of `scope`" in t;L=re.findall("(?m)^[|] `(//|[@#+>-])` ",t);assert L==["@","#","+","-",">"]'
see: ide.md
-->

**Version:** 0.2
**Status:** Draft, before 1.0. The syntax can change.

This document defines the lexical structure, grammar, and runtime semantics of
Eggscript. It is normative: a conforming parser, interpreter, or compiler must
behave as described here, or document a deviation.

---

## 1. Overview

Eggscript is a line-oriented markup language for declaring conversational
intents and the dialog/action graph that handles them. A script declares:

- script-level metadata (skill name, author, license, ...).
- a set of **intents**, each with one or more training **utterances**, zero or
  more typed **slots**, and an ordered list of **actions** (speak a dialog,
  speak a sequence, enable/disable an intent layer, or execute Python code).

A script is consumed in one of two modes:

- **Interpreted**: executed directly by a host (e.g. a CLI loop) that reads
  user utterances and runs the matched intent's actions.
- **Compiled**: translated to source code in a target environment (e.g. an
  OVOS skill package) whose runtime exhibits the same observable behavior.

Both modes share the AST and semantics described in this document.

---

## 2. Lexical structure

### 2.1 Character set and line endings

Scripts are UTF-8 text. Lines are separated by `\n` or `\r\n`. Trailing
whitespace on a line is ignored.

### 2.2 Comments and blank lines

A line whose first non-whitespace characters are `//` is a **comment** and is
ignored. A line containing only whitespace is **blank** and is ignored. Both
are stripped before parsing and do not delimit any structure.

### 2.3 Line classification

After stripping leading whitespace, a non-comment, non-blank line is classified
by its first character or token:

| Leading token  | Line kind         |
|----------------|-------------------|
| `@`            | directive         |
| `#`            | intent header     |
| `+`            | utterance         |
| `-`            | dialog            |
| `>`            | sequence          |
| ` ``` `        | code-fence        |
| anything else  | (legal only inside an open code block, else an error) |

Indentation is **not** significant. The parser treats `    - foo` and `- foo`
identically. Authors may indent for readability.

### 2.4 Reserved sigils

`//`, `@`, `#`, `+`, `-`, `>`, and ` ``` ` are reserved as line-leading tokens.
No other characters may begin a structural line. A future revision may add
sigils only at this layer.

### 2.5 Code blocks

A line whose stripped content begins with ` ``` ` opens or closes a **code
block**. All lines between the opening and closing fences are captured
verbatim (preserving their original indentation and whitespace) as the body
of the block, with no further line classification.

A code block may only occur inside an intent. An unterminated code block at
end-of-file is an error.

---

## 3. Grammar

The following EBNF describes the surface syntax. Terminals in `"…"` are
literal text. `WS` is one or more spaces or tabs. `NL` is a line terminator.
Identifiers `LOWERID` match `[a-z_][a-z0-9_]*`. `INT` matches `-?[0-9]+`.

```
script         = { line } ;
line           = comment | blank | directive | intent_header
               | utterance | dialog | sequence | code_block ;

comment        = "//" , { any_char_except_NL } , NL ;
blank          = { WS } , NL ;

directive      = "@" , LOWERID , [ WS , { any_char_except_NL } ] , NL ;
intent_header  = "#" , WS , intent_name , NL ;
intent_name    = ? any non-empty text up to NL ? ;

utterance      = "+" , WS , utterance_text , NL ;
utterance_text = { utterance_chunk | slot_decl } ;
slot_decl      = "{" , LOWERID , [ ":" , LOWERID ] , [ "?" ] , "}" ;

dialog         = "-" , WS , dialog_text , NL ;
sequence       = ">" , WS , dialog_text , NL ;
dialog_text    = { dialog_chunk | slot_ref } ;
slot_ref       = "{" , LOWERID , "}" ;

code_block     = code_fence , { any_line } , code_fence ;
code_fence     = "```" , { any_char_except_NL } , NL ;
```

`any_char_except_NL` denotes any character other than a line terminator.
`utterance_chunk` and `dialog_chunk` are runs of characters that do not form a
`slot_decl` or `slot_ref`.

---

## 4. Directives

A directive line begins with `@`. There are two classes:

### 4.1 Metadata directives

Set named script-level values. The value is the rest of the line after the
first whitespace, with surrounding whitespace stripped. Re-declaring a key
replaces the previous value.

| Directive    | Meaning                                       |
|--------------|-----------------------------------------------|
| `@name`      | Skill name                                    |
| `@author`    | Skill author                                  |
| `@email`     | Author contact                                |
| `@license`   | License identifier                            |
| `@url`       | Repository or project URL                     |
| `@version`   | Skill version string                          |
| `@lang`      | BCP-47 language tag for dialogs (default `en-us`) |
| `@pkgname`   | Python package name override                  |

The directives `@interpreter` and `@compiler` are reserved and accepted by the
parser but have no defined effect in v0.2.

### 4.2 Structural directives

| Directive    | Argument   | Effect                                                                                                  |
|--------------|------------|---------------------------------------------------------------------------------------------------------|
| `@layer N`   | integer ≥1 | The **next** `#` intent header is placed in layer `N`. Consumed once. The value resets to 1 after the next intent. |
| `@enable N`  | integer ≥1 | Append an `enable_layer(N)` action to the current intent. Must appear inside an intent.                 |
| `@disable N` | integer ≥1 | Append a `disable_layer(N)` action to the current intent. Must appear inside an intent.                 |

An unknown directive is a parse error. The reference parser accepts any integer
for `N` and does not reject a value below 1.

---

## 5. Intents

### 5.1 Intent header

`# <name>` opens an intent. The name is the rest of the line after the
`#`, with surrounding whitespace stripped, and must be non-empty. Two intents
with the same name in the same script is undefined behavior. An implementation
should warn. In the reference parser, the later intent replaces the earlier one.

The intent's **layer** is the value of the most recent unconsumed `@layer N`
directive (default `1`).

### 5.2 Intent body

Between an intent header and the next intent header (or end of file), the
following lines contribute to that intent's body, in source order:

- `+ <utterance>` appends a training utterance and may declare slots.
- `- <text>` appends to an **alternates group**: a consecutive run of `-`
  lines collapses into a single `speak` action whose payload is the list of
  texts. The runtime picks one at random.
- `> <text>` appends to a **sequence group**: a consecutive run of `>` lines
  collapses into a single `sequence` action whose payload is the list of
  texts, spoken in order.
- A code block appends a `code` action whose payload is the verbatim body.
- `@enable N` / `@disable N` appends the corresponding action.

Any other directive (`@layer`, metadata) flushes the current alternates and
sequence groups but does not itself emit an action on the intent.

A `+` line, an intent header, a code block, or a structural directive
**flushes** any open alternates or sequence group, sealing it into a single
action before the parser processes that line.

---

## 6. Slots

### 6.1 Declaration

A slot is **declared** by `{name[:type][?]}` in an utterance (`+`) line:

- `name` matches `[a-z_][a-z0-9_]*`.
- `type` is one of `str` (default), `int`, `float`. Implementations may
  define additional types but must accept these three. The reference parser
  accepts any type name and treats an unknown one as `str`.
- `?` marks the slot **optional**.

Re-declaring a slot in the same intent with a different `type` or
optionality is an error. Re-declaring identically is permitted (the slot
may appear in multiple `+` utterances).

### 6.2 Reserved slot names

The names `scope`, `session`, `lang`, `intent`, and `layer` are reserved and
must not be used as slot names.

### 6.3 Reference

A `{name}` (no type, no `?`) in a `-`, `>`, or `+` line is a **reference**.
References in `-`/`>` lines are validated at parse time: every reference must
either match a declared slot in the same intent **or** appear as a `scope`
assignment in a code block earlier in the intent body (see §8.4). A
reference that satisfies neither condition is a parse error.

References in `+` lines that are not slot declarations are syntactically
indistinguishable from declarations and are treated as declarations with the
default type `str`.

### 6.4 Matching and coercion

When an utterance is matched against user input, each `{name}` slot binds the
captured substring. The captured string is then **coerced**:

- `str`: identity.
- `int`: parsed by the host's integer parser (e.g. Python `int`).
- `float`: parsed by the host's float parser.

Coercion failure causes the match to be **rejected**: the runtime continues
searching for another matching utterance or intent.

Optional slots (`?`) that fail to bind take the value `None` (in Python
hosts) or the host's null equivalent.

Deviation: the reference `CliInterpreter` and the standalone `chatbot.py` leave
the key out of `scope`. A compiled OVOS skill sets it to `None`. A script that
must work in both reads the value with `scope.get("name") or "fallback"`.

---

## 7. Utterance matching

A conforming interpreter or compiled runtime, given a user input string `u`
and the set of intents whose `layer` is active:

1. For each intent (in script order), for each utterance template:
   a. Build a pattern from the template by converting each `{name}` slot to
      a captured group whose pattern depends on the declared type (`int`:
      `-?\d+`; `float`: `-?\d+(\.\d+)?`; `str`: any non-empty span).
      Non-slot text is matched literally, case-insensitively, after
      collapsing surrounding whitespace.
   b. If `u` matches the pattern end-to-end, attempt to coerce captured
      slots. On success, return this intent and the slot bindings.
2. If no intent matched exactly, an implementation **may** apply a fuzzy
   fallback over intents with **no** slots, selecting the best-scoring
   utterance. Implementations that do so should document the algorithm.
3. If still no intent matched, the runtime reports "no match". The behavior is
   implementation-defined.

---

## 8. Execution semantics

### 8.1 Scopes

Two dictionaries are visible to a running intent:

- **`scope`**: created fresh at the start of each intent execution.
  Initialized as `{ **session, **slot_bindings }`. Lives until the intent's
  actions finish.
- **`session`**: persistent across turns. Survives until any layer that was
  active when it was first written is disabled, at which point an
  implementation **may** purge keys associated with that layer. (v0.2 does
  not require key-level tracking. A single dict per script is conformant.)
  A compiled OVOS skill keeps one dict for each OVOS session.

### 8.2 Action execution order

For the matched intent, actions are executed in the order they appear in the
AST, which is the order they appeared in source.

### 8.3 Action semantics

- `speak(alternates)`: pick one element uniformly at random. Render it as a
  dialog template (§8.5) with the `scope` values. Output it as the bot's
  utterance.
- `sequence(lines)`: for each line, render it and output it, in order.
- `enable_layer(N)`: add `N` to the active-layer set if absent.
- `disable_layer(N)`: remove `N` from the active-layer set if present.
- `code(text)`: execute `text` as Python source in a namespace containing
  the live `scope` and `session` dicts. Mutations to `scope`/`session` via
  assignment (`scope["x"] = …`) are visible to subsequent actions in the
  same intent. Bare local assignments (`x = …`) are not.

### 8.4 Code block static analysis

The parser inspects each `code` action body with a regular expression that
matches `scope["name"] =` or `scope['name'] =`. Any such name is added to
the set of identifiers considered "defined for subsequent dialog references."
This is the **only** static analysis applied to code blocks. Richer
assignments (e.g. `scope.update(...)`, attribute mutation) are not detected
and will cause a parse error if referenced in a later `-`/`>` line.

### 8.5 Dialog rendering

A dialog or sequence line is rendered by substituting each `{name}` with the
current value of `scope[name]`. A `{name}` whose key is missing at render
time is rendered as the literal text `{name}` (no exception is raised at
runtime. The parse-time check is the only enforcement).

Deviation: the reference `CliInterpreter` raises `KeyError` for a missing key
and stops. The compiled standalone chatbot renders the literal text.

### 8.6 Failure modes

- An exception inside a `code` action terminates the current intent's
  remaining actions. The host should log the exception. The bot remains
  alive and continues to the next turn. The handler of a compiled OVOS skill
  does not catch the exception.
- A type-coercion failure during matching causes the intent not to match
  (§6.4).

---

## 9. Layers

Layers gate which intents are eligible for matching. Layer `1` is
**always** active. An intent in layer `N>1` matches only when `N` is in the
active-layer set at the moment of matching.

`@enable N` / `@disable N` actions update the active-layer set when the
declaring intent fires.

---

## 10. Compilation targets

A compiler translates an Eggscript AST to a target environment. To be
**conforming**, the compiled artifact must, given equivalent user input and
absent host-specific failures, produce the same sequence of bot utterances
and the same active-layer transitions as a conforming interpreter would
produce on the same script.

The reference distribution provides:

- `CliCompiler`: emits a self-contained Python chatbot.
- `OVOSSkillCompiler`: emits an OVOS skill package (intent files, dialog
  files, `__init__.py`, `pyproject.toml`, `tests/`, `LICENSE`).

The OVOS host does the matching for a compiled skill, so the set of inputs that
match can differ from the reference interpreter. See
[Debugging](../debugging.md).

---

## 11. Errors

A conforming parser must raise a static error for:

- Unknown directive (`@xyz` not in §4).
- Non-integer or missing argument to `@layer`, `@enable`, `@disable`.
- Intent header with empty name.
- Line beginning with `+`, `-`, `>`, ` ``` ` outside any intent.
- Unterminated code block.
- Slot name in `_RESERVED` (§6.2).
- Slot redeclared with different type or optionality.
- `{name}` reference in a `-`/`>` line that is neither a declared slot nor a
  `scope`-assigned name in a prior code block of the same intent.
- Unrecognized line whose first character is not one of the reserved sigils.

The reference implementation raises `eggscript.parse.EggScriptError` (a
subclass of `ValueError`) for all of the above.

---

## 12. Future considerations (non-normative)

The following are **not** part of v0.2 but are candidate additions to a
future revision. They are listed here so authors avoid colliding with them:

- `@import path`: splice another `.eggscript` file in.
- `if`/`else` blocks inside an intent body.
- `@context` / `@no-context` for OVOS context decorators.
- Richer slot types: `entity:foo`, `regex:/…/`, `oneof(a, b, c)`.
- A `?` line prefix for clarifying questions when an optional slot is unset.

Until standardized, scripts must not rely on these.

---
[← Comparison](../comparison.md) · [Home](../index.md) · [IDE spec →](ide.md)

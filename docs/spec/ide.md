# Eggscript IDE Specification
<!-- agent-hint
covers: the requirements for a text IDE and language server
source: eggscript/lint.py, eggscript/parse.py
generated: no
verify: python3 -c 'import re,subprocess,sys;from eggscript.parse import EggParser;from eggscript import lint;t=open("docs/spec/ide.md").read();assert all(re.search("(?m)^#+ "+re.escape(n)+"[. ]",open("docs/spec/"+f).read()) for f,n in re.findall("(language[.]md|ide[.]md) §([0-9.]*[0-9])",t));c=re.findall(r"`eggscript (\w+)`",t);assert set(c)=={"lsp","check","fmt"};h=subprocess.run([sys.executable,"-m","eggscript.cli","--help"],capture_output=True,text=True).stdout;assert not set(c)&set(re.findall("{(.*?)}",h)[0].split(","));k=[int(x) for x in re.findall("(?m)^## (\d+)[.]",t)];assert k==list(range(1,16));assert re.findall(r"(?m)^[|] `markup.(\w+)` *[|] A `(.)`",t)==[("utterance","+"),("dialog","-"),("sequence",">")];assert re.search("`comment.line` *[|] `//`",t);assert any(d.severity=="info" for d in lint("# i\n+ a\n- b\n")) or lint("# i\n+ a\n")'
see: visual-editor.md
-->

**Version:** 0.1 (companion to language spec v0.2)
**Status:** Prescriptive. This repository holds no implementation of this
specification. Conforming implementations must satisfy every
**MUST** and should satisfy every **SHOULD**. **MAY** items are optional. The key
words follow [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

This document specifies the editor surface and tooling for authoring `.eggscript`
files. It targets two reference implementations:

- A standalone GUI app (Tauri, Electron or Qt, at the implementer's choice).
- A Language Server Protocol (LSP) implementation usable from any LSP host
  (VS Code, Neovim, Helix, JetBrains via plugin).

Both reference targets MUST share a single core library (parser, validator,
formatter, indexer) so that diagnostics are byte-identical across hosts.

---

## 1. Architecture

### 1.1 Layered components

A conforming IDE MUST be organized into the following layers:

1. **Core library** (language-agnostic. The reference language is Python or Rust).
   Exposes:
   - `parse(source) -> (AST, [Diagnostic])`
   - `format(source) -> source'`
   - `analyze(AST) -> SemanticIndex`
   - `complete(AST, cursor) -> [CompletionItem]`
   - `hover(AST, cursor) -> Hover | None`
   - `goto(AST, cursor) -> Location | None`
   - `rename(AST, cursor, new_name) -> [Edit]`
2. **Protocol adapter**: exactly one of:
   - LSP server speaking JSON-RPC over stdio.
   - In-process binding for the GUI app.
3. **UI shell**: editor pane, problems panel, intent outline, simulator
   pane, project tree.

The core library MUST be invokable as a CLI (`eggscript lsp`,
`eggscript check`, `eggscript fmt`) so editors that lack LSP can still
shell out.

### 1.2 Persistence

A workspace is a directory containing one or more `.eggscript` files plus
optional sibling assets. The IDE MUST treat each `.eggscript` file as an
independent compilation unit. Cross-file references are out of scope until
the language spec adds `@import` (language.md §12).

### 1.3 No hidden state

All editor state that affects diagnostics or compilation MUST be derivable
from on-disk files. The IDE MUST NOT cache parse results across restarts in
a way that survives source edits.

---

## 2. File handling

- **2.1** The IDE MUST recognize `*.eggscript` as the canonical extension.
- **2.2** Files MUST be read and written as UTF-8 without BOM.
- **2.3** Line endings on save MUST match the file's existing endings. A created
  file MUST default to `\n`.
- **2.4** Trailing whitespace on a line SHOULD be stripped on save.
- **2.5** The IDE MUST NOT silently rewrite indentation, sigils, or slot
  syntax on save. Only the formatter (§6), invoked explicitly, may do so.

---

## 3. Syntax highlighting

The IDE MUST provide a tokenizer (TextMate grammar, tree-sitter grammar,
or equivalent) that assigns the following token classes:

| Token class       | Matches                                                    |
|-------------------|------------------------------------------------------------|
| `comment.line`    | `//` and the rest of the line                              |
| `keyword.directive` | The directive head (`@name`, `@layer`, `@enable`, ...)   |
| `entity.name.intent` | The intent name following `#`                           |
| `markup.utterance` | A `+` line's user text                                    |
| `markup.dialog`   | A `-` line's bot text                                      |
| `markup.sequence` | A `>` line's bot text                                      |
| `variable.slot.decl` | A `{name[:type][?]}` inside a `+` line                  |
| `variable.slot.ref`  | A `{name}` inside a `-` / `>` line                      |
| `storage.type.slot`  | The `:type` portion of a slot declaration               |
| `meta.code-fence` | The ``` ``` ``` lines                                      |
| `source.python.embedded` | The body of a code block (delegated to a Python grammar) |

Tree-sitter MUST be the preferred grammar format. A TextMate fallback
SHOULD be generated from it.

---

## 4. Diagnostics

### 4.1 Source

The IDE MUST surface every error defined in language.md §11 with the exact line
number reported by the parser. Severity SHALL be `Error`.

### 4.2 Additional warnings

The IDE SHOULD emit `Warning`-severity diagnostics for:

- Duplicate intent names within a file.
- An intent with no `+` utterances (dead-weight intent).
- An intent with no `-`/`>`/code action (responds with nothing).
- A slot declared but never referenced in any `-`/`>`/code action of the
  same intent.
- A `session[...]` write in a code block on a layer-N intent (N>1) with no
  reachable disabler: a possible session leak.
- An `@layer N` directive immediately followed by another `@layer M`
  without an intervening `#` (the first is silently discarded).

### 4.3 Info diagnostics

`Information`-severity hints MAY be used for stylistic suggestions but MUST
be off by default.

### 4.4 Quick fixes

For each warning above, the IDE SHOULD offer a code-action quick fix:

- Duplicate intent → "Rename second occurrence."
- Unused slot → "Remove slot declaration."
- Missing dialog → "Insert `- ` template."

---

## 5. Code intelligence

### 5.1 Completion

Triggered after typing the relevant prefix. Conforming completion MUST
offer at minimum:

| Trigger context                  | Completions                                          |
|----------------------------------|------------------------------------------------------|
| Start of line                    | `// `, `# `, `+ `, `- `, `> `, ` ``` `, `@`           |
| After `@`                        | Every directive in language.md §4 (metadata + structural)   |
| After `@layer ` / `@enable ` / `@disable ` | Integers from `1` to the maximum layer in use + 1     |
| Inside `{` on a `+` line         | Previously declared slot names in this intent, plus `int`/`float`/`str` type suggestions after `:` |
| Inside `{` on a `-`/`>` line     | Slot names declared in this intent + names assigned via `scope["…"]=` in earlier code blocks |

### 5.2 Hover

Hovering over a slot reference MUST show: the slot's declared type,
optionality, and the line of its declaration. Hovering over an intent name
MUST show the intent's layer and its `+` utterance count.

### 5.3 Go-to-definition

Go-to-definition on a `{name}` reference MUST jump to the `+` line that
declares it. If the name is only defined via `scope["name"] = …`, the
target MUST be that code-block line.

### 5.4 Find references

Find-references on a slot or intent name MUST return every occurrence
within the file. Cross-file is out of scope until `@import` lands.

### 5.5 Rename

Rename on a slot name MUST update its declaration in every `+` line and
every `{name}` reference in `-`/`>` lines of the same intent. Renaming
across intents is forbidden (slots are intent-local). Rename on an intent
header is scope-free (intent names are not referenced elsewhere)
but the IDE SHOULD still offer it for symmetry.

---

## 6. Formatting

A conforming formatter MUST be idempotent: `format(format(x)) == format(x)`
for every well-formed input.

### 6.1 Rules

- One blank line between intents. Collapse runs of blank lines.
- A single space after every line sigil (`+ `, `- `, `> `, `# `, `@ `).
- Leading whitespace on structural lines is removed.
- Inside a code block, indentation is preserved verbatim (the formatter
  MUST NOT touch code-block content).
- Slot declarations are normalized: `{ name : int ? }` → `{name:int?}`.
- Trailing whitespace on every line is stripped.
- Files end with exactly one `\n`.

### 6.2 Invocation

- Editor `format document` command MUST apply 6.1 in full.
- Format-on-save MAY be enabled. If so, the same rules apply.
- `format selection` MUST be a no-op on ranges that span a partial code
  fence (refuse rather than corrupt).

---

## 7. Intent outline

The IDE MUST provide an outline view listing every intent in source order
with:

- intent name
- layer number (badge)
- count of `+` utterances and `-`/`>` actions
- a slot-list badge.

Clicking an outline entry MUST scroll the editor to the intent header.

---

## 8. Live simulator pane

Conforming IDEs MUST embed a chat simulator that runs the file in the
reference `CliInterpreter`.

### 8.1 Behavior

- Re-evaluates on file save (or on every keystroke, debounced 300 ms).
- A text input field accepts user utterances. The response area shows the
  matched intent name, slot bindings, and bot output (`speak` random
  choice + `sequence` lines).
- An "active layers" indicator shows the current set. Clicking a layer
  badge MUST toggle it manually for testing.
- A "reset session" button MUST clear `session` and the active-layer set.
- A diagnostics gutter MUST mark which intent was matched, with a "jump
  to source" link.

### 8.2 Sandboxing

Python code blocks execute in a subprocess with:

- a 2-second wall-clock timeout per block (configurable, and MUST default to 2 s)
- network access permitted (so users can call APIs in their scripts)
- filesystem write access restricted to a per-session scratch directory.

The simulator MUST NOT execute code blocks under any user identity other
than the editor's own.

### 8.3 Transcript export

The simulator MUST offer "Export transcript" which writes a markdown file
with timestamped turns. The transcript MUST include slot bindings per turn
so it doubles as a regression fixture.

---

## 9. Project actions

The IDE MUST expose these commands (palette + buttons):

| Command                       | Effect                                                  |
|-------------------------------|---------------------------------------------------------|
| `Eggscript: Check`            | Run the parser and analyzer. Populate Problems panel.           |
| `Eggscript: Format Document`  | Apply §6.                                               |
| `Eggscript: Compile to OVOS Skill` | Invoke `OVOSSkillCompiler.export()` to a folder picker. |
| `Eggscript: Compile to CLI Bot`   | Invoke `CliCompiler.export()` to a folder picker.    |
| `Eggscript: New Script`           | Insert a starter template with `@name`/`@author`/first intent. |
| `Eggscript: Insert Intent`        | Snippet with `#`, `+`, `-` placeholders.             |

---

## 10. Settings

Settings MUST be namespaced under `eggscript.*` and persisted per workspace
(with user-level fallback). Required keys:

| Key                                 | Type      | Default | Meaning                          |
|-------------------------------------|-----------|---------|----------------------------------|
| `eggscript.lang`                    | string    | `en-us` | Default `@lang` for a created script. |
| `eggscript.formatOnSave`            | bool      | `false` | Apply §6 on save.                |
| `eggscript.simulator.enabled`       | bool      | `true`  | Show the simulator pane.         |
| `eggscript.simulator.codeTimeoutMs` | int       | `2000`  | Sandbox timeout for code blocks. |
| `eggscript.compile.outputDir`       | string    | `./build` | Default export folder.         |
| `eggscript.diagnostics.unusedSlot`  | enum      | `warn`  | `off` \| `warn` \| `error`.       |

---

## 11. Performance

For files up to 2 000 lines, on a baseline laptop (4-core x86_64, 8 GB RAM):

- A full reparse+analyze MUST complete in < 50 ms.
- Hover/completion responses MUST return in < 100 ms.
- Format MUST complete in < 100 ms.

Implementations exceeding these budgets MUST profile-and-fix before
shipping. The budgets exist so the simulator can re-evaluate on every
keystroke without lag.

---

## 12. Distribution

A conforming IDE MUST ship:

- An LSP server binary (single-file, no runtime dependency beyond a stable
  Python or compiled blob).
- A VS Code extension that bundles the LSP server and a tree-sitter
  grammar.
- A standalone GUI app for users without an editor (target: kids,
  classroom use. See the [visual editor spec](visual-editor.md) for the simpler surface).

The LSP server's wire protocol MUST be a strict subset of LSP 3.17.

---

## 13. Versioning

The IDE's major version MUST match the supported Eggscript language major
version. The IDE MUST refuse to open a `.eggscript` file declaring an
`@version` (the script-level version, not the language version) it does
not recognize via a future header reserved as `@spec 0.2`.

> A future revision will introduce `@spec N.M` as the first non-comment
> directive. Until then, the IDE assumes the file targets the latest
> language version it supports.

---

## 14. Accessibility

- All editor commands MUST be reachable via keyboard alone.
- Diagnostic colors MUST not be the sole signal. Severity icons are
  required.
- The simulator pane MUST be screen-reader-friendly: each turn is a
  labeled region with role `log`.

---

## 15. Out of scope

- Debugging (breakpoints inside code blocks): deferred to v0.2 of this
  spec.
- Multi-file refactoring: deferred until `@import` lands in the language.
- Cloud sync, sharing, collaboration: out of scope. The IDE is local-first.

---
[← Language spec](language.md) · [Home](../index.md) · [Visual editor spec →](visual-editor.md)

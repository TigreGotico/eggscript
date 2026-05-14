"""Eggscript v0.2 parser.

Two-stage: tokenize lines -> build AST. AST nodes are exposed on each
``Intent`` as a flat ``actions`` list of ``(kind, payload)`` tuples so that
existing compilers/interpreters can consume the parser output unchanged. The
parser additionally records slot metadata and performs static reference
checking on slot names used in ``-`` and ``>`` lines.

v0.2 syntax (single canonical surface):

    // comment
    @key value           // script metadata
    @layer 2             // place following intent(s) in layer N (default 1)
    @enable 2            // attach an "enable layer N" action to the current intent
    @disable 2           // attach a "disable layer N" action to the current intent
    # intent name        // start a new intent
    + user utterance     // user-side training utterance (may declare slots)
    - bot response       // dialog line; siblings are alternates
    > next line          // sequential follow-up line
    ```python```         // python code block, sees `scope` and `session` dicts

Slots in ``+`` lines:
    {name}            string slot
    {name:int}        coerced via int(); coercion failure -> intent miss
    {name:float}      coerced via float()
    {name:str}        explicit string (default)
    {name?}           optional (may be missing from `scope`)
    {name:int?}       optional + typed

Slots in ``-`` / ``>`` lines and inside python blocks are read-only references
unless the python block writes ``scope["name"] = ...``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


_SLOT_RE = re.compile(r"\{([a-z_][a-z0-9_]*)(?::([a-z_][a-z0-9_]*))?(\?)?\}")
_REF_RE = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
_RESERVED = {"scope", "session", "lang", "intent", "layer"}


@dataclass
class Slot:
    name: str
    type: str = "str"
    optional: bool = False


@dataclass
class Intent:
    name: str
    layer: int = 1
    utterances: List[str] = field(default_factory=list)
    slots: List[Slot] = field(default_factory=list)
    actions: List[Tuple[str, object]] = field(default_factory=list)

    # legacy helpers kept for backwards-compatible call sites
    def set_utterances(self, utterances):
        self.utterances = list(utterances)

    def speak_dialog(self, dialogs):
        self.actions.append(("speak", list(dialogs)))

    def speak_sequence(self, lines):
        self.actions.append(("sequence", list(lines)))

    def activate_layer(self, n):
        self.actions.append(("enable_layer", int(n)))

    def deactivate_layer(self, n):
        self.actions.append(("disable_layer", int(n)))

    def exec_code(self, code):
        self.actions.append(("code", code))


class EggScriptError(ValueError):
    """Raised for static parse errors in an eggscript source."""

    def __init__(self, message: str, lineno: int = 0):
        super().__init__(message)
        self.lineno = lineno
        self.message = message


class EggParser:
    def __init__(self, lang: str = "en-us", debug: bool = False):
        self.debug = debug
        self.eggscript = "// empty script"
        self.intents: dict[str, Intent] = {}

        # script metadata
        self.skill_name = ""
        self.skill_author = ""
        self.skill_url = ""
        self.author_email = ""
        self.license = ""
        self.skill_version = "0.0.0a1"
        self.pkg_name = ""
        self.lang = lang

    # ---- public API -----------------------------------------------------

    def reset(self):
        self.eggscript = "// empty script"
        self.intents = {}

    def load_eggscript_file(self, path: str):
        with open(path) as f:
            self.eggscript = f.read()
        self._parse()

    def load_eggscript(self, source: str):
        self.eggscript = source
        self._parse()

    # ---- parsing --------------------------------------------------------

    def _parse(self):
        self.intents = {}
        current: Optional[Intent] = None
        pending_layer = 1
        # collectors for grouped "-" alternates and ">" sequences
        dialog_buf: List[str] = []
        seq_buf: List[str] = []
        code_buf: Optional[List[str]] = None  # None when not in code block

        def flush_dialog():
            nonlocal dialog_buf
            if dialog_buf and current is not None:
                current.actions.append(("speak", dialog_buf))
                dialog_buf = []

        def flush_seq():
            nonlocal seq_buf
            if seq_buf and current is not None:
                current.actions.append(("sequence", seq_buf))
                seq_buf = []

        def flush_all():
            flush_dialog()
            flush_seq()

        for raw_lineno, raw in enumerate(self.eggscript.splitlines(), 1):
            line = raw.rstrip()
            stripped = line.strip()

            # --- inside a fenced code block: accumulate verbatim ---------
            if code_buf is not None:
                if stripped.startswith("```"):
                    if current is None:
                        raise EggScriptError(
                            f"line {raw_lineno}: code block outside any intent")
                    current.actions.append(("code", "\n".join(code_buf)))
                    code_buf = None
                else:
                    code_buf.append(raw)
                continue

            # blank or comment
            if not stripped or stripped.startswith("//"):
                continue

            # open a code block
            if stripped.startswith("```"):
                flush_all()
                code_buf = []
                continue

            # directive lines
            if stripped.startswith("@"):
                flush_all()
                head = stripped.split(" ", 1)[0]
                if head == "@layer":
                    pending_layer = self._parse_int_arg(stripped, "@layer", raw_lineno)
                else:
                    self._handle_directive(stripped, raw_lineno, current)
                continue

            # intent header
            if stripped.startswith("#"):
                flush_all()
                if current is not None:
                    self.intents[current.name] = current
                name = stripped.lstrip("#").strip()
                if not name:
                    raise EggScriptError(
                        f"line {raw_lineno}: intent header missing a name")
                current = Intent(name=name, layer=pending_layer)
                pending_layer = 1  # reset after consuming
                continue

            # below here we must be inside an intent
            if current is None:
                raise EggScriptError(
                    f"line {raw_lineno}: '{stripped[:20]}' before any intent")

            if stripped.startswith("+"):
                flush_all()
                utt = stripped[1:].strip()
                self._register_utterance(current, utt, raw_lineno)
                continue

            if stripped.startswith("-"):
                flush_seq()
                text = stripped[1:].strip()
                self._check_refs(current, text, raw_lineno)
                dialog_buf.append(text)
                continue

            if stripped.startswith(">"):
                flush_dialog()
                text = stripped[1:].strip()
                self._check_refs(current, text, raw_lineno)
                seq_buf.append(text)
                continue

            raise EggScriptError(
                f"line {raw_lineno}: unrecognized line '{stripped[:40]}'")

        # end of file
        if code_buf is not None:
            raise EggScriptError("unterminated code block at end of script")
        if current is not None:
            # flush trailing buffers into current intent before saving
            if dialog_buf:
                current.actions.append(("speak", dialog_buf))
            if seq_buf:
                current.actions.append(("sequence", seq_buf))
            self.intents[current.name] = current

        if self.debug:
            for i in self.intents.values():
                print(f"Intent: {i.name} layer={i.layer} "
                      f"slots={[(s.name, s.type, s.optional) for s in i.slots]} "
                      f"utts={i.utterances} actions={i.actions}")

    # ---- helpers --------------------------------------------------------

    def _handle_directive(self, stripped: str, lineno: int,
                          current: Optional[Intent]):
        head, _, rest = stripped.partition(" ")
        rest = rest.strip()

        meta_keys = {
            "@name": "skill_name",
            "@author": "skill_author",
            "@email": "author_email",
            "@license": "license",
            "@url": "skill_url",
            "@version": "skill_version",
            "@lang": "lang",
            "@pkgname": "pkg_name",
        }
        if head in meta_keys:
            setattr(self, meta_keys[head], rest)
            return
        if head in ("@interpreter", "@compiler"):
            # informational only in v0.2 (kept for forward compatibility)
            return
        if head in ("@enable", "@disable"):
            if current is None:
                raise EggScriptError(
                    f"line {lineno}: '{head}' outside any intent")
            n = self._parse_int_arg(stripped, head, lineno)
            kind = "enable_layer" if head == "@enable" else "disable_layer"
            current.actions.append((kind, n))
            return
        raise EggScriptError(f"line {lineno}: unknown directive '{head}'")

    @staticmethod
    def _parse_int_arg(stripped: str, head: str, lineno: int) -> int:
        _, _, rest = stripped.partition(" ")
        rest = rest.strip()
        try:
            return int(rest)
        except ValueError:
            raise EggScriptError(
                f"line {lineno}: '{head}' needs an integer argument, got '{rest}'")

    def _register_utterance(self, intent: Intent, utt: str, lineno: int):
        # extract slots
        for m in _SLOT_RE.finditer(utt):
            name, typ, opt = m.group(1), m.group(2) or "str", bool(m.group(3))
            if name in _RESERVED:
                raise EggScriptError(
                    f"line {lineno}: slot name '{name}' is reserved")
            existing = next((s for s in intent.slots if s.name == name), None)
            if existing is None:
                intent.slots.append(Slot(name=name, type=typ, optional=opt))
            else:
                if existing.type != typ or existing.optional != opt:
                    raise EggScriptError(
                        f"line {lineno}: slot '{name}' redeclared with a "
                        f"different type/optionality")
        # strip type/optional annotations so utterance template stays renderable
        rendered = _SLOT_RE.sub(lambda m: "{" + m.group(1) + "}", utt)
        intent.utterances.append(rendered)

    def _check_refs(self, intent: Intent, text: str, lineno: int):
        # references that are not slots are only legal if some code block
        # in this intent might define them. Since we can't statically prove
        # that without parsing python, we accept any name that either is a
        # declared slot OR appears as a `scope["name"]` / `scope['name']`
        # assignment in some code action collected so far.
        slot_names = {s.name for s in intent.slots}
        for m in _REF_RE.finditer(text):
            name = m.group(1)
            if name in slot_names:
                continue
            if any(_scope_writes_name(code, name)
                   for kind, code in intent.actions
                   if kind == "code"):
                continue
            raise EggScriptError(
                f"line {lineno}: '{{{name}}}' has no matching slot or "
                f"`scope` assignment in intent '{intent.name}'")


def _scope_writes_name(code: str, name: str) -> bool:
    pat = re.compile(
        r"""scope\s*\[\s*['"]""" + re.escape(name) + r"""['"]\s*\]\s*=""")
    return bool(pat.search(code))


if __name__ == "__main__":
    import sys
    p = EggParser(debug=True)
    p.load_eggscript_file(sys.argv[1])

"""Eggscript linter — parse errors + semantic warnings.

Run via ``python -m eggscript.lint <file>...`` or programmatically:

    from eggscript.lint import lint_file
    for d in lint_file("hello.eggscript"):
        print(d.format())

Exit codes for the CLI:
    0 — no diagnostics
    1 — warnings only
    2 — at least one error (parse failure or hard semantic violation)
    3 — bad usage / I/O failure

Conforms to the diagnostic catalog in SPEC_IDE.md §4. Parse errors are
fatal (a single Diagnostic is emitted); warnings are collected from the
parsed AST. Because the parser raises on the first error, fix-and-rerun
is required to see subsequent errors — same trade-off as Python's own
``compile()``.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, List, Optional

from eggscript.parse import EggParser, EggScriptError, Intent

__all__ = ["Severity", "Diagnostic", "lint", "lint_file", "main"]


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class Diagnostic:
    severity: Severity
    code: str
    message: str
    lineno: int = 0
    path: str = "<source>"

    def format(self) -> str:
        loc = f"{self.path}:{self.lineno}" if self.lineno else self.path
        return f"{loc}: {self.severity.value}[{self.code}]: {self.message}"


_LINE_RE = re.compile(r"^line (\d+):\s*")


def _lineno_from_error(err: EggScriptError) -> int:
    if err.lineno:
        return err.lineno
    m = _LINE_RE.match(err.message)
    return int(m.group(1)) if m else 0


# ---------------------------------------------------------------------------
# warning checks (run on a successfully-parsed AST)
# ---------------------------------------------------------------------------


def _find_intent_line(source: str, name: str, nth: int = 1) -> int:
    """Return the file line of the *nth* `# name` header for ``name``."""
    target = name.strip()
    seen = 0
    for i, raw in enumerate(source.splitlines(), 1):
        s = raw.strip()
        if s.startswith("#") and s.lstrip("#").strip() == target:
            seen += 1
            if seen == nth:
                return i
    return 0


def _intent_header_lines(source: str) -> dict[str, list[int]]:
    """Map intent-name -> list of line numbers where it is declared."""
    out: dict[str, list[int]] = {}
    for i, raw in enumerate(source.splitlines(), 1):
        s = raw.strip()
        if s.startswith("#") and not s.startswith("//"):
            name = s.lstrip("#").strip()
            if name:
                out.setdefault(name, []).append(i)
    return out


def _slot_refs_in_intent(intent: Intent) -> set[str]:
    """Names referenced in any -, >, or speak/sequence payload of the intent."""
    pat = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
    refs: set[str] = set()
    for kind, payload in intent.actions:
        if kind in ("speak", "sequence"):
            for line in payload:
                refs.update(pat.findall(line))
        elif kind == "code":
            # name appearing inside a string-formatted scope reference
            refs.update(re.findall(
                r"""scope\s*\[\s*['"]([a-z_][a-z0-9_]*)['"]\s*\]""", payload))
    return refs


def _check_duplicate_intents(source: str) -> Iterable[Diagnostic]:
    for name, lines in _intent_header_lines(source).items():
        if len(lines) > 1:
            for ln in lines[1:]:
                yield Diagnostic(
                    Severity.WARNING, "duplicate-intent",
                    f"intent '{name}' is declared more than once "
                    f"(first at line {lines[0]})", lineno=ln)


def _check_intent_shape(parser: EggParser, source: str) -> Iterable[Diagnostic]:
    for name, intent in parser.intents.items():
        line = _find_intent_line(source, name)
        if not intent.utterances:
            yield Diagnostic(
                Severity.WARNING, "no-utterances",
                f"intent '{name}' has no `+` utterances and can never match",
                lineno=line)
        has_output = any(k in ("speak", "sequence", "code")
                         for k, _ in intent.actions)
        if not has_output:
            yield Diagnostic(
                Severity.WARNING, "no-response",
                f"intent '{name}' has no `-`, `>`, or code action — "
                f"it will match silently", lineno=line)


def _check_unused_slots(parser: EggParser, source: str) -> Iterable[Diagnostic]:
    for name, intent in parser.intents.items():
        if not intent.slots:
            continue
        refs = _slot_refs_in_intent(intent)
        line = _find_intent_line(source, name)
        for s in intent.slots:
            if s.name not in refs:
                yield Diagnostic(
                    Severity.WARNING, "unused-slot",
                    f"slot '{s.name}' declared in intent '{name}' but never "
                    f"used in a `-`, `>`, or code action",
                    lineno=line)


def _check_layer_chain(source: str) -> Iterable[Diagnostic]:
    """`@layer N` immediately followed by another `@layer M` without an
    intervening `#` discards the first."""
    last_layer_lineno: Optional[int] = None
    for i, raw in enumerate(source.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("//"):
            continue
        if s.startswith("@layer"):
            if last_layer_lineno is not None:
                yield Diagnostic(
                    Severity.WARNING, "dead-layer-directive",
                    f"`@layer` at line {last_layer_lineno} is overwritten by "
                    f"this one with no intent in between",
                    lineno=last_layer_lineno)
            last_layer_lineno = i
        elif s.startswith("#"):
            last_layer_lineno = None


def _check_metadata(parser: EggParser) -> Iterable[Diagnostic]:
    if not parser.skill_name:
        yield Diagnostic(Severity.INFO, "missing-metadata",
                         "`@name` is not set; compilers will use a default")
    if not parser.skill_author:
        yield Diagnostic(Severity.INFO, "missing-metadata",
                         "`@author` is not set")


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------


def lint(source: str, path: str = "<source>") -> List[Diagnostic]:
    """Return a list of diagnostics for ``source``. Empty list = clean."""
    parser = EggParser()
    try:
        parser.load_eggscript(source)
    except EggScriptError as e:
        return [Diagnostic(Severity.ERROR, "parse-error",
                           e.message, lineno=_lineno_from_error(e),
                           path=path)]
    except Exception as e:  # pragma: no cover - defensive
        return [Diagnostic(Severity.ERROR, "internal-error",
                           f"{type(e).__name__}: {e}", path=path)]

    diags: List[Diagnostic] = []
    diags.extend(_check_duplicate_intents(source))
    diags.extend(_check_intent_shape(parser, source))
    diags.extend(_check_unused_slots(parser, source))
    diags.extend(_check_layer_chain(source))
    diags.extend(_check_metadata(parser))
    for d in diags:
        d.path = path
    diags.sort(key=lambda d: (d.lineno, d.code))
    return diags


def lint_file(path: str) -> List[Diagnostic]:
    try:
        with open(path, encoding="utf-8") as f:
            source = f.read()
    except OSError as e:
        return [Diagnostic(Severity.ERROR, "io-error", str(e), path=path)]
    return lint(source, path=path)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: Optional[list[str]] = None) -> int:
    import argparse

    p = argparse.ArgumentParser(
        prog="eggscript-lint",
        description="Lint .eggscript files.")
    p.add_argument("files", nargs="+", help="paths to .eggscript files")
    p.add_argument("--warnings-as-errors", "-Werror", action="store_true",
                   help="treat warnings as errors (exit code 2 on any warning)")
    p.add_argument("--no-info", action="store_true",
                   help="suppress info-level diagnostics")
    p.add_argument("--format", choices=("human", "json"), default="human",
                   help="output format")
    args = p.parse_args(argv)

    all_diags: List[Diagnostic] = []
    for path in args.files:
        all_diags.extend(lint_file(path))

    if args.no_info:
        all_diags = [d for d in all_diags if d.severity is not Severity.INFO]

    if args.format == "json":
        import json
        print(json.dumps([{
            "path": d.path, "lineno": d.lineno,
            "severity": d.severity.value, "code": d.code,
            "message": d.message,
        } for d in all_diags], indent=2))
    else:
        for d in all_diags:
            print(d.format())

    has_error = any(d.severity is Severity.ERROR for d in all_diags)
    has_warning = any(d.severity is Severity.WARNING for d in all_diags)
    if has_error:
        return 2
    if has_warning and args.warnings_as_errors:
        return 2
    if has_warning:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Unified ``eggscript`` CLI.

Subcommands::

    eggscript lint   <files...>      static analysis (parse errors + warnings)
    eggscript parse  <file>          dump the AST for one file
    eggscript run    <file>          start the CLI interpreter on a script
    eggscript compile <file> --target {ovos,cli} -o <dir>
    eggscript version

``eggscript-lint`` remains as a back-compat alias for ``eggscript lint``.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional


def _cmd_lint(args) -> int:
    from eggscript.lint import main as lint_main

    lint_argv = list(args.files)
    if args.warnings_as_errors:
        lint_argv.insert(0, "-Werror")
    if args.no_info:
        lint_argv.insert(0, "--no-info")
    lint_argv.extend(["--format", args.format])
    return lint_main(lint_argv)


def _cmd_parse(args) -> int:
    from eggscript.parse import EggParser, EggScriptError

    p = EggParser(debug=args.debug)
    try:
        p.load_eggscript_file(args.file)
    except EggScriptError as e:
        print(f"{args.file}: error: {e.message}", file=sys.stderr)
        return 2

    print(f"# {args.file}")
    print(f"  skill_name = {p.skill_name!r}")
    print(f"  skill_author = {p.skill_author!r}")
    print(f"  lang = {p.lang!r}")
    print(f"  intents:")
    for name, intent in p.intents.items():
        print(f"    - {name} (layer {intent.layer})")
        if intent.slots:
            print(f"        slots: "
                  + ", ".join(f"{s.name}:{s.type}{'?' if s.optional else ''}"
                              for s in intent.slots))
        print(f"        utterances: {intent.utterances}")
        for kind, payload in intent.actions:
            print(f"        action {kind}: {payload!r}")
    return 0


def _cmd_run(args) -> int:
    from eggscript import CliInterpreter

    c = CliInterpreter()
    c.load_eggscript_file(args.file)
    try:
        c.run()
    except KeyboardInterrupt:
        print()
    return 0


def _cmd_compile(args) -> int:
    out = Path(args.output)
    if args.target == "ovos":
        from eggscript import OVOSSkillCompiler

        c = OVOSSkillCompiler()
        c.load_eggscript_file(args.file)
        c.export(str(out))
        print(f"compiled OVOS skill → {out}/")
        print(f"  install:  pip install -e '{out}[test]'")
        print(f"  test:     pytest {out}/tests/")
        return 0
    elif args.target == "cli":
        from eggscript import CliCompiler

        c = CliCompiler()
        c.load_eggscript_file(args.file)
        c.export(str(out))
        print(f"compiled standalone chatbot → {out}/chatbot.py")
        print(f"  run: python {out}/chatbot.py")
        return 0
    else:
        print(f"unknown target: {args.target}", file=sys.stderr)
        return 3


def _cmd_version(_args) -> int:
    from eggscript.version import VERSION_MAJOR, VERSION_MINOR, VERSION_BUILD

    print(f"eggscript {VERSION_MAJOR}.{VERSION_MINOR}.{VERSION_BUILD} "
          f"(language spec v0.2)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="eggscript",
        description="Eggscript toolchain: lint, parse, run, and compile "
                    ".eggscript files.")
    sub = p.add_subparsers(dest="cmd", required=True)

    lp = sub.add_parser("lint", help="static analysis of one or more files")
    lp.add_argument("files", nargs="+")
    lp.add_argument("--warnings-as-errors", "-Werror", action="store_true")
    lp.add_argument("--no-info", action="store_true")
    lp.add_argument("--format", choices=("human", "json"), default="human")
    lp.set_defaults(func=_cmd_lint)

    pp = sub.add_parser("parse", help="parse a script and dump its AST")
    pp.add_argument("file")
    pp.add_argument("--debug", action="store_true")
    pp.set_defaults(func=_cmd_parse)

    rp = sub.add_parser("run", help="run a script in the CLI interpreter")
    rp.add_argument("file")
    rp.set_defaults(func=_cmd_run)

    cp = sub.add_parser("compile", help="compile to an OVOS skill or standalone chatbot")
    cp.add_argument("file")
    cp.add_argument("--target", "-t", choices=("ovos", "cli"), default="ovos")
    cp.add_argument("--output", "-o", required=True,
                    help="output directory (will be created)")
    cp.set_defaults(func=_cmd_compile)

    vp = sub.add_parser("version", help="print version and exit")
    vp.set_defaults(func=_cmd_version)

    return p


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

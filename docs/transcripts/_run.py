"""Regenerate every transcript under docs/transcripts/.

Usage:  python docs/transcripts/_run.py

Each transcript is the exact output of driving ``CliInterpreter`` through
a scripted list of user utterances. Re-run after any parser or interpreter
change to detect regressions; commit the diff alongside the code change.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from eggscript import CliInterpreter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SCRIPTS: dict[str, list[str]] = {
    "hello.eggscript": ["hello world"],
    "dialogs.eggscript": [
        "hello world",
        "how is the weather in lisbon",
        "count to 7",
        "what is the weather like",
        "count to 5",
    ],
    "layers.eggscript": ["tell me about cats", "tell me more"],
    "time.eggscript": ["what time is it", "tell me the time"],
    "coin_flip.eggscript": ["flip a coin", "toss a coin"],
    "parrot.eggscript": ["say hello world", "repeat after me banana"],
    "joke.eggscript": ["tell me a joke", "why", "i do not get it"],
    "math.eggscript": [
        "add 2 and 3",
        "what is 7 plus 4",
        "multiply 6 by 7",
        "divide 10.0 by 4.0",
        "divide 1.0 by 0.0",
    ],
    "guessing_game.eggscript": [
        "play a guessing game",
        "is it 5",
        "is it 8",
        "i give up",
    ],
    "shopping_list.eggscript": [
        "add milk to my list",
        "add bread to my list",
        "what is on my list",
        "remove milk from my list",
        "what is on my list",
        "clear my list",
        "what is on my list",
    ],
    "greet_with_name.eggscript": [
        "hello",
        "hello my name is alice",
        "who am i",
    ],
}


def run(script: str, turns: list[str]) -> str:
    c = CliInterpreter()
    c.load_eggscript_file(os.path.join(ROOT, "example_scripts", script))
    lines = [f"# Transcript: `{script}`\n",
             "Captured by running `CliInterpreter` against scripted utterances. "
             "Reproduce with `python docs/transcripts/_run.py`.\n"]
    for utt in turns:
        intent, slots = c.get_best_intent(utt)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            if intent is not None:
                c.execute_intent(intent, slots)
        out = buf.getvalue().rstrip()
        lines.append(f"**you**: {utt}\n")
        if intent is None:
            lines.append("> (no intent matched)\n")
            continue
        meta = f"_matched_: `{intent.name}`"
        if slots:
            meta += f" — slots: `{slots}`"
        meta += f" — layers: `{c.active_layers}`"
        lines.append(meta + "\n")
        for line in out.splitlines():
            lines.append(f"> {line}")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    out_dir = os.path.join(ROOT, "docs", "transcripts")
    os.makedirs(out_dir, exist_ok=True)
    for script, turns in SCRIPTS.items():
        path = os.path.join(out_dir, script.replace(".eggscript", ".md"))
        with open(path, "w") as f:
            f.write(run(script, turns))
        print(f"wrote {os.path.relpath(path, ROOT)} ({len(turns)} turns)")


if __name__ == "__main__":
    main()

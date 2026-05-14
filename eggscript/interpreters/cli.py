"""CLI interpreter for eggscript v0.2.

Matches user input against intent utterances by compiling each utterance
template into a regex (slots become named groups). Type coercion runs on
matched slot values; coercion failure is treated as a miss. Falls back to
fuzzy match when no regex matches, so demo scripts without slots still work.
"""
from __future__ import annotations

import random
import re
from typing import Optional

from ovos_utils.parse import match_one

from eggscript.parse import EggParser, Intent, Slot


_SLOT_TEMPLATE_RE = re.compile(r"\{([a-z_][a-z0-9_]*)\}")


def _utterance_regex(template: str, slots: list[Slot]) -> re.Pattern:
    by_name = {s.name: s for s in slots}
    parts: list[str] = []
    last = 0
    for m in _SLOT_TEMPLATE_RE.finditer(template):
        parts.append(re.escape(template[last:m.start()]))
        name = m.group(1)
        s = by_name.get(name)
        if s and s.type == "int":
            pat = r"-?\d+"
        elif s and s.type == "float":
            pat = r"-?\d+(?:\.\d+)?"
        else:
            pat = r".+?"
        parts.append(f"(?P<{name}>{pat})")
        last = m.end()
    parts.append(re.escape(template[last:]))
    return re.compile(rf"^{''.join(parts)}$", re.IGNORECASE)


def _coerce(value: str, slot: Slot):
    if slot.type == "int":
        return int(value)
    if slot.type == "float":
        return float(value)
    return value


def _match_intent(utt: str, intent: Intent) -> Optional[dict]:
    for tmpl in intent.utterances:
        rx = _utterance_regex(tmpl, intent.slots)
        m = rx.match(utt.strip())
        if not m:
            continue
        try:
            return {s.name: _coerce(m.group(s.name), s)
                    for s in intent.slots if s.name in m.groupdict()}
        except (ValueError, TypeError):
            continue
    return None


class CliInterpreter(EggParser):
    def __init__(self):
        super().__init__()
        self.active_layers = [1]
        self.session: dict = {}

    @property
    def active_intents(self):
        return [i for i in self.intents.values()
                if i.layer in self.active_layers]

    def get_best_intent(self, utt: str):
        # 1. exact regex match (with slot capture + coercion)
        for intent in self.active_intents:
            slots = _match_intent(utt, intent)
            if slots is not None:
                return intent, slots
        # 2. fuzzy fallback for slot-less intents
        scores = []
        for intent in self.active_intents:
            if intent.slots:
                continue
            score = max((match_one(utt, [u])[1] for u in intent.utterances),
                        default=0.0)
            scores.append((intent, score))
        if not scores:
            return None, {}
        best, _ = max(scores, key=lambda kv: kv[1])
        return best, {}

    def execute_intent(self, intent: Intent, slots: dict):
        scope = {**self.session, **slots}
        for action, payload in intent.actions:
            if action == "speak":
                print("bot:", random.choice(payload).format(**_safe(scope)))
            elif action == "sequence":
                for line in payload:
                    print("bot:", line.format(**_safe(scope)))
            elif action == "enable_layer":
                if int(payload) not in self.active_layers:
                    self.active_layers.append(int(payload))
            elif action == "disable_layer":
                if int(payload) in self.active_layers:
                    self.active_layers.remove(int(payload))
            elif action == "code":
                try:
                    exec(payload, {"scope": scope, "session": self.session})
                except Exception as e:
                    print(f"[eggscript] code block error: {e}")
                    return

    def run(self):
        while True:
            try:
                utt = input("input: ")
            except (EOFError, KeyboardInterrupt):
                print()
                return
            intent, slots = self.get_best_intent(utt)
            if intent is None:
                print("bot: (no matching intent)")
                continue
            self.execute_intent(intent, slots)


class _safe(dict):
    """Dict that renders missing keys as literal {name} instead of raising."""

    def __missing__(self, key):
        return "{" + key + "}"


if __name__ == "__main__":
    from os.path import dirname

    c = CliInterpreter()
    c.load_eggscript_file(
        f"{dirname(dirname(dirname(__file__)))}/example_scripts/hello.eggscript")
    c.run()

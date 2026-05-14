"""Compile an eggscript into a standalone python chatbot."""
from os import makedirs

from eggscript.interpreters.cli import CliInterpreter


TEMPLATE = '''"""Auto-generated chatbot — do not edit by hand."""
import random
import re
from difflib import SequenceMatcher


def fuzzy_match(x, against):
    return SequenceMatcher(None, x, against).ratio()


def utterance_regex(template, slots):
    by_name = {s["name"]: s for s in slots}
    parts, last = [], 0
    for m in re.finditer(r"\\{([a-z_][a-z0-9_]*)\\}", template):
        parts.append(re.escape(template[last:m.start()]))
        name = m.group(1)
        s = by_name.get(name)
        if s and s["type"] == "int":
            pat = r"-?\\d+"
        elif s and s["type"] == "float":
            pat = r"-?\\d+(?:\\.\\d+)?"
        else:
            pat = r".+?"
        parts.append("(?P<" + name + ">" + pat + ")")
        last = m.end()
    parts.append(re.escape(template[last:]))
    return re.compile("^" + "".join(parts) + "$", re.IGNORECASE)


def coerce(value, t):
    if t == "int": return int(value)
    if t == "float": return float(value)
    return value


def match_intent(utt, intent):
    for tmpl in intent["utterances"]:
        rx = utterance_regex(tmpl, intent["slots"])
        m = rx.match(utt.strip())
        if not m:
            continue
        try:
            return {s["name"]: coerce(m.group(s["name"]), s["type"])
                    for s in intent["slots"] if s["name"] in m.groupdict()}
        except (ValueError, TypeError):
            continue
    return None


class _SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


class ChatBot:
    def __init__(self):
        self.active_layers = [1]
        self.session = {}
        self.intents = ##INTENTS##

    @property
    def active_intents(self):
        return [i for i in self.intents.values()
                if i["layer"] in self.active_layers]

    def get_best_intent(self, utt):
        for intent in self.active_intents:
            slots = match_intent(utt, intent)
            if slots is not None:
                return intent, slots
        scored = []
        for intent in self.active_intents:
            if intent["slots"]:
                continue
            score = max((fuzzy_match(utt, u) for u in intent["utterances"]),
                        default=0.0)
            scored.append((intent, score))
        if not scored:
            return None, {}
        best, _ = max(scored, key=lambda kv: kv[1])
        return best, {}

    def execute_intent(self, intent, slots):
        scope = dict(self.session)
        scope.update(slots)
        for action, payload in intent["actions"]:
            if action == "speak":
                print("bot:", random.choice(payload).format_map(_SafeDict(scope)))
            elif action == "sequence":
                for line in payload:
                    print("bot:", line.format_map(_SafeDict(scope)))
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
                    print("[eggscript] code block error:", e)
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


if __name__ == "__main__":
    ChatBot().run()
'''


def _intent_to_dict(intent):
    return {
        "name": intent.name,
        "layer": intent.layer,
        "utterances": intent.utterances,
        "slots": [{"name": s.name, "type": s.type, "optional": s.optional}
                  for s in intent.slots],
        "actions": intent.actions,
    }


class CliCompiler(CliInterpreter):

    def compile(self):
        intent_dict = {name: _intent_to_dict(i)
                       for name, i in self.intents.items()}
        return TEMPLATE.replace("##INTENTS##", repr(intent_dict))

    def export(self, folder):
        makedirs(folder, exist_ok=True)
        with open(f"{folder}/chatbot.py", "w") as f:
            f.write(self.compile())


if __name__ == "__main__":
    from os.path import dirname

    c = CliCompiler()
    c.load_eggscript_file(
        f"{dirname(dirname(dirname(__file__)))}/example_scripts/hello.eggscript")
    c.export("hellobot")

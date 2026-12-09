"""Compile eggscript v0.2 into an OVOS skill package."""
import re
import socket
import textwrap
from datetime import datetime
from os import listdir, makedirs
from os.path import dirname, join

from eggscript.parse import EggParser


class OVOSSkillCompiler(EggParser):
    def __init__(self):
        super().__init__()
        self.skill_name = "Egg Script Skill"
        self.skill_author = socket.gethostname()

    # ---- naming helpers -------------------------------------------------

    @property
    def package_name(self):
        return self.pkg_name or \
            "ovos-" + self.skill_import.lower().replace("_", "-") + "-" + self.skill_author

    @property
    def skill_class(self):
        class_name = self.skill_name.title().replace(" ", "")
        if not class_name.lower().endswith("skill"):
            class_name += "Skill"
        return class_name

    @property
    def skill_import(self):
        return "skill_" + self.skill_name.lower().replace(" ", "_").replace("-", "_")

    @property
    def skill_id(self):
        skill_name = self.skill_name.lower().replace(" ", "-").replace("_", "-")
        author = self.skill_author.lower().replace(" ", "")
        return f"{skill_name}.{author}"

    def get_license_text(self):
        license_path = join(dirname(dirname(__file__)), "licenses")
        license_templates = listdir(license_path)
        license_text = "Copyright (c) {{ year }} {{ organization }}"
        if self.license.lower() + ".txt" in license_templates:
            with open(join(license_path, self.license.lower() + ".txt")) as f:
                license_text = f.read()
        return license_text \
            .replace("{{ year }}", str(datetime.now().year)) \
            .replace("{{ organization }}", self.skill_author)

    # ---- per-intent code emission --------------------------------------

    def _emit_intent(self, intent):
        """Return (handler_decorators, handler_body, dialog_files, intent_files)."""
        handler = intent.name.lower().replace(" ", "_")
        dialog_files = {}
        intent_files = {f"{handler}.intent": list(intent.utterances)}

        body = []
        # session survives across turns, one per OVOS session (spec 8.1);
        # scope starts as {**session, **slot_bindings}
        body.append("session = self._eggscript_session(message)")
        body.append("scope = dict(session)")
        for s in intent.slots:
            default = "None" if s.optional else "''"
            if s.type in ("int", "float"):
                cast = s.type
                zero = "0" if s.type == "int" else "0.0"
                body.append(f"try:")
                body.append(f"    scope[{s.name!r}] = {cast}(message.data.get({s.name!r}, {zero}))")
                body.append(f"except (TypeError, ValueError):")
                body.append(f"    scope[{s.name!r}] = {zero}")
            else:
                body.append(
                    f"scope[{s.name!r}] = message.data.get({s.name!r}, {default})")

        enabled, disabled = [], []
        for action, payload in intent.actions:
            if action == "speak":
                dialog_name = _slugify(payload[0])
                dialog_files[f"{dialog_name}.dialog"] = list(payload)
                refs = sorted({m.group(1)
                               for line in payload
                               for m in re.finditer(r"\{([a-z_][a-z0-9_]*)\}", line)})
                if refs:
                    data = "{" + ", ".join(f"{r!r}: scope.get({r!r}, '')"
                                           for r in refs) + "}"
                    body.append(f"self.speak_dialog({dialog_name!r}, {data})")
                else:
                    body.append(f"self.speak_dialog({dialog_name!r})")
            elif action == "sequence":
                for line in payload:
                    refs = sorted({m.group(1) for m in
                                   re.finditer(r"\{([a-z_][a-z0-9_]*)\}", line)})
                    if refs:
                        body.append(
                            f"self.speak({line!r}.format("
                            + ", ".join(f"{r}=scope.get({r!r}, '')" for r in refs)
                            + "))")
                    else:
                        body.append(f"self.speak({line!r})")
            elif action == "enable_layer":
                enabled.append(payload)
            elif action == "disable_layer":
                disabled.append(payload)
            elif action == "code":
                body.append("# --- user code block ---")
                body.extend(payload.splitlines())
                body.append("# --- end code block ---")

        deco = [f"@layer_intent('{handler}.intent', '{intent.layer}')"]
        for l in enabled:
            deco.append(f"@enables_layer(layer_name='{l}')")
        for l in disabled:
            deco.append(f"@disables_layer(layer_name='{l}')")

        return handler, deco, body, dialog_files, intent_files

    # ---- top-level ------------------------------------------------------

    def compile_intents(self):
        intent_code = []
        dialog_files = {}
        intent_files = {}
        for intent in self.intents.values():
            handler, deco, body, dialogs, intents = self._emit_intent(intent)
            dialog_files.update(dialogs)
            intent_files.update(intents)
            indented_body = textwrap.indent("\n".join(body) or "pass", " " * 8)
            indented_deco = textwrap.indent("\n".join(deco), " " * 4)
            intent_code.append(
                f"\n{indented_deco}\n    def handle_{handler}(self, message):\n{indented_body}"
            )
        return intent_code, dialog_files, intent_files

    def compile(self):
        skill_name = self.skill_name.lower().replace(" ", "-").replace("_", "-")
        intent_code, dialog_files, intent_files = self.compile_intents()
        intent_code = "\n".join(intent_code)
        skill_code = f"""\"\"\"Auto-generated from eggscript — do not edit by hand.\"\"\"
from ovos_bus_client.session import SessionManager
from ovos_workshop.skills import OVOSSkill
from ovos_workshop.decorators import (
    layer_intent, enables_layer, disables_layer, resets_layers,
)


class {self.skill_class}(OVOSSkill):
    def __init__(self, *args, **kwargs):
        # the script's `session` dicts, by OVOS session id (spec 8.1)
        self.session_data = {{}}
        super().__init__(*args, **kwargs)

    def _eggscript_session(self, message):
        # the script's `session` for the conversation this message belongs to
        return self.session_data.setdefault(SessionManager.get(message).session_id, {{}})
{intent_code or '    pass'}


def create_skill():
    return {self.skill_class}()
"""
        pyproject = self._pyproject_toml(skill_name)
        tests = self._ovoscope_tests()
        return {
            "dialogs": dialog_files,
            "intents": intent_files,
            "__init__.py": skill_code,
            "pyproject.toml": pyproject,
            "tests/__init__.py": "",
            f"tests/test_{self.skill_import}.py": tests,
            "LICENSE": self.get_license_text(),
        }

    # ---- packaging ------------------------------------------------------

    def _pyproject_toml(self, skill_name: str) -> str:
        """Emit a PEP 621 pyproject.toml. No setup.py, no MANIFEST.in."""
        def q(s: str) -> str:
            return '"' + (s or "").replace('"', '\\"') + '"'

        return f"""# Auto-generated by eggscript — edit dependencies / classifiers as needed.
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = {q(self.package_name)}
version = {q(self.skill_version)}
description = {q(f"OVOS {skill_name} skill")}
readme = "README.md"
requires-python = ">=3.9"
license = {{ text = {q(self.license or "MIT")} }}
authors = [{{ name = {q(self.skill_author)}, email = {q(self.author_email)} }}]
keywords = ["ovos", "skill", "plugin"]
dependencies = [
    "ovos-workshop",
]

[project.optional-dependencies]
test = ["ovoscope", "pytest"]

[project.urls]
Homepage = {q(self.skill_url or "")}

[project.entry-points."ovos.plugin.skill"]
{self.skill_id} = "{self.skill_import}:{self.skill_class}"

[tool.setuptools]
packages = [{q(self.skill_import)}]
package-dir = {{ {q(self.skill_import)} = "" }}

[tool.setuptools.package-data]
{q(self.skill_import)} = [
    "locale/*",
    "locale/*/*",
    "dialog/*/*",
    "vocab/*/*",
    "ui/*",
    "res/*",
]
"""

    # ---- ovoscope test emission ----------------------------------------

    def _ovoscope_tests(self) -> str:
        """Generate a baseline pytest file using ovoscope's End2EndTest.

        For every (intent, utterance) pair we emit a test that:
          * builds a recognizer_loop:utterance Message with concrete slot
            placeholders;
          * asserts the message sequence ends with an `ovos.utterance.handled`
            for our skill_id;
          * for intents with a deterministic single-dialog speak action,
            asserts the dialog file name in the speak meta.

        Intents that gate behind a layer > 1 are marked `@unittest.skip`
        because they require a prior intent to fire first; the author should
        replace these with a recorded fixture covering the multi-turn flow.

        Intents containing a code block emit a structural-only test (no
        dialog-name assertion) because the speak payload depends on runtime
        state.
        """
        test_methods: list[str] = []
        for intent in self.intents.values():
            for utt_template in intent.utterances:
                test_methods.append(self._one_test(intent, utt_template))

        body = "\n\n".join(test_methods) if test_methods else (
            "    def test_placeholder(self):\n"
            "        self.skipTest('no intents defined')")

        return f'''"""Auto-generated ovoscope end-to-end tests.

Re-record fixtures whenever skill behavior changes:

    from ovoscope import End2EndTest
    test = End2EndTest.from_message(
        message=utterance, skill_ids=[SKILL_ID], timeout=20,
    )
    test.save("tests/fixtures/<name>.json")

Then in the test, load with End2EndTest.from_path(...). The auto-generated
assertions below are a *baseline* — they verify the intent fires and the
skill speaks something, but do not pin specific dialog text.
"""
import unittest

from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovoscope import End2EndTest

SKILL_ID = "{self.skill_id}"


class Test{self.skill_class}(unittest.TestCase):
{body}


if __name__ == "__main__":
    unittest.main()
'''

    def _one_test(self, intent, utt_template: str) -> str:
        """Render a single test method for one (intent, utterance) pair."""
        handler = intent.name.lower().replace(" ", "_")
        utt_slug = _slugify(utt_template)[:40] or "match"
        method_name = f"test_{handler}_{utt_slug}"

        # substitute slot placeholders by declared type
        concrete_utt, slot_data = _materialize_utterance(utt_template, intent.slots)

        has_code = any(k == "code" for k, _ in intent.actions)
        speak_actions = [p for k, p in intent.actions if k == "speak"]
        sequence_actions = [p for k, p in intent.actions if k == "sequence"]

        dialog_meta_assertion = ""
        if (not has_code and len(speak_actions) == 1
                and len(speak_actions[0]) == 1 and not sequence_actions):
            # single deterministic dialog file
            dialog_name = _slugify(speak_actions[0][0])
            dialog_meta_assertion = (
                "        # deterministic single-dialog speak — pin the dialog file\n"
                f"        expected_messages.append(Message(\"speak\",\n"
                f"            data={{\"meta\": {{\"dialog\": \"{dialog_name}\", \"skill\": SKILL_ID}}}},\n"
                f"            context={{\"skill_id\": SKILL_ID}}))\n"
            )
        else:
            dialog_meta_assertion = (
                "        # non-deterministic or code-driven response — assert speak occurred\n"
                "        expected_messages.append(Message(\"speak\",\n"
                "            data={}, context={\"skill_id\": SKILL_ID}))\n"
            )

        skip_decorator = ""
        if intent.layer > 1:
            skip_decorator = (
                f"    @unittest.skip(\"layer-{intent.layer} intent — "
                f"replace with a recorded multi-turn fixture\")\n")

        slot_data_repr = repr(slot_data) if slot_data else "{}"

        return (
            f"{skip_decorator}"
            f"    def {method_name}(self):\n"
            f"        \"\"\"intent '{intent.name}' should match: {concrete_utt!r}\"\"\"\n"
            f"        session = Session(\"test-{handler}\")\n"
            f"        utterance = Message(\n"
            f"            \"recognizer_loop:utterance\",\n"
            f"            {{\"utterances\": [{concrete_utt!r}], \"lang\": \"{self.lang.upper()}\"}},\n"
            f"            {{\"session\": session.serialize(), \"source\": \"A\", \"destination\": \"B\"}},\n"
            f"        )\n"
            f"        expected_messages = [\n"
            f"            utterance,\n"
            f"            Message(f\"{{SKILL_ID}}.activate\", data={{}},\n"
            f"                    context={{\"skill_id\": SKILL_ID}}),\n"
            f"            Message(f\"{{SKILL_ID}}:{handler}.intent\", data={{}},\n"
            f"                    context={{\"skill_id\": SKILL_ID}}),\n"
            f"        ]\n"
            f"{dialog_meta_assertion}"
            f"        expected_messages.append(Message(\"ovos.utterance.handled\",\n"
            f"            data={{}}, context={{\"skill_id\": SKILL_ID}}))\n"
            f"        # slot bindings expected after NLU: {slot_data_repr}\n"
            f"        test = End2EndTest(\n"
            f"            skill_ids=[SKILL_ID],\n"
            f"            source_message=utterance,\n"
            f"            expected_messages=expected_messages,\n"
            f"            ignore_messages=[\n"
            f"                \"ovos.skills.settings_changed\",\n"
            f"                \"mycroft.skill.handler.start\",\n"
            f"                \"mycroft.skill.handler.complete\",\n"
            f"                \"enclosure.active_skill\",\n"
            f"            ],\n"
            f"            test_msg_data=False,  # baseline; tighten after recording\n"
            f"            test_msg_context=False,\n"
            f"            test_routing=False,\n"
            f"            test_message_number=False,\n"
            f"        )\n"
            f"        test.execute(timeout=15)"
        )

    # ---- export --------------------------------------------------------

    def export(self, folder):
        files = self.compile()
        makedirs(folder, exist_ok=True)
        # top-level files
        for name in ("LICENSE", "pyproject.toml", "__init__.py"):
            if files.get(name):
                with open(f"{folder}/{name}", "w") as f:
                    f.write(files[name])
        # tests/
        makedirs(f"{folder}/tests", exist_ok=True)
        for name, content in files.items():
            if name.startswith("tests/"):
                with open(f"{folder}/{name}", "w") as f:
                    f.write(content)
        # dialog / vocab
        makedirs(f"{folder}/dialog/{self.lang}", exist_ok=True)
        for name, utts in files["dialogs"].items():
            with open(join(f"{folder}/dialog/{self.lang}", name), "w") as f:
                f.write("\n".join(utts))
        makedirs(f"{folder}/vocab/{self.lang}", exist_ok=True)
        for name, utts in files["intents"].items():
            with open(join(f"{folder}/vocab/{self.lang}", name), "w") as f:
                f.write("\n".join(utts))


_PLACEHOLDER_BY_TYPE = {"str": "test", "int": "42", "float": "3.14"}


def _materialize_utterance(template: str, slots):
    """Replace {name[:type][?]}-style slots with concrete sample values.

    Returns (rendered_string, slot_bindings_dict). The bindings dict mirrors
    what the NLU would put in message.data after a successful match.
    """
    by_name = {s.name: s for s in slots}
    bindings = {}

    def repl(m):
        name = m.group(1)
        s = by_name.get(name)
        value = _PLACEHOLDER_BY_TYPE.get(s.type if s else "str", "test")
        bindings[name] = int(value) if s and s.type == "int" else (
            float(value) if s and s.type == "float" else value)
        return value

    rendered = re.sub(r"\{([a-z_][a-z0-9_]*)\}", repl, template)
    return rendered, bindings


def _slugify(text):
    return re.sub(r"[^0-9a-zA-Z]+", " ", text).lower().strip().replace(" ", "_")


if __name__ == "__main__":
    c = OVOSSkillCompiler()
    c.load_eggscript_file(
        f"{dirname(dirname(dirname(__file__)))}/example_scripts/dialogs.eggscript")
    print(c.compile()["__init__.py"])

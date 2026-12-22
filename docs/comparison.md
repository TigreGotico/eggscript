# Eggscript or a hand-written skill
<!-- agent-hint
covers: when to use Eggscript
source: eggscript/compilers/skills.py, eggscript/interpreters/cli.py
generated: no
verify: python3 -c "from eggscript import CliInterpreter as C, OVOSSkillCompiler as S;c=S();c.load_eggscript_file('example_scripts/hello.eggscript');f=c.compile();assert f['intents'] and f['dialogs'] and 'pyproject.toml' in f and 'setup.py' not in f"
see: spec/language.md
-->

Use this page to decide if Eggscript fits your skill. Eggscript is **not** an NLU engine. It writes an OVOS skill without the OVOS boilerplate, and the OVOS host still matches the `.intent` files.

## Use Eggscript when…

- You want a working skill in minutes, not hours.
- The skill is a dialog: the user says X and the bot says Y or Z, with optional slots and some Python.
- You want a single source file you can hand to a non-programmer.
- You want OVOS layer-intents without the decorator stack.

## Don't use Eggscript when…

- You need fine-grained control over the OVOS bus, GUI, audio, or skill
  lifecycle hooks (`initialize`, `shutdown`, settings, scheduled events).
  Eggscript generates a class. Extend it, or write the skill by hand.
- The skill is fundamentally an integration (calendar sync, smart-home
  bridge) where utterances are 5% of the code.
- You need fallback intents, common QA, or conversational AI features that
  aren't in the language spec.

## Compared to writing a padatious skill by hand

| Concern                   | Hand-written OVOS skill                          | Eggscript                                      |
|---------------------------|--------------------------------------------------|------------------------------------------------|
| Files to maintain         | `__init__.py`, `vocab/*.intent`, `dialog/*.dialog`, packaging file | one `.eggscript` file |
| Adding an intent          | new handler + intent file + dialog file + decorator | one `# intent` block                     |
| Slot capture              | `@intent_handler('weather.intent'); message.data['location']` | declare in `+`, reference in `-`     |
| Multi-turn / layers       | `@layer_intent('x.intent', '2'); @enables_layer('2')` | `@layer 2`, `@enable 2`                 |
| Test boilerplate          | write tests from scratch                         | every `+` utterance gets a generated ovoscope test, with [limits](tutorial.md#7-compile-to-an-ovos-skill) |
| Package files             | hand-written packaging                           | generated PEP 621 `pyproject.toml`             |

## Compared to padatious `.intent` files alone

An `.intent` file says **what to match**, not what the skill **does**. A script says both, and the compiler writes the `.intent` files.

## Compared to a fully-managed conversational platform

If you've used Rasa, DialogFlow, or similar:

- Eggscript has **no entity recognizer, no ML model, no training**. In the
  interpreter, slots are regular expression captures with type conversion. To tune matching, edit the
  `.intent` files after you compile, or change the OVOS pipeline.
- Eggscript has **no story management / state tracker** beyond layers and
  the `session` dict. For a larger flow, write a state machine in
  a code block.
- Eggscript has **no hosted runtime**. The output is a normal OVOS skill
  package and runs inside an OVOS install.

## The "graduate" path

Compiled skills are normal Python packages. You can:

1. Use Eggscript to scaffold the initial skill.
2. Stop regenerating from the `.eggscript` and hand-edit the output.
3. Delete the `.eggscript` and never look back.

You can also skip the compile step and run the script with `eggscript run`, for a demo or a prototype.

---
[← Debugging](debugging.md) · [Home](index.md) · [Language specification →](spec/language.md)

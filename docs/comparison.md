# Eggscript vs. writing the skill directly

Eggscript is **not** an NLU. It's a way to write an OVOS skill without
typing the OVOS boilerplate. The NLU at runtime is still whatever the OVOS
host gives you (Adapt / Padatious / regex). Use this page to decide whether
Eggscript is the right tool.

## Use Eggscript when…

- You want a working skill in minutes, not hours.
- The skill is dialog-shaped: "user says X → bot says one of Y, Z" with
  optional slots and maybe a Python helper in the middle.
- You want a single source file you can hand to a non-programmer.
- You want OVOS layer-intents without the decorator stack.

## Don't use Eggscript when…

- You need fine-grained control over the OVOS bus, GUI, audio, or skill
  lifecycle hooks (`initialize`, `shutdown`, settings, scheduled events).
  Eggscript generates a class — extend it, or just write the skill by hand.
- The skill is fundamentally an integration (calendar sync, smart-home
  bridge) where utterances are 5% of the code.
- You need fallback intents, common QA, or conversational AI features that
  aren't in the language spec.

## Compared to writing a padatious skill by hand

| Concern                   | Hand-written OVOS skill                          | Eggscript                                      |
|---------------------------|--------------------------------------------------|------------------------------------------------|
| Files to maintain         | `__init__.py`, `vocab/*.intent`, `dialog/*.dialog`, `setup.py` | one `.eggscript` file |
| Adding an intent          | new handler + intent file + dialog file + decorator | one `# intent` block                     |
| Slot capture              | `@intent_handler('weather.intent'); message.data['location']` | declare in `+`, reference in `-`     |
| Multi-turn / layers       | `@layer_intent('x.intent', '2'); @enables_layer('2')` | `@layer 2`, `@enable 2`                 |
| Test boilerplate          | write tests from scratch                         | every `+` utterance gets a baseline ovoscope test |
| Package files             | hand-written `setup.py` + `MANIFEST.in`          | generated PEP 621 `pyproject.toml`             |

## Compared to padatious `.intent` files alone

Padatious intent files describe **what to match**. They don't describe what
the skill **does**. Eggscript covers both — and emits padatious-compatible
`.intent` files as a side effect, so the OVOS NLU still does the matching at
runtime.

## Compared to a fully-managed conversational platform

If you've used Rasa, DialogFlow, or similar:

- Eggscript has **no entity recognizer, no ML model, no training**. Slots
  are regex captures with type coercion. For richer NLU, hand-edit the
  `.intent` files after compilation, or replace the OVOS pipeline.
- Eggscript has **no story management / state tracker** beyond layers and
  the `session` dict. For DAG-shaped flows, write a Python state machine in
  a code block.
- Eggscript has **no hosted runtime**. The output is a normal OVOS skill
  package and runs inside an OVOS install.

## The "graduate" path

Compiled skills are normal Python packages. You can:

1. Use Eggscript to scaffold the initial skill.
2. Stop regenerating from the `.eggscript` and hand-edit the output.
3. Delete the `.eggscript` and never look back.

Or never compile at all. The `CliInterpreter` is enough for chatbots,
classroom demos, and prototyping. Eggscript is a tool, not a runtime.

---
[← Debugging](debugging.md) · [Home](../README.md)

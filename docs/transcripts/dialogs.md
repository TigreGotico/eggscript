# Transcript: `dialogs.eggscript`

Captured by running `CliInterpreter` against scripted utterances. Reproduce with `python docs/transcripts/_run.py`.

**you**: hello world

_matched_: `hello world` — layers: `[1]`

> bot: hello world

**you**: how is the weather in lisbon

_matched_: `weather in location` — slots: `{'location': 'lisbon'}` — layers: `[1]`

> bot: how am i supposed to know the weather in lisbon

**you**: count to 7

_matched_: `typed slot` — slots: `{'n': 7}` — layers: `[1]`

> bot: counting to 7

**you**: what is the weather like

_matched_: `weather` — layers: `[1]`

> bot: i do not know how to check the weather

**you**: count to 5

_matched_: `typed slot` — slots: `{'n': 5}` — layers: `[1]`

> bot: counting to 5


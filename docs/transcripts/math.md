# Transcript: `math.eggscript`

Captured by running `CliInterpreter` against scripted utterances. Reproduce with `python docs/transcripts/_run.py`.

**you**: add 2 and 3

_matched_: `add` — slots: `{'a': 2, 'b': 3}` — layers: `[1]`

> bot: 2 plus 3 is 5

**you**: what is 7 plus 4

_matched_: `add` — slots: `{'a': 7, 'b': 4}` — layers: `[1]`

> bot: the answer is 11

**you**: multiply 6 by 7

_matched_: `multiply` — slots: `{'a': 6, 'b': 7}` — layers: `[1]`

> bot: 6 times 7 is 42

**you**: divide 10.0 by 4.0

_matched_: `divide` — slots: `{'a': 10.0, 'b': 4.0}` — layers: `[1]`

> bot: 10.0 divided by 4.0 is 2.5

**you**: divide 1.0 by 0.0

_matched_: `divide` — slots: `{'a': 1.0, 'b': 0.0}` — layers: `[1]`

> bot: 1.0 divided by 0.0 is undefined


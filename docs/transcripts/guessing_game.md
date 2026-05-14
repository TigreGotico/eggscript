# Transcript: `guessing_game.eggscript`

Captured by running `CliInterpreter` against scripted utterances. Reproduce with `python docs/transcripts/_run.py`.

**you**: play a guessing game

_matched_: `start game` — layers: `[1, 2]`

> bot: i am thinking of a number between 1 and 10

**you**: is it 5

_matched_: `guess` — slots: `{'n': 5}` — layers: `[1, 2]`

> bot: higher

**you**: is it 8

_matched_: `guess` — slots: `{'n': 8}` — layers: `[1, 2]`

> bot: lower

**you**: i give up

_matched_: `give up` — layers: `[1]`

> bot: the number was 6


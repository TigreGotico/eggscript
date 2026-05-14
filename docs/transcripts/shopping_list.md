# Transcript: `shopping_list.eggscript`

Captured by running `CliInterpreter` against scripted utterances. Reproduce with `python docs/transcripts/_run.py`.

**you**: add milk to my list

_matched_: `add item` — slots: `{'item': 'milk'}` — layers: `[1]`

> bot: added milk — 1 items now

**you**: add bread to my list

_matched_: `add item` — slots: `{'item': 'bread'}` — layers: `[1]`

> bot: added bread — 2 items now

**you**: what is on my list

_matched_: `read list` — layers: `[1]`

> bot: you have milk, bread

**you**: remove milk from my list

_matched_: `remove item` — slots: `{'item': 'milk'}` — layers: `[1]`

> bot: removed milk

**you**: what is on my list

_matched_: `read list` — layers: `[1]`

> bot: you have bread

**you**: clear my list

_matched_: `clear list` — layers: `[1]`

> bot: list cleared

**you**: what is on my list

_matched_: `read list` — layers: `[1]`

> bot: you have nothing


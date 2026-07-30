# Cookbook

Patterns to copy. Every recipe has a runnable example under
`example_scripts/`, and a captured transcript under `docs/transcripts/`.

## Multiple training phrases, one response

```eggscript
# weather
+ what is the weather like
+ how is the weather
+ how does it look outside
- i do not know how to check the weather
```

Three utterances, one dialog. → `example_scripts/dialogs.eggscript`,
`docs/transcripts/dialogs.md`.

## Random response from a pool (`-` alternates)

```eggscript
# greet
+ hello
- hi
- hello there
- howdy
```

Sibling `-` lines are alternates; the runtime picks one at random.

## Multiple ordered responses (`>` sequence)

```eggscript
# count to five
+ count to five
> 1
> 2
> 3
> 4
> 5
```

Every `>` line is spoken, in order, in one turn.

## Capturing a slot

```eggscript
# echo
+ say {phrase}
- {phrase}
```

→ `example_scripts/parrot.eggscript`.

## Typed slots with arithmetic

```eggscript
# add
+ add {a:int} and {b:int}
```
scope["result"] = scope["a"] + scope["b"]
```
- {a} plus {b} is {result}
```

`{a:int}` makes the slot pattern `-?\d+` and coerces to a Python `int`.
Non-numeric input simply doesn't match this intent. → `example_scripts/math.eggscript`.

## Remembering across turns (`session`)

```eggscript
# remember name
+ my name is {name}
```
session["name"] = scope["name"]
```
- got it, {name}

# recall name
+ who am i
```
scope["known"] = session.get("name")
```
- you told me your name was {known}
```

`session` is a dict that survives across turns. → `example_scripts/greet_with_name.eggscript`.

## Mutating a list across turns

```eggscript
# add item
+ add {item} to my list
```
session.setdefault("items", []).append(scope["item"])
scope["count"] = len(session["items"])
```
- added {item} — {count} items now
```

→ `example_scripts/shopping_list.eggscript`.

## Branching responses from a code block

```eggscript
# divide
+ divide {a:float} by {b:float}
```
if scope["b"] == 0:
    scope["result"] = "undefined"
else:
    scope["result"] = round(scope["a"] / scope["b"], 4)
```
- {a} divided by {b} is {result}
```

The code block can write whatever string makes sense; the `-` line just
interpolates it. → `example_scripts/math.eggscript`.

## Multi-turn conversation (layers)

```eggscript
# start
+ play a guessing game
```
import random
session["secret"] = random.randint(1, 10)
```
- pick a number between 1 and 10
@enable 2

@layer 2
# guess
+ is it {n:int}
```
if scope["n"] == session["secret"]:
    scope["verdict"] = "correct"
else:
    scope["verdict"] = "wrong"
```
- {verdict}
```

The `@enable 2` action turns on layer 2 when "play a guessing game" fires;
until then `is it 5` cannot match. → `example_scripts/guessing_game.eggscript`.

## Random choice without bias toward `-` alternates

```eggscript
# coin
+ flip a coin
```
import random
scope["side"] = random.choice(["heads", "tails"])
```
- it landed on {side}
```

`-` alternates pick a *line*; if you want to pick a value and then render it,
do that in the code block. → `example_scripts/coin_flip.eggscript`.

## Calling external APIs

```eggscript
# weather
+ how is the weather in {city}
```
import requests
r = requests.get(f"https://wttr.in/{scope['city']}?format=%t")
scope["temp"] = r.text.strip()
```
- it is {temp} in {city}
```

`scope[...]` and `session[...]` are the entire interface between Python and
the dialog layer.

## Optional slots

```eggscript
# greet maybe by name
+ hello
+ hello my name is {name?}
- hello {name}
```

If `{name?}` doesn't bind, it renders as `{name}` literally. Use a code
block if you want a fallback ("hello stranger").

## Speaking and then acting

```eggscript
# bye
+ goodbye
- see you later
```
import sys
sys.exit(0)
```
```

Actions execute in source order. The `-` line runs first, then the code
block.

## Disabling a layer when you're done

```eggscript
@layer 2
# yes
+ yes
- ok, doing it
@disable 2

@layer 2
# no
+ no
- ok, cancelled
@disable 2
```

Both branches turn layer 2 back off so subsequent input falls through to
layer-1 intents. → `example_scripts/joke.eggscript`.

---
[← Language reference](language-reference.md) · [Home](../README.md) · [Debugging →](debugging.md)

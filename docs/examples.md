# Examples
<!-- agent-hint
covers: what each script in example_scripts/ does
source: example_scripts/, eggscript/interpreters/cli.py
generated: no
verify: python3 -c "import re,io,sys,random;from eggscript import CliInterpreter as C;g=lambda c,x:(a:=c.get_best_intent(x),setattr(sys,'stdout',b:=io.StringIO()),a[0] and c.execute_intent(*a),setattr(sys,'stdout',sys.__stdout__),'input: '+x+chr(10)+('intent: %s, slots: %s, layers: %s'%(a[0].name,a[1],c.active_layers) if a[0] else 'intent: none')+chr(10)+b.getvalue())[-1];run=lambda n,u:(random.seed(0),c:=C(),c.load_eggscript_file('example_scripts/'+n+'.eggscript'),''.join(g(c,x) for x in u))[-1];p=re.findall(r'(?ms)^## (\w+)\n(?:(?!^## ).)*?^\x60{3}text\n(.*?)^\x60{3}',open('docs/examples.md').read());assert len(p)==11 and all(run(n,re.findall(r'(?m)^input: (.*)',t))==t for n,t in p if n!='time')"
see: debugging.md
-->

Each section describes one script of `example_scripts/`, most of them with a run in the interpreter. An `intent:` line shows the matched intent, its slots and the active layers after the turn. `eggscript run` does not print that line. The runs use the random seed 0, so your replies can differ where a script picks at random.

## hello

The minimum script, with a code block that prints to the terminal.

```text
input: hello world
intent: hello world, slots: {}, layers: [1]
bot: hello world
python code!
```

## dialogs

Alternates, sequences and typed slots.

```text
input: hello world
intent: hello world, slots: {}, layers: [1]
bot: hello world
input: how is the weather in lisbon
intent: weather in location, slots: {'location': 'lisbon'}, layers: [1]
bot: how am i supposed to know the weather in lisbon
input: count to 7
intent: typed slot, slots: {'n': 7}, layers: [1]
bot: counting to 7
input: what is the weather like
intent: weather, slots: {}, layers: [1]
bot: stick your head out of the window and check for yourself
input: count to 5
intent: typed slot, slots: {'n': 5}, layers: [1]
bot: counting to 5
```

## layers

Layer gating with `@enable` and `@disable`.

```text
input: tell me about cats
intent: tell me about, slots: {'thing': 'cats'}, layers: [1, 2]
bot: cats exists
input: tell me more
intent: tell me more, slots: {}, layers: [1]
bot: i do not know more
```

## time

A code block that reads the clock. The reply depends on the time of the run.

```text
input: what time is it
intent: what time is it, slots: {}, layers: [1]
bot: the time is 18:31
input: tell me the time
intent: what time is it, slots: {}, layers: [1]
bot: the time is 18:31
```

## coin_flip

`random.choice` into a `scope` variable.

```text
input: flip a coin
intent: flip a coin, slots: {}, layers: [1]
bot: it landed on tails
input: toss a coin
intent: flip a coin, slots: {}, layers: [1]
bot: it landed on heads
```

## parrot

Capture a slot and say it back.

```text
input: say hello world
intent: repeat, slots: {'phrase': 'hello world'}, layers: [1]
bot: you said hello world
input: repeat after me banana
intent: repeat, slots: {'phrase': 'banana'}, layers: [1]
bot: you said banana
```

## joke

Two follow-up intents in layer 2.

```text
input: tell me a joke
intent: tell joke, slots: {}, layers: [1, 2]
bot: why did the chicken cross the road
input: why
intent: punchline, slots: {}, layers: [1]
bot: to get to the other side
input: i do not get it
intent: tell joke, slots: {}, layers: [1, 2]
bot: why did the chicken cross the road
```

## math

Typed `int` and `float` slots, arithmetic and a divide-by-zero branch.

```text
input: add 2 and 3
intent: add, slots: {'a': 2, 'b': 3}, layers: [1]
bot: the answer is 5
input: what is 7 plus 4
intent: add, slots: {'a': 7, 'b': 4}, layers: [1]
bot: the answer is 11
input: multiply 6 by 7
intent: multiply, slots: {'a': 6, 'b': 7}, layers: [1]
bot: 6 times 7 is 42
input: divide 10.0 by 4.0
intent: divide, slots: {'a': 10.0, 'b': 4.0}, layers: [1]
bot: 10.0 divided by 4.0 is 2.5
input: divide 1.0 by 0.0
intent: divide, slots: {'a': 1.0, 'b': 0.0}, layers: [1]
bot: 1.0 divided by 0.0 is undefined
```

## guessing_game

`session` state across turns, and a layer toggle.

```text
input: play a guessing game
intent: start game, slots: {}, layers: [1, 2]
bot: i am thinking of a number between 1 and 10
input: is it 5
intent: guess, slots: {'n': 5}, layers: [1, 2]
bot: higher
input: is it 8
intent: guess, slots: {'n': 8}, layers: [1, 2]
bot: lower
input: i give up
intent: give up, slots: {}, layers: [1]
bot: the number was 7
```

## shopping_list

A `session` list that changes across turns.

```text
input: add milk to my list
intent: add item, slots: {'item': 'milk'}, layers: [1]
bot: added milk — 1 items now
input: add bread to my list
intent: add item, slots: {'item': 'bread'}, layers: [1]
bot: added bread — 2 items now
input: what is on my list
intent: read list, slots: {}, layers: [1]
bot: you have milk, bread
input: remove milk from my list
intent: remove item, slots: {'item': 'milk'}, layers: [1]
bot: removed milk
input: what is on my list
intent: read list, slots: {}, layers: [1]
bot: you have bread
input: clear my list
intent: clear list, slots: {}, layers: [1]
bot: list cleared
input: what is on my list
intent: read list, slots: {}, layers: [1]
bot: you have nothing
```

## greet_with_name

A name that `session` keeps and a later turn reads.

```text
input: hello
intent: greet, slots: {}, layers: [1]
bot: hi friend
input: hello my name is alice
intent: greet by name, slots: {'name': 'alice'}, layers: [1]
bot: hello alice
input: who am i
intent: who am i, slots: {}, layers: [1]
bot: you told me your name was alice
```

## Run or compile an example

From the root of the clone:

```bash
eggscript run example_scripts/math.eggscript
python example_scripts/run_chatbot.py      # runs dialogs.eggscript
python example_scripts/compile_chatbot.py  # writes bot/chatbot.py from hello.eggscript
python example_scripts/compile_mycroft.py  # writes the OVOS skill myskill/ from layers.eggscript
```

---
[← Cookbook](cookbook.md) · [Home](index.md) · [Debugging →](debugging.md)

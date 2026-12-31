titulo: The same game, two models: the difference was not the size, it was that one checks itself before delivering
titulo_seo: Two models, the same game: one checks itself
fecha: 2026-11-27
resumen: We asked two local models to write a game, and the one who judged whether it could be played was a person with hands, not a bench. One delivered an arcade that works; the other, something that freezes on its own. The cause is in one line of code, and the same story repeated later with three tasks measured eighteen times.
tema: measurements

There is one thing that no test bench can judge: **whether a game can be played**. You can check that the file exists, that the JavaScript has no syntax errors, that it responds. None of that says whether the character runs or whether the ship stays stuck in the air.

So the test was this: **a local model was asked to write a game, and the one who decided whether it was any good was the person who played it.** With their hands and without looking at the code first. That verdict is the only one in this story that no tool signs.

This article tells what happened, what was measured afterwards so as not to stay in the anecdote, and what it is that **cannot** be concluded from here.

## The two games

Same brief, two different engines, the same machine:

| | `Qwen3.8-27B QUASAR` (4 bits) | `qwen2.5:14b` |
|---|---|---|
| what it delivered | `11.101` bytes, `444` lines | `6.003` bytes, `186` lines |
| does its code compile? | yes (`node --check`) | yes (`node --check`) |
| how the loop beats | `requestAnimationFrame` | `setTimeout(gameLoop, 20)` |
| time delta | `performance.now()`, `dt = t - ultimoTiempo` | **none** |
| and also | `if (dt > 100) dt = 100;` — *«avoids big jumps when coming back to the tab»* | nothing |

The verdict, as it was dictated after playing the two, without having read a line:

> **«Defensa orbital plays very well, the defender runs fast and shoots well; the other one sticks, it is slow and it freezes. The `27B` game is very good»**

(Dictated aloud: the dictation wrote «se paga», and it is **«se pega»** — "it sticks". He corrected it when he read this article before publishing it, and the correction goes inside because the fault was not his, it was the ear of the machine that transcribed.)

And the cause is not an opinion: **it is in how the loop beats.**

**`setTimeout(gameLoop, 20)` is not a clock.** It is "tell me again in 20 ms", and the browser can take longer. And since the next round is asked for **after** doing the work, the delay **adds up**: the game slows itself down. After a few seconds, the ship moves in jerks and then stops.

**And without a time delta, everything moves "per frame".** If the browser gives fewer rounds, the game goes slower. **The speed of the game ends up depending on the machine and not on the game.**

`requestAnimationFrame` is the opposite: the browser calls **when it is time to paint** —some sixty times a second, more on fast screens— and with `dt` the movement is the same on any machine. The cap of `100` ms is the detail that finishes it off: if you come back to the tab after a while, the character does not appear on the other side of the screen.

**One model wrote a game that holds up to you leaving it and coming back. The other wrote one that freezes in the first game.** And both of their codes pass the syntax check: `node --check` accepts the one of the `27B` (`8.821` bytes of JavaScript) and the one of the `14B` (`5.574`). **Syntax does not tell a game from a poster.**

## So as not to stay in the anecdote: the 3×3 bench

An anecdote is worth nothing. That same small hours, a bench was put together with **three tasks, three passes and the two engines**: eighteen passes, from `00:01:45` to `00:11:40`, **at home and with zero cloud tokens**.

| Task | PASS criterion, checked by the bench |
|---|---|
| **A · create a game** | `juego.html` exists and the JavaScript passes `node --check` |
| **B · compute five figures** | the five match the ones the bench computes |
| **C · fix a bug** | `test_suma.py` green without the model touching it |

And who decides PASS or FAIL is **the bench**, not the model.

| engine | PASS | FAIL | wrong tools | checked itself |
|---|---:|---:|---:|---|
| `Qwen3.8-27B` | **9** | **0** | **0** | **9 of 9** |
| `qwen2.5:14b` | 8 | **1** | 3 | 5 of 9 |

The only FAIL of the eighteen passes was from the `14B`: in task A, pass 2, **it did not deliver the file**.

| task | 27B, seconds p1·p2·p3 · median | 14B, seconds p1·p2·p3 · median |
|---|---|---|
| A · create a game | `55 · 54 · 55` · **`54,6`** | `794 · 34 · 46` · **`45,6`** |
| B · five figures | `6 · 8 · 8` · **`8,0`** | `65 · 44 · 66` · **`65,1`** |
| C · fix the bug | `6 · 5 · 6` · **`5,7`** | `28 · 17 · 28` · **`27,6`** |

And why the median goes and not the mean, which is what almost got published wrong: with three passes, the mean hides exactly what has to be seen. `794 · 34 · 46` gives a mean of `291` seconds and a median of `45,6`. **The mean counts the irregularity as slowness; the median hides it.** That is why the three figures go, one by one, and each one takes their own.

## The shape of what was delivered, which the bench does not judge

Here is the part that the word PASS does not tell. In the long task, what each engine delivered:

| engine | pass | bytes | lines | canvas | keys | loops | points |
|---|---|---:|---:|---:|---:|---:|---:|
| `27B` | 1 | 11,280 | 487 | 1 | 2 | 1 | 20 |
| `27B` | 2 | 11,076 | 445 | 1 | 2 | 2 | 9 |
| `27B` | 3 | 11,739 | 453 | 1 | 2 | 1 | 15 |
| `14B` | 1 | 7,781 | 221 | 1 | 1 | 1 | 8 |
| `14B` | 2 | — | — | — | — | — | — |
| `14B` | 3 | **2,086** | **1** | 1 | 1 | 2 | **4** |

A two-kilobyte file written in **one line** came out **PASS**: the JavaScript had no syntax errors. That is why the table is here, next to it. **PASS means the file exists and compiles, not that the game exists.**

## What this bench **cannot** say

- **It does not measure whether the game is pretty or whether it can be played.** That was done by a person, with their hands, and cannot be repeated with a script.
- **Nine passes were set aside, not deleted.** They returned `503` because the `14B` was still occupying `23,4` GiB of card memory and the `27B` had no room to load. **They were not failures of the models: they were failures of the bench.** They are kept apart and they are declared here.
- **Task A is admittedly weak.** It checks that the file exists and that its syntax is valid, and nothing more. Tasks B and C are hard proof: the truth is computed by the bench and the tests are run by the bench.
- **It is not a ranking of models.** It is two engines, one machine and three passes. With another `quant`, another card or more passes, the numbers would move. **What can be stated is what was measured, with these versions and this day.**

## And what can be said without exaggerating

**The small model is not stupid.** In the short tasks it got all three right: **it knows the brief.** Where it sinks is in the long one: it delivered a one-line file, or none, or one that freezes.

**The difference between these two was not the size: it was that one reads itself before signing.** The `27B` checked itself all nine times, and its third check in the game task was not of syntax but **of behaviour**: it simulated the flight of the bullet up to the impact. From there came a loop that holds up to you leaving it and coming back. **A model that checks itself delivers something that can be played; one that does not delivers something that compiles.**

That is not said by any table of `PASS`. It was said by a person playing twice.

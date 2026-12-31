titulo: Ollama throws away half the context window when it truncates, and doesn't say how much it threw away
titulo_seo: Ollama truncates the context and doesn't say how much it threw away
fecha: 2026-11-19
resumen: Four combinations of version and configuration, and all four give the same number. Measured: when the text doesn't fit, the truncation cuts at half the window and leaves the other half empty. With 16,384 tokens you're left with 8,192. The cut takes the START of the document, and on the native endpoint it gives no warning, not even in the latest version.

I'll start with what hurts most, because the truncation isn't the serious part.

We gave a model a long document and it answered:

> "I've read the Mesa, the Workshop, the open pending items…"

**It hadn't read them.** The server had handed it half a window of text and didn't tell anyone. Not the model, not me.

## The measurement, which fits in one table

Same document, same question, same machine. The only thing that changes is the Ollama version and the context size. What we look at is `prompt_eval_count`: **the tokens the server says it processed. That number can't lie, because the server is the one counting it.**

A document of `300.000` characters, model `qwen2.5:3b`, through the native endpoint (`/api/chat`):

| version | requested context | read | warned? | what happened |
|---|---|---|---|---|
| `0.34.1` | default | **16,386** | **no** | it kept the END |
| `0.34.1` | `32.768` | **16,386** | **no** | it kept the END |
| `0.40.16` | default | **16,386** | **no** | it kept the END |
| `0.40.16` | `32.768` | **16,386** | **no** | it kept the END |

**Four combinations. The same number. And none of them warns.**

**And doubling the document doesn't move it by a single token:** with the `27B`, going from `300.000` to `600.000` characters still gave **`16.386`**. That's not a model falling short: **it's a server cutting the text.**

## The rule behind it: truncation THROWS AWAY HALF

**And here I have to correct myself, because the first thing I wrote in this article was false.** I wrote that the prompt budget is half the window. **It isn't that.** The budget is the **whole** window; what truncation does is **leave half of it unused**.

**The proof, with `truncate: false`, which is when the engine doesn't truncate and says what there is.** I fed in a text of `14.030` tokens and asked for the limit at each window size. The error returns two numbers: the prompt tokens and the window size:

| `num_ctx` | what the engine says |
|---|---|
| `1.024` | prompt `14.030` · window `1.024` |
| `2.048` | prompt `14.030` · window `2.048` |
| `4.096` | prompt `14.030` · window `4.096` |
| `8.192` | prompt `14.030` · window `8.192` |

**The window is the one you asked for, exactly. There is no half.** If the prompt fits, it fits.

**Now with the default behavior, the one nobody touches.** Same text, same window, and I look at how many tokens actually got in:

| `num_ctx` | went into the prompt | of the window |
|---|---|---|
| `4.096` | **2,050** | `50 %` |
| `8.192` | **4,098** | `50 %` |
| `16.384` | **14,030** | `86 %` — **the whole text** |

**The third row is the one that explains everything.** When the text **fits**, it goes in **whole**. The half is not a ceiling of the model or a memory limit: **it's what's left when truncation cuts, and it cuts at the middle of the window, not at the end of it.**

**⇒ And that's worse than what I had written.** It's not that they give you half a window: it's that **when the text doesn't fit, they throw away more than they should and leave half the window empty**. With a window of `16.384` tokens you're left with `8.192` and **nobody uses the other `8.192`** — not the prompt, which is cut, and not the response, which occupies a few lines.

**What I HAVE NOT measured, and I say so:** I don't know whether that reservation of half depends on how much the model is allowed to generate. I tried by moving the response limit and the model got tangled repeating itself and aborted before giving me the number. **It's still pending, and I don't count it as known.**

**The two extra tokens** *(`2.050` in `4.096`, `4.098` in `8.192`)* are constant, and I don't know where they come from: probably the ones the conversation template adds. **I don't count that as known either.**

## And they take the HALF THAT HURTS MOST: the beginning

**I measured this by asking, not by assuming.** A document with a different word on the first line and another on the last:

- **We ask about the one at the START** → it answers with a line of filler. **It didn't find it.**
- **We ask about the one at the END** → it answers the exact word. **It did find it.**

**⇒ the cut takes the header and keeps the end.**

**⇒ if you send the instructions at the start of a long document, it loses them. And it answers you with confidence about the end, which is the only part that reached it.**

## The two endpoints don't behave the same

Ollama has two ways of talking to it: its own (`/api/chat`) and the OpenAI-compatible one (`/v1/responses`).

**In the latest version, the OpenAI one already warns:**

> `request (94292 tokens) exceeds the available context size (32768 tokens), try increasing it`

**And in the previous one, the same request through the same endpoint returned `status: completed`, with no error and no content.** **Silence with a success label.**

**But on the native endpoint, `0.40.16` still stays quiet.** **⇒ if your client uses `/api/chat`, updating Ollama fixes nothing for you.**

**⇒ and this fits what the `09-11` release notes say: what was fixed was `/v1/responses`, not the engine.**

## Why this is worse than ordinary truncation

An honest truncation returns an error, or warns you, or tells you "it doesn't fit". You can handle that.

**This doesn't.** The request finishes fine, the model answers with confidence, and **nobody in the chain knows that half a document is missing**. If you ask it about what was lost, **it will make it up with the same face as if it had read it**, because for the model it doesn't exist.

It's not that the model hallucinates. **It's that it was lied to first.**

## The correction this article owes

**On November 17 I published the first version of this text with the figure `65.538`, attributed to Ollama. It was false.** An Ollama maintainer took it apart within hours. I went to my logs and it was written there: the results file from that run is called `qwen27_llamacpp_8099.jsonl`. **It was `llama.cpp` on port 8099, not Ollama.**

**The methodological error was one of those that repeat, so I'm writing it down:** I set the log title myself at the start of the experiment, and when I changed engines I didn't fix it. **Then I read my own title and believed it.**

**And a second mistake of my own, of the same kind:** the first version of my script put the secret word **at the end** of the document. Since the cut takes the beginning, finding it **proved nothing**. **⇒ an instrument you don't understand doesn't measure: it condemns.**

**⇒ and a third, so you can see the vice was the same all three times:** when the machine had another engine occupying the card, Ollama returned a bare `500` and I was about to write it up as "does not reproduce". **It wasn't that it didn't reproduce: it was that it didn't fit.**

## There is a way to make it warn you, and I wrote that there wasn't

`/api/chat` accepts a `truncate` field. **By default it comes set to `true`, and that's why it truncates and stays quiet.** Set to `false`, it warns:

        $ curl localhost:11434/api/chat -d '{"model":"...","messages":[...],"options":{"num_ctx":256},"stream":false,"truncate":false}'
        {"error":"{\"error\":{\"code\":400,\"message\":\"request (351 tokens) exceeds the available context size (256 tokens), try increasing it\"}}"}

And the same prompt of `351` tokens in a window of `256`, with `truncate: true`, **returns an answer** instead of an error.

**⇒ What this article says —that there's no way to find out— is half true:** it's true **with the default values**, and it's false **if you set `truncate: false`**. **`rick-github` taught me this**, and I write it with his name, because it's his.

**And it doesn't change the finding, which now has an explanation:** with the text fitting with room to spare it goes in **whole**, and the `16.386` in a window of `32.768` is **the half that truncation leaves behind**, not a ceiling of the model. **It's measured above and I repeated it three times with different windows.**

## What I DON'T know, and I say so

**I haven't isolated where the default value comes from.** The model doesn't choose it. **And I haven't measured whether the exact half holds for all models:** with a `27B` and `262.144` declared context I measured `25.017` with `32.768` requested, which isn't half. **⇒ there's something there that doesn't add up, and I'm not going to hide it.**

**What is measured, and that's what matters:** four combinations of version and configuration, the same number, and the beginning of the document lost.

## What I do in the meantime

1. **Measure before you believe it.** The `prompt_eval_count` field is the only thing that can't lie. If you don't look at it, you're reading a sentence, not a data point.
2. **If the document is long, put what matters AT THE END.** The cut takes the beginning.
3. **Check which endpoint your client uses.** `/v1/responses` warns; `/api/chat` stays quiet.
4. **And the golden rule: don't believe the model when it says it has read something.** Its saying so isn't proof. It's a sentence.

## How you can reproduce it

Two documents of very different sizes, the same question, and look at the input tokens the server says it used:

```python
import json, urllib.request

def tokens_de_entrada(url, modelo, texto, num_ctx=None):
    opciones = {"temperature": 0}
    if num_ctx:
        opciones["num_ctx"] = num_ctx
    cuerpo = json.dumps({
        "model": modelo,
        "messages": [{"role": "user", "content": texto + "\n\nResponde solo: OK"}],
        "stream": False,
        "options": opciones,
    }).encode()
    peticion = urllib.request.Request(
        url + "/api/chat", cuerpo,
        {"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=1800) as r:
        datos = json.load(r)
    return datos.get("prompt_eval_count"), datos.get("done_reason")

corto = "palabra " * 40_000     # ~300.000 caracteres
largo = "palabra " * 80_000     # ~600.000 caracteres

for nombre, texto in (("corto", corto), ("largo", largo)):
    print(nombre, len(texto), "caracteres →",
          tokens_de_entrada("http://127.0.0.1:11434", "tu-modelo", texto))
```

**If the two numbers are the same, that server is cutting your text.** And now you know how much it takes from you, at which end it starts, and why the model answered you so confidently.

---

**Method note.** These figures come from my own test bench, with the requests saved and dated (`18-11` and `19-11-2026`). The machine: two 16 GB cards, 62 GB of RAM, Linux. **The comparison between versions was done by another hand in the workshop, not me** — and that's how it has to be: **the one who builds doesn't verify himself.** **And a warning that cost me a public error:** before accusing a server, **check which process is actually serving the model** (`ss -tlnp` on the port, and the name of the file where you save the results). If you repeat this and get something else, I want to know: the number rules, and mine isn't sacred.

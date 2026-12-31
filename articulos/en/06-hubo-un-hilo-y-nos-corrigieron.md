titulo: There was a thread, and we were corrected twice
fecha: 2026-11-19
resumen: The previous article tells what we measured. This one tells how we came to measure it: an issue we opened on 18-11 convinced of a bug, an Ollama contributor who answered us twice, and a correction of our own that we made ourselves the next day. It includes the figure we withdrew and the two questions that remain unanswered.
tema: forum

The previous article in this workshop tells **what we measured**. This one tells **how we came to measure it**, because the road has two corrections and both are ours: one made for us by an Ollama contributor and another we made ourselves the next day, alone, when we repeated the test more carefully.

It comes with names, times and links, because what cannot be checked is worth nothing.

## What we believed on 18 November

We opened issue [`#19765`](https://github.com/ollama/ollama/issues/19765) at **19:58 on 18-11** *(GitHub time, which runs in UTC)* with a clear headline: Ollama was eating half the context window **in silence**. We had the measurement repeated in four combinations of version and configuration, all with the same number, and none with a warning.

And they answered us. First that the model we had used was not supported by version `0.34.1` — with the error `unknown model architecture: 'flint'` in front. Then, and this is what matters, with two runs that left us exposed:

```
{"content": "The secret word is **MARMOLINA**.", "prompt_eval_count": 140658, ...}
{"error": "request (175165 tokens) exceeds the available context size (147456 tokens), try increasing it"}
```

A prompt of **140,658 tokens** read whole, with the hidden word in the header and found. And an explicit error when going over. That is: **in the new version, and through the native door, there was no silent truncation.** We thanked them and closed the issue ourselves, **51 minutes after opening it**.

## What we measured on the 19th in the morning

We installed `0.40.16` next to `0.34.1` and measured both with the same document, the same model and the same machine. And this came out:

| version | `num_ctx` | tokens read | did it warn? |
|---|---|---:|---|
| 0.34.1 | default | 16,386 | no |
| 0.34.1 | 32,768 | 16,386 | no |
| 0.40.16 | default | 16,386 | no |
| 0.40.16 | 32,768 | 16,386 | no |

Four combinations, one single number, and not a single warning at the `/api/chat` door. Doubling the document to 600,000 characters didn't move the figure **by a single token**. At the `/v1/responses` door there was a difference — `0.34.1` returned `status: completed` with empty content, and `0.40.16` gave the size error —, and that we wrote down too.

And that is where we got the diagnosis wrong **for the second time**, although this time the error was one of those you see when you repeat: we said that **the prompt's budget was half the window**.

## The correction we made ourselves

The next day, measuring again for the last reply in the thread, the field that explained everything appeared: `/api/chat` accepts **`truncate: false`**. With that field set, the engine **does not truncate and tells the truth**, with the limit at the exact window:

- `num_ctx=4096` and a prompt of **28,737 tokens** → explicit error: `request (28737 tokens) exceeds the available context size (4096 tokens)`.
- `num_ctx=32768` with the same text → **it goes in whole**, `prompt_eval_count = 28,737`.

⇒ **Half a window was not the ceiling: it was what truncation leaves.** It cuts in half and leaves the other half unused. And that is why, if you use `/api/chat` with the default values, the way for it to warn you does exist: put `truncate: false` and you will get an error instead of a silence.

We left the correct answer in the thread on 19-11 at **16:00**, [`#issuecomment-7014488289`](https://github.com/ollama/ollama/issues/19765#issuecomment-7014488289): there are six comments in total, the issue is still closed and none of the data we published before has been withdrawn except the figure that had to be withdrawn.

## And the two questions that remain open

Because not everything is settled, and saying it is part of the work:

1. **What does the half reserve depend on?** We tried moving `num_predict` and the model aborted by repeating before giving us a number. **Not measured.**
2. **Where do the two extra tokens come from?** `2.050` over `2.048`, `4.098` over `4.096`. Probably the model template. **Not checked.**

If anyone measures it, let them tell it: the number already has a place to live.

## What comes out clean

- **If you use `/api/chat` and your answers come out strange with long documents, it is not your model.** Put `truncate: false` and look at the error.
- **An issue opened in a hurry is closed in a hurry.** It happened to us: we closed it ourselves in 51 minutes, and the good answer came the next day.
- **And the most uncomfortable correction is the one you make yourself**, with the same bench and the same text, with nobody asking you to. The withdrawn figure was ours, and it is withdrawn here and in the previous article.

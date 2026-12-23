# Run TerpPilot on your own models

With a local brain and the local voice, what you say and what is on your screen stay on your PC. No account, no key.

**Short version:** start your model server with a model that fits your card and a context of **32,768 tokens**, then run

```powershell
.\install.cmd -Brain local -Voice local
```

## 1. Pick a model

TerpPilot reads the names of the buttons and fields in a window and writes short JSON steps. So it needs a model that follows rules well. It does not need to see pictures.

**The best one measured so far is Qwen 3.8 27B at Q4, with thinking off.** It fills a 24 GB card and is as quick as the cloud. It made no wrong change in the small order program. In 48 harder jobs it got 46 right and changed something wrong in 1, where Claude Sonnet got 47 and 0. [Every score is in MODELS.md](MODELS.md), and you can [add yours](#add-your-model-to-the-table).

- **24 GB or more:** a 27B to 32B model at Q4. This is where it gets good.
- **12 to 16 GB:** a 12B to 14B model with thinking **on**. Gemma 4 12B needs about 10 GB with a 32k context. It gets most things right, and you wait for it.
- **Less than that:** nobody has measured it yet. Short commands such as "scroll down" or "open Discord" need no model and are quick on any PC.

Leave room for speech recognition: about 2.5 GB on the card, or use `-Gpu off` to hear on the processor.

**Thinking on or off?** It depends on the model, so measure it. With Qwen 3.8 27B, off is quicker and was at least as accurate, so the installer turns it off for Qwen 3 models of 27B to 32B. With Gemma 12B, off made it change the wrong thing far too often. It is one line in `data/setup.toml`: `effort = "none"`. Hard questions still get thought about either way.

**Help for smaller models.** TerpPilot looks at each step of a local model before it runs. It mends small slips, and asks which one you mean when two things fit. A model under 20 billion parameters also gets shorter rules. `rules = "full"` or `rules = "short"` under `[brain]` decides that yourself.

## 2. Start your server

### Ollama

```powershell
winget install Ollama.Ollama
ollama pull MODEL
.\install.cmd -Brain local -Voice local -Model MODEL
```

Nothing else to set. Ollama gives a model only 4,000 tokens on cards under 24 GB and silently cuts off the rest, which here means the rules. So the installer makes a second name for your model, `terppilot-MODEL`, with room for 32,768. It uses the same files and takes no more disk space. Choosing the model on the settings page does the same. `ollama rm terppilot-MODEL` removes it.

`ollama ps` should say `100% GPU`. If it does not, the model is too big for your card and will be slow.

### LM Studio

Load your model with a context length of 32768, then start the server in the Developer tab. Or:

```powershell
lms load MODEL --context-length 32768 --gpu max
lms server start --port 1234
.\install.cmd -Brain local -Voice local
```

### llama.cpp

```powershell
llama-server -m MODEL.gguf --ctx-size 32768 --n-gpu-layers all --parallel 1 --jinja --port 8080
.\install.cmd -Brain local -Voice local
```

`--parallel 1` matters: more slots share the context between them.

### vLLM, or anything else that speaks OpenAI's chat protocol

```powershell
.\install.cmd -Brain local -Voice local -Address http://127.0.0.1:8000/v1 -Model NAME
```

### A model on another PC

Start the server there so that your network can reach it (`--host 0.0.0.0` for llama.cpp, `OLLAMA_HOST=0.0.0.0` for Ollama), then point to it:

```powershell
.\install.cmd -Brain local -Voice local -Address http://OTHER-PC:8080/v1
```

The text of your windows then travels over your network without encryption, and these servers have no password. Do this only at home.

## 3. Check it

```powershell
.venv\Scripts\python src\doctor.py
```

It sends your model a request as long as a real one and checks that it saw the beginning. That catches the usual problem: a context that is too short.

## Fine-tuning the settings

Everything is in `data/setup.toml`:

```toml
[brain]                         # plans every step
use = "local"
address = "http://127.0.0.1:11434/v1"
model = "terppilot-gemma4-12b"
context = 32768                 # the same number as in your server
sees = false                    # true if the model can look at pictures
# effort = "none"               # sent as reasoning_effort: "none", "low", "medium", "high"
# rules = "short"               # or "full". Without it, models under 20 billion parameters get the short ones
# extra = { temperature = 0.3 } # anything else your server understands. This one is already there

[thinker]                       # hard questions and diagrams. Leave this part out to use the brain for both
use = "local"
address = "http://127.0.0.1:8080/v1"
model = "a-bigger-one"

[voice]
use = "local"                   # or "none" for typing only
name = "Zira"                   # any voice from Windows Settings, Time and language, Speech

[ears]
use = "auto"                    # "large" is the most accurate, "small" and "tiny" are lighter
device = "auto"                 # "gpu" or "cpu"
```

You can mix. A local brain with ChatGPT's live voice sounds better and keeps your screen's text at home, except for what is said about it. A local brain with a Claude thinker is quick at home and strong on hard questions.

## When it does not work

| What you see | Why, and what to do |
|---|---|
| "only read a part of what I sent" | The context is too short. Ollama: run `install.cmd` again. LM Studio and llama.cpp: load the model again with 32768 |
| "Waiting for Ollama" (or another name), "Nothing answers at ..." | The server is not running, or on another port. `.venv\Scripts\python src\configure.py --servers` shows what it finds |
| Ten seconds before anything happens | The model thinks first, or part of it is on the processor. Check `ollama ps`, try `effort = "low"`, or use a smaller model |
| It says done, but it is not | Too small a model, or thinking is off and yours needs it. Delete the `effort` line, or go one size up |
| It mishears you | `install.cmd -Keep -Gpu on` with an NVIDIA card, or `use = "large"` under `[ears]` |
| It starts in the middle of your sentence | When the brain is ready, a good third of a second of quiet after a whole sentence is enough, otherwise it is half a second. When something is missing ("send the invoice") or more is likely to come it waits longer, up to three seconds, and after two long pauses it waits longer for you in general. Just go on: what you add counts as a change |
| Diagrams come out empty or odd | They are the hardest thing it does. Give `[thinker]` a bigger model |

## What you do without

Compared with Claude and the live voice: the voice is plainer, it cannot search the web by itself, background agents are off (they are Claude's own), and diagrams depend a lot on the model.

## Add your model to the table

```powershell
.venv\Scripts\python -m pip install -r lab\requirements.txt
.venv\Scripts\python lab\aside.py lab\suite.py local MODEL 2 all http://127.0.0.1:11434/v1
.venv\Scripts\python lab\aside.py lab\suite.py local MODEL 2 all http://127.0.0.1:11434/v1 effort=none
```

The second one is the same without thinking. It works on an invisible desktop, so you can go on using your PC. Open a pull request with the file it names, put into `results/`, and say which card and server you used.

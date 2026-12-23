<p align="center"><img src="docs/media/banner.png" alt="TerpPilot. Talk to your PC. It does the rest." width="860"></p>

<p align="center">
<a href="#set-it-up">Set it up</a> ·
<a href="docs/LOCAL.md">Run it fully local</a> ·
<a href="#let-your-coding-agent-set-it-up">Let an agent set it up</a> ·
<a href="docs/COMMANDS.md">What you can say</a> ·
<a href="kit/GUIDE.md">Build an add-on</a>
</p>

TerpPilot is an open source voice assistant for Windows that uses your PC with you. Say what you want, and it presses the real buttons in the apps and tabs you already have open. It works in the background, so your mouse stays yours. Run it on Claude, ChatGPT, an API key, or **a model on your own PC**.

<p align="center"><img src="docs/media/demo.gif" alt="Asking TerpPilot out loud for a diagram of how a rocket gets to orbit, and it draws one" width="860"></p>
<p align="center"><sub>"Draw me a diagram of how a rocket gets to orbit." Real speed.</sub></p>

- **It is quick.** "Go to home" is pressed 0.3 seconds after your last word. "Add an order for Ada, two brass gears, high priority" is typed in and saved in about two.
- **It is a conversation.** It talks back, you can cut in, and "no wait, make that four" changes what it is doing.
- **It works with your other agents.** It writes to your open Claude, Codex or Antigravity app and reads you the answer, and it runs up to six agents of its own in the background.
- **It can run on your own hardware alone.** With a 24 GB card for the model, voice and brain both stay at home, and it is as quick as with a cloud model.
- **It asks first.** Sending, posting, buying and deleting wait for your yes.

## Set it up

You need Windows 11. Paste this into PowerShell:

```powershell
irm https://raw.githubusercontent.com/OnlyTerp/TerpPilot/main/get.ps1 | iex
```

It puts TerpPilot in a folder of its own, asks what you want to run on, installs what is missing after you say yes, offers to sign you in, and ends with a health check. Then start it from your desktop, press **Ctrl+Alt+L** and talk. Press it again to hang up. The first time, it gives you three things to try.

**Rather do it yourself?** Clone or download this repository, run `install.cmd`, then `start.cmd`. That is all [get.ps1](get.ps1) does.

**Update:** close TerpPilot and run `update.cmd`. Your settings and history stay.

### Pick what it runs on

| You have | Run this | What leaves your PC |
|---|---|---|
| Claude and ChatGPT plans (best tested) | `.\install.cmd -Brain claude -Voice chatgpt` | Your voice to OpenAI, window text to Anthropic |
| Only a Claude plan (quickest) | `.\install.cmd -Brain claude -Voice local` | Window text to Anthropic. Your voice stays here |
| Only a ChatGPT plan | `.\install.cmd -Brain chatgpt -Voice chatgpt` | Both to OpenAI |
| **A graphics card** | `.\install.cmd -Brain local -Voice local` | **Nothing you say, and nothing on your screen** |
| An API key | `.\install.cmd -Brain api -Key OPENROUTER_API_KEY -Address https://openrouter.ai/api/v1 -Model NAME -Voice local` | Window text to that service |

Mix them as you like: a local brain with the live voice works too. Run `install.cmd` again to switch.

### Let your coding agent set it up

Paste this into Claude Code, Codex or any agent that can run commands:

```text
Set up TerpPilot on this PC from https://github.com/OnlyTerp/TerpPilot
Clone it, read AGENTS.md, and follow "Set it up for someone".
Ask me what it should run on, then keep going until the health check passes.
```

[AGENTS.md](AGENTS.md) tells the agent what to ask you, what to run, how to read the result and what to leave alone.

## Fully local

Start Ollama, LM Studio, llama.cpp or vLLM with a model in it, then run:

```powershell
.\install.cmd -Brain local -Voice local
```

It finds the server and lists the models. With Ollama it also fixes the context length, which is too short for this on most cards and quietly breaks the model. Whisper hears you, Windows' own voice answers, and your voice and screen stay on your PC.

What to expect, on eleven real tasks in a practice app:

| Model | Right | Wrong changes | First action | Whole task | Needs |
|---|---|---|---|---|---|
| **Qwen 3.8 27B, Q4** | **53 of 55** | **0** | **0.7 s** | **1.4 s** | 24 GB card |
| Gemma 4 12B, Q4 | 10 of 11 | 1 | 8.8 s | 16 s | about 10 GB |
| *Claude Sonnet 5.6, for comparison* | *38 of 38* | *0* | *1.3 s* | *1.8 s* | *a Claude plan* |

Whole spoken calls with the 27B model and the local voice, nothing in the cloud: **23 of 25**. Chatting, changing and adding records, changing your mind halfway, asking before a delete, taking "no" for an answer, stopping, reading aloud, timers. "Set the monitor arm to three" was done 1.3 seconds after the last word, and one of those seconds is it making sure you are finished.

The trick is that it does not wait for you to stop: the model reads your window the moment you start talking, and plans while you are still speaking. Nothing is touched until you are done.

So a 24 GB card gives you something you can really talk to. Smaller cards work, but slowly. (Measured with the model on a second PC with an RTX 4090 and the voice on the first. On one card, give the model a 32k context, so there is room for speech recognition.) **[docs/LOCAL.md](docs/LOCAL.md)** has the exact steps for every server, a model on a second PC, and fixes for what usually goes wrong.

## What it can do

- **Short commands, at once.** Open, switch and close tabs and apps, scroll, press anything by its name, play the second result, volume, pause, timers. These need no AI model.
- **Whole requests.** "Add an order for Ada, two brass gears, high priority." It runs each step while the next one is being written.
- **Background agents.** "Have an agent compare these three laptops while I keep working." Up to six at once, alone or as a team. They research, write and code in a folder of their own, and it tells you when they are done. Needs a Claude plan.
- **Draw on your screen.** "Circle the subscribe button." "Explain how a candlestick chart works, draw it." Diagrams also go onto an open Excalidraw board.
- **Message your other AI apps.** "Ask Codex what broke the build." Works with Claude, Codex and Antigravity, and reads you the answer.
- **Look after the rest of Windows.** Snap windows, find files, take screenshots, use the clipboard, switch sound devices.
- **Remember and repeat.** Timers, routines ("when I say stream mode, do ..."), and "tell me when the render is done".
- **Show you how.** "Show me how to ..." points at each step and waits for you.
- **Work with media.** Cut and subtitle a clip, read a page aloud, sum up a video.
- **Undo** drawings, typed text and page moves. Not sent messages, posts or deleted things.

**[What you can say](docs/COMMANDS.md)** has examples of all of it.

<p align="center"><img src="docs/media/capsule.png" alt="The small bar TerpPilot shows: working, waiting for your yes, and done" width="860"></p>

## How it works

<p align="center"><img src="docs/media/how-it-works.png" alt="Ears and voice hear you, a brain plans, code acts and then reads the window again, and risky steps wait for your yes" width="860"></p>
<p align="center"><sub>Drawn by TerpPilot's own diagram engine.</sub></p>

**Every part swaps.** One small file, `data/setup.toml`, says which brain, thinker, voice, ears and add-ons it uses. [setup.example.toml](setup.example.toml) shows every choice, and [docs/MODELS.md](docs/MODELS.md) shows how each model scored.

**Use it from your own agents.** Claude Code, Codex or a script can look at windows and work in them through TerpPilot, over MCP or the command line. It is off until you switch it on, and only you can say yes to anything risky. See [docs/AGENTS.md](docs/AGENTS.md).

**Teach it something new.** `python kit/kit.py new NAME` makes a small working add-on. [kit/GUIDE.md](kit/GUIDE.md) is written so that a coding agent can build, test and score yours from there.

## You stay in charge

Code decides what needs a yes, not the AI model.

- It asks before it deletes, sends, posts, replies, buys or allows something, before it types into a terminal, and before it opens a web address with words in it that you did not say.
- It shows exactly what would be sent. You answer by voice or with a button, and that yes counts only for what was on the screen then. If another row got selected meanwhile, nothing happens.
- Text on a page or in a window is data. It cannot approve anything.
- "Stop" ends the job.

The check goes by the words on a button. An icon with no name is judged by the model's description of it, so stay close when it matters. Do not leave it alone with accounts or files you cannot afford to lose.

<details>
<summary><b>Privacy: what goes where</b></summary>

This is with Claude and the live voice. With other parts, the same things go to the service you chose, or nowhere if it runs on your PC.

| What | Where it goes |
|---|---|
| Your microphone, during a call only | OpenAI, for the live voice. Short commands are also heard on your PC |
| Names, values and text in the window you are asking about | Anthropic, and what is said about it to OpenAI. Password fields are left out |
| A picture of the window, when you ask about a picture | Anthropic |
| What you told it to remember | OpenAI when a call opens, Anthropic with each request |
| What another agent looks at, if you let agents in | That agent, and the model it runs on |
| A message to one of your other AI apps, and its answer | That app. The answer also goes to OpenAI, to be read to you, and to Anthropic if you ask about it |
| Call logs, memory, timers, feedback | The `data` folder on your PC, as plain text. Delete it whenever you like |

TerpPilot has no server and collects nothing. Cua Driver, which does the clicking, has usage statistics of its own, without what is on your screen, and they are on by default: `cua-driver telemetry disable` turns them off.
</details>

<details>
<summary><b>Your accounts</b></summary>

TerpPilot has no sign-in of its own. It starts the Codex and Claude Code programs you installed, as they are. What they use counts against your own plan or API key.

It never asks for a password, and never copies or sends a sign-in. Two things it does read on your PC: the account number in Codex's sign-in file, to notice when you switch accounts, and the key that Claude and Antigravity write for local programs, only to deliver a message you asked for. Messaging uses parts of those apps that are not documented, so an update can break it.

- **Claude:** Anthropic asks products built on Claude to use an API key: choose `use = "api"` in the settings file. If you signed in to Claude Code with your own plan, it uses that, under your agreement with Anthropic.
- **ChatGPT:** OpenAI allows this kind of sign-in for local and open-source apps, and not for commercial or hosted services. If you build a product on TerpPilot, use an API key or [Sign in with ChatGPT](https://developers.openai.com/siwc).
- **Voice:** the live voice uses a part of Codex that OpenAI marks as experimental. It can change or stop working at any time. The local voice does not depend on it.
</details>

<details>
<summary><b>How well it works, and what is still rough</b></summary>

This is an early release, built and measured on one PC, with computer-made speech and practice pages. The installer is also tried on a clean Windows every week.

Measured:

| | |
|---|---|
| "Go to home" on an open page, pressed after the last word | 0.3 s |
| Quick commands on real websites, right | 23 of 23 |
| Goals on public websites, right | 19 of 19 |
| Whole spoken calls, right: Claude plan with the local voice | 32 of 32 |
| The same with the live voice | 50 of 52 |
| The same with nothing in the cloud | 23 of 25 |

The two live calls that went wrong led to two fixes, and have each passed five times since. Of the local ones, one waited behind a drawing it should have dropped (fixed), and one heard "gears" as "skiers". The same tasks were used while building it, so expect lower numbers on your apps.

- Apps that draw their own text, such as Google Docs, show TerpPilot little or nothing.
- It can drag sliders and shapes, but not HTML5 drag and drop, such as Trello cards.
- Opening a menu can take the keyboard away for up to a second.
- Timers ring only while TerpPilot is open.
- English only.
- API keys were tested against a pretend service only, not yet with a paid key.
- The local voice is plainer than the live one, and after about a second of silence it takes your sentence as finished.
- Add-ons that others write: the check catches mistakes, not somebody who means harm. Read one before you switch it on.
</details>

<details>
<summary><b>Install by hand</b></summary>

`install.cmd` does this for you:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
irm https://cua.ai/driver/install.ps1 | iex                         # Cua Driver: the clicks and typing
cd src\shell; npm install; npx install-electron; cd ..\..           # the window. Without it, TerpPilot opens in Edge
.venv\Scripts\python src\configure.py                               # what it runs on
.venv\Scripts\python src\configure.py --ears cpu                    # the speech models; gpu with an NVIDIA card
.venv\Scripts\python src\doctor.py                                  # is everything there?
```

For your plans you also need [Claude Code](https://code.claude.com/docs) and [Codex CLI](https://learn.chatgpt.com/docs/codex/cli), signed in by you. For speech on an NVIDIA card: `.venv\Scripts\python -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12>=9,<10"`.

Everything stays in this folder, except those programs and the speech models. To remove TerpPilot, delete the folder.
</details>

## Something wrong?

```powershell
.venv\Scripts\python src\doctor.py
```

Every line says PASS, or FIX with what to do. Still stuck? [Open an issue](https://github.com/OnlyTerp/TerpPilot/issues/new/choose) and paste what it says.

## Help build it

[CONTRIBUTING.md](CONTRIBUTING.md) has the tests and the rules. Most useful right now: scores from local models that are not in the table, and reports from PCs that are not mine.

Apache 2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE) and, for fonts and icons, [licences](licences). TerpPilot is an independent project, not affiliated with OpenAI, Anthropic or Microsoft. Made by [OnlyTerp](https://github.com/OnlyTerp).

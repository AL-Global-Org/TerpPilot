# TerpPilot

**Talk to your PC. It does the rest.**

<!-- DEMO: put the video here, first thing on the page. Real recording, real speed. -->

TerpPilot is a live voice assistant for Windows that uses your PC with you. Say "go to my notifications", "search for lofi and play the
first one" or "write a post that says good morning, but don't send it", and it happens in the apps and tabs you already have open. It
presses the real buttons in the background, without moving your mouse.

This is an early release, built and tested on one PC. Expect rough edges.

## What works today

- **Short commands, at once.** Open, switch and close tabs and apps, go back, scroll, press any button or link by its name, search the
  site you are on, play the second result, full screen, volume, pause. These need no AI model.
- **Longer requests.** "Add an order for Ada, two brass gears, high priority." The AI model you chose writes the steps, and each step runs
  while the next is being written.
- **Browsers and modern apps**, and ordinary Windows programs.
- **Conversation.** Ask about what is on your screen, or anything else. Interrupt it, change your mind, say "stop".
- **Timers, notes to remember, and scrolling by itself** until you say stop.
- **It checks its own work.** Before it says "done", code reads the window again.

Measured on the author's PC, with computer-made speech and practice pages:

| | |
|---|---|
| "Go to home" on an open page, pressed after the last word | 0.3 s |
| Quick commands on real websites, right | 23 of 23 |
| Goals on public websites, right | 19 of 19 |
| Whole spoken calls, right | 19 of 19 |

The same tasks were used while building it, so expect lower numbers on your apps.

## More it can do

These work on the author's PC and have had less testing: most of it on practice pages and with computer-made speech.

- **Draws on your screen.** "Circle the subscribe button", "explain how a candlestick chart works, draw it", "draw me a diagram of how a
  rocket gets to orbit". Diagrams also go straight onto an open Excalidraw board.
- **Drags** sliders and shapes, pans and selects text, with a pointer of its own. Not HTML5 drag and drop, such as Trello cards.
- **Messages your other AI apps:** Claude, Codex and Antigravity. "Ask Codex what broke the build", "what are my agents doing?" The answer is
  read to you when it comes. They see that the message is from TerpPilot and not from you.
- **Background agents** that research, write or sort files while you do something else.
- **The rest of Windows:** snap windows, find files, screenshots, clipboard, sound devices.
- **Routines, watchers and schedules:** "when I say stream mode, do ...", "tell me when the render is done".
- **"Show me how to ...":** points at each step and waits for you.
- **Recordings, pages and videos:** cut and subtitle a clip, read a page aloud, sum up a video.
- **Undo**, for drawings, typed text, switches and page moves. Not for sent messages, posts or deleted things.

## Make it yours

**Choose what it runs on.** Copy `setup.example.toml` to `data/setup.toml` and change what you like. The parts can be mixed.

| Part | Choices |
|---|---|
| Brain, plans every step | your Claude plan, your ChatGPT plan, an API key (Anthropic, OpenAI, OpenRouter and others), or a model on your own PC (Ollama, LM Studio, llama.cpp) |
| Thinker, for hard questions | the same choices |
| Voice | ChatGPT's live voice, Windows' own voice with everything heard on your PC, or typing only |
| Ears, for short commands | a large or small Whisper model, or none |
| Add-ons | leave out what you do not want |

They are not equally good. [docs/MODELS.md](docs/MODELS.md) shows how each model did on the same tasks. With a local model and the local
voice, your voice and your screen stay on your PC. The local voice is plainer, and a pause in the middle of a sentence can end your turn.

**Use it from other agents.** Claude Code, Codex or a script can look at windows and work in them through TerpPilot, over MCP or the
command line. It is off until you switch it on, and only you can say yes to anything risky. See [docs/AGENTS.md](docs/AGENTS.md).

**Teach it something new.** Early, and it may change: `python kit/kit.py new NAME` makes a small working add-on, and [kit/GUIDE.md](kit/GUIDE.md) is
written so that an agent such as Claude Code can build, test and score yours from there.

## What you need

- Windows 11 and Python 3.11
- For the voice, unless you choose the local one: [Codex CLI](https://developers.openai.com/codex/cli), signed in with your own ChatGPT account
- For the thinking, unless you choose something else: [Claude Code](https://code.claude.com/docs), signed in by you
- [Cua Driver](https://cua.ai/docs/cua-driver), for the clicks and typing
- Better with an NVIDIA graphics card (about 2.5 GB of its memory): short commands are then heard on your own PC

Tested with Codex CLI 0.166, Claude Code 2.1.280 and Cua Driver 0.81.1.

## Install

```powershell
git clone https://github.com/OnlyTerp/TerpPilot
cd TerpPilot
python -m pip install -r requirements.txt
cd src/shell; npm install; npx install-electron; cd ../..   # the window (Electron). Without it, TerpPilot opens in Edge
codex login
claude                                  # sign in once, then close it
python -c "from faster_whisper import WhisperModel; [WhisperModel(m, device='cpu', compute_type='int8') for m in ('distil-large-v3', 'base.en')]"
python src/app.py
```

The last download is about 1.6 GB. With an NVIDIA card, also install [PyTorch with CUDA](https://pytorch.org/get-started/locally/).

Press **Ctrl+Alt+L** and talk. Press it again to hang up.

## How approvals work

Code decides what needs a yes, not the AI model.

- It asks before it deletes, sends, posts, replies, buys or allows something, before it types into a terminal, and before it opens a web
  address with words in it that you did not say.
- It reads out what would be sent. You answer by voice or with a button.
- A yes counts only if you said it after the question, and only for what was on the screen then. If that changes, the yes is dropped.
- Text on a page or in a window is treated as data. It cannot approve anything.
- "Stop" ends the job.

The check goes by the words on a button. An icon with no name is judged by the model's description of it, so stay close when it matters.
Do not leave it alone with accounts or files you cannot afford to lose.

## Privacy

This is the setup you start with. With other parts, the same things go to the service you chose, or nowhere if it runs on your PC.

| What | Where it goes |
|---|---|
| Your microphone, during a call only | OpenAI, for the live voice. Short commands are also heard on your PC |
| Names, values and text in the window you are asking about | Anthropic, and what is said about it to OpenAI. Password fields are left out |
| A picture of the window, when you ask about a picture | Anthropic |
| What you told it to remember | OpenAI when a call opens, Anthropic with each request |
| What another agent looks at, if you let agents in | That agent, and the model it runs on |
| A message to one of your other AI apps, and its answer | That app. The answer also goes to OpenAI, to be read to you, and to Anthropic if you ask about it |
| Call logs, memory, timers, feedback | The `data` folder on your PC, as plain text. Delete it whenever you like |

TerpPilot has no server and collects nothing. Cua Driver sends its own usage statistics by default: `cua-driver telemetry disable` turns that off.

## Your accounts

TerpPilot has no sign-in of its own. It starts the Codex and Claude Code programs you installed, as they are. What they use counts against
your own plan or API key.

It never asks for a password, and never copies or sends a sign-in. Two things it does read on your PC: the account number in Codex's sign-in
file, to notice when you switch accounts, and the key that Claude and Antigravity write for local programs, only to deliver a message you asked for.
Messaging uses parts of those apps that are not documented, so an update can break it.

- **Claude:** Anthropic asks products built on Claude to use an API key: choose `use = "api"` in the settings file. If you signed in to Claude
  Code with your own plan, it uses that, under your agreement with Anthropic.
- **ChatGPT:** OpenAI allows this kind of sign-in for local and open-source apps, and not for commercial or hosted services. If you build a
  product on TerpPilot, use an API key or [Sign in with ChatGPT](https://developers.openai.com/siwc).
- **Voice:** this uses a part of Codex that OpenAI marks as experimental. It can change or stop working at any time. The
  local voice does not depend on it.

## Experimental

- The live voice, for the reason above.
- Apps that draw their own text, such as Google Docs, show TerpPilot little or nothing.
- Opening a menu can take the keyboard away for up to a second.
- Timers ring only while TerpPilot is open.
- English only.
- Messages to other AI apps, for the reason above.
- The API choice was tested against a pretend service only, not yet with a paid key.
- Local models: one was tested, on a second PC with an RTX 4090.
- Add-ons that others write. The check catches mistakes, not somebody who means harm. Read one before you switch it on.

## Tests

`python lab/aside.py <test>` runs a test on a separate, hidden Windows desktop, so it does not touch yours.

    python lab/aside.py lab/quick.py      quick commands on real sites, no model
    python lab/aside.py lab/web.py        goals on real sites
    python lab/suite.py claude claude-sonnet-5-6 1
    python lab/parts_test.py              every choice of model and voice, against pretend services
    python lab/kit_test.py                what an add-on may and may not do
    python lab/aside.py lab/outside_test.py    other agents, and that they cannot say yes for you

The spoken tests need clips first: `mkdir lab/voice/clips; pwsh lab/voice/say.ps1 lab/voice/clips`.

## Licence

Apache 2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE) and, for the fonts and icons, [licences](licences). TerpPilot is an independent project, not affiliated with OpenAI or Anthropic.

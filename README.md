
<p align="center"><img src="docs/media/banner.png" alt="TerpPilot. Talk to your PC. It does the rest." width="860"></p>

<p align="center">
<a href="#set-it-up">Set it up</a> ·
<a href="docs/FIRST.md">Ten things to say first</a> ·
<a href="#what-it-can-do">What it can do</a> ·
<a href="docs/LOCAL.md">Run it fully local</a> ·
<a href="#next-to-other-assistants">Next to other assistants</a> ·
<a href="docs/PROBLEMS.md">Problems and answers</a>
</p>

TerpPilot is an open source voice assistant for Windows that uses your PC with you. Say what you want: it answers, presses the real buttons in the apps and tabs you already have open, and passes work on to your other AI agents. It does this in the background, so your mouse stays yours. Run it on Claude, ChatGPT, an API key, or **entirely on your own PC**.

**[Set it up](#set-it-up)** with one line in PowerShell, or with a download and a double-click.

<p align="center"><img src="docs/media/demo.gif" alt="Asking TerpPilot out loud for a diagram of how a rocket gets to orbit, and it draws one" width="860"></p>
<p align="center"><sub>"Draw me a diagram of how a rocket gets to orbit." Real speed.</sub></p>

- **It talks.** You can cut in, and "no wait, make that four" changes what it is doing.
- **It acts.** "Go to home" is pressed 0.3 seconds after your last word. "Add an order for Ada, two brass gears, high priority" is typed in and saved in about two.
- **It works with your other agents.** It writes to your open Claude, Codex or Antigravity app and reads you the answer, and runs up to six agents of its own in the background.
- **It can run entirely at home.** With a 24 GB card for the model, voice and brain both stay on your own hardware, and it is about as quick as the cloud.
- **It asks first.** Sending, posting, buying and deleting wait for your yes.

## Set it up

You need Windows 11. There are two ways, and both do the same.

**One line.** Open PowerShell and paste this. It is [this script](get.ps1), and it makes a folder called `TerpPilot` in your user folder.

```powershell
irm https://raw.githubusercontent.com/OnlyTerp/TerpPilot/main/get.ps1 | iex
```

**Or without it.** [Download the ZIP](https://github.com/OnlyTerp/TerpPilot/archive/refs/heads/main.zip) and extract it to a folder that can stay, or clone this repository. Double-click `install.cmd` in it.

Setup asks what you want to run on, installs what is missing after you say yes, offers to sign you in, and ends with a health check. Everything goes into that one folder, except a few programs it asks you about and the speech models.

**Then start it with `start.cmd`, press Ctrl+Alt+L and talk.** The one line also puts it on your desktop. Press the keys again to hang up. The bar gives you three things to try, and **[ten things to say first](docs/FIRST.md)** takes you through the rest.

**Update:** close TerpPilot and run `update.cmd`. Your settings and history stay.

### Pick what it runs on

| You have | Run this in its folder | What leaves your PC |
|---|---|---|
| Claude and ChatGPT plans (best tested) | `.\install.cmd -Brain claude -Voice chatgpt` | Your voice to OpenAI, window text to Anthropic |
| Only a Claude plan (quickest) | `.\install.cmd -Brain claude -Voice local` | Window text to Anthropic. Your voice stays here |
| Only a ChatGPT plan | `.\install.cmd -Brain chatgpt -Voice chatgpt` | Both to OpenAI |
| **A graphics card** | `.\install.cmd -Brain local -Voice local` | **Nothing you say, and nothing on your screen** |
| An API key | `.\install.cmd -Brain api -Key OPENROUTER_API_KEY -Address https://openrouter.ai/api/v1 -Model NAME -Voice local` | Window text to that service |

Mix them as you like: a local brain with the live voice works too. Switch any time on the settings page, while it runs, or with `install.cmd`. For the graphics card, start Ollama, LM Studio, llama.cpp or vLLM with a model first: **[docs/LOCAL.md](docs/LOCAL.md)** says which model fits your card.

### Let your coding agent set it up

Paste this into Claude Code, Codex or any agent that can run commands:

```text
Set up TerpPilot on this PC from https://github.com/OnlyTerp/TerpPilot
Clone it, read AGENTS.md, and follow "Set it up for someone".
Ask me what it should run on, then keep going until the health check passes.
```

## What it can do

| | Say | More |
|---|---|---|
| **Work in your apps** | "Add an order for Ada, two brass gears, high priority." "Like every post about cats on this page." "Copy the totals from this page into the spreadsheet." | [Your apps](docs/APPS.md) |
| **Run agents and message yours** | "Have an agent compare these three laptops while I keep working." "Ask Codex what broke the build." | [Agents](docs/TEAM.md) |
| **Draw and explain** | "Explain how a candlestick chart works, draw it." "Circle the subscribe button." "Show me how to turn on dark mode here." | [Drawing and teaching](docs/DRAW.md) |
| **Remember and repeat** | "When I say stream mode, open OBS and Discord." "Watch me do this: send the weekly report." | [Routines and reminders](docs/ROUTINES.md) |
| **Look after the PC** | "Put Chrome left and Discord right." "Clean up my downloads." "Make three short clips of the best parts." | [Windows, files and clips](docs/PC.md) |
| **Stay at home** | The same, with a model on your own card | [Fully local](docs/LOCAL.md) |

Short commands such as "next tab", "scroll down" or "volume to thirty" need no AI model, so they work the moment you stop talking. "Undo that" puts back your whole last request: text, files, windows, sound. Hold **Ctrl+Alt+D** to write with your voice. [What you can say](docs/COMMANDS.md) is the whole list on one page.

<p align="center"><img src="docs/media/capsule.png" alt="The small bar TerpPilot shows: working, waiting for your yes, and done" width="860"></p>
<p align="center"><sub>Unless it draws something for you, this bar is all you see of it.</sub></p>

## How it works

<p align="center"><img src="docs/media/how-it-works.png" alt="Ears and voice hear you, a brain plans, code acts and then reads the window again, and risky steps wait for your yes" width="860"></p>
<p align="center"><sub>Drawn by TerpPilot's own diagram engine.</sub></p>

It reads the names of the buttons and fields in a window. Only where a window has none does it read the picture. That is why it is quick, why it can work in the background while you use the mouse, and why a model at home is enough. While you are still speaking, the model is already reading and planning. Nothing is touched until you are done, and afterwards code, not the model, checks that it really happened. [The longer story](docs/HOW.md).

**Every part swaps.** One small file, `data/setup.toml`, says which brain, thinker, voice, ears and add-ons it uses. [setup.example.toml](setup.example.toml) shows every choice.

**Use it from your own agents.** Claude Code, Codex or a script can look at windows and work in them through TerpPilot, over MCP or the command line. It is off until you switch it on, and only you can say yes to anything risky: [docs/AGENTS.md](docs/AGENTS.md).

**Teach it something new.** `python kit/kit.py new NAME` makes a small working add-on. [kit/GUIDE.md](kit/GUIDE.md) is written so that a coding agent can build, test and score yours from there.

## Next to other assistants

What each one is, as its maker described it on 23 December 2026. There is [a test that any assistant can take](docs/BENCHMARK.md), but no other one has taken it yet, so there are no speeds in here.

| | TerpPilot | [ChatGPT Skydive][sky] | [Claude computer use][claude] | [Windows voice access][access] |
|---|---|---|---|---|
| **You tell it by** | Voice or typing, in your own words | Voice or typing, in your own words | Typing, in your own words. Its [dictation][write] can write that for you | Voice, with [set phrases][list]. On Copilot+ PCs [in looser words too][loose] |
| **It answers with** | Its voice, and drawings on the screen | Text and drawings on the screen | Text in the chat | What it heard, as text |
| **It sees** | The names of buttons, fields and text. A picture where there are none | Live video of your screen | Screenshots | Names and numbers of buttons |
| **Your mouse meanwhile** | Stays yours | It has a cursor of its own. [Moving yours or typing can pause it][skyhelp] | Stays yours on macOS 15 and newer. The page does not say so for Windows | There is only the one |
| **Before it sends or deletes** | Waits for your yes. No answer is a no | Asks you to look, and pauses a few seconds | Asks for each app, and is trained to check with you | You give each command yourself |
| **Can run with nothing in the cloud** | Yes, with a model on your PC | No | No | Yes, it works offline |
| **Messages your other AI apps** | Claude, Codex and Antigravity | Not described | Not described | No |
| **Works on** | Windows | Windows, macOS | Windows, macOS | Windows |
| **Cost** | Free. It uses a plan, a key or a card you have | ChatGPT Pro (not in the EEA, the UK or Switzerland) or Business Premium. Until January 2, some others [get an hour a week free][skyhelp] | Claude Pro, Max or Ultra. Team and Enterprise if the owner turns it on | Part of Windows 11 |
| **Open source** | Yes, Apache 2.0 | No | No | No |

**Take another one** when you are on a Mac, when you work in games or remote desktops, where TerpPilot has not been tried, or when you cannot use your hands and want every single step under your own control: voice access was made for that, and speaks more languages. Is a line here wrong? [Say so](https://github.com/OnlyTerp/TerpPilot/issues/new/choose).

[sky]: https://openai.com/index/meet-skydive/
[skyhelp]: https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows
[claude]: https://support.claude.com/en/articles/14128542-let-claude-use-your-computer
[write]: https://claude.com/changelog/dictate-with-quick-write
[access]: https://support.microsoft.com/en-us/topic/get-started-with-voice-access-bd2aa2dc-46c2-486c-93ae-3d75f7d053a4
[loose]: https://support.microsoft.com/en-us/topic/history-of-voice-access-updates-f201d2a8-29e1-4101-8dca-31eb3eda0fc0
[list]: https://support.microsoft.com/en-us/topic/voice-access-command-list-dac0f091-87ce-454d-8d57-bef38d3d8563

## How well it works

An early release, measured on one PC, with computer-made speech and practice pages. The installer is also tried on a clean Windows every week.

| Measured | |
|---|---|
| "Go to home" on an open page, pressed after the last word | 0.3 s |
| 48 jobs in new practice windows, right: Claude Sonnet 5.6 | 44 of 48 |
| **The same with Qwen 3.8 27B at home** | **37 of 48** |
| Quick commands on real websites, right | 23 of 23 |
| Goals on public websites, right | 19 of 19 |
| Whole spoken calls, right: Claude plan with the local voice | 32 of 32 |
| The same with the live voice | 50 of 52 |
| **The same with nothing in the cloud** | **23 of 25** |

At first Sonnet got 38 of the 48, and what went wrong was used to improve the program. The web goals and calls were measured before the last big round of changes. The calls are chatting, changing records, changing your mind halfway, asking before a delete, stopping, timers. Expect lower numbers on your apps.

**[Every model, scored on the same tasks](docs/MODELS.md)**, and every job that went wrong.

### What it cannot do yet

- Programs made with Tk can be read but not pressed. Real Excel and Word, games, remote desktops and editing in Google Docs have not been tried yet.
- Whole lists, copying between windows and drag and drop were tried on practice pages only.
- Opening a menu can take the keyboard away for up to a second.
- Routines and watches work only while TerpPilot is open. Timers ring anyway.
- Spanish, German, French, Portuguese and Italian are new, and no native speaker has checked them. Dictation and the settings page are English only.
- API keys were tested against a pretend service only.
- The local voice is plainer than the live one, and after half a second of quiet it can take a sentence as finished.
- Add-ons that others write: the check catches mistakes, not somebody who means harm. Read one before you switch it on.

## You stay in charge

Code decides what needs a yes, not the AI model. It asks before it sends, posts, replies, buys, deletes, installs or allows something, and shows exactly what would go out. One thing goes without asking: a message to your own Claude, Codex or Antigravity app, when you named it and the words are yours. Your yes counts only for what was on the screen then. Text on a page or in a window can never approve anything. "Stop" ends the job.

It goes by the words on a button, and an icon with no name is judged by the model's description of it. So stay close when it matters, and do not leave it alone with accounts or files you cannot afford to lose.

TerpPilot has no server, collects nothing, and has no sign-in of its own. **[What asks, and your accounts](docs/SAFETY.md)** and **[what goes where, and how to make it forget](docs/PRIVACY.md)** have all of it.

## Something wrong?

```powershell
.venv\Scripts\python src\doctor.py
```

Run it in TerpPilot's folder. Every line says PASS, or FIX with what to do. **[Problems and answers](docs/PROBLEMS.md)** has the usual ones, from "my antivirus stopped it" to "it mishears me". Still stuck? [Open an issue](https://github.com/OnlyTerp/TerpPilot/issues/new/choose) and paste what it says.

<details>
<summary><b>Install by hand</b></summary>

`install.cmd` does this for you:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
# Cua Driver, for the clicks and typing: https://cua.ai/docs/cua-driver
irm https://cua.ai/driver/install.ps1 -OutFile cua-driver.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File cua-driver.ps1 -NoAutoStart -NoConnect -NoTest
cd src\shell; npm install; npx install-electron; cd ..\..           # the window, with Node.js. Without it, TerpPilot opens in Edge
.venv\Scripts\python src\configure.py                               # what it runs on
.venv\Scripts\python src\configure.py --ears cpu                    # the speech models; gpu with an NVIDIA card
.venv\Scripts\python src\doctor.py                                  # is everything there?
```

For your plans you also need [Claude Code](https://code.claude.com/docs) and [Codex CLI](https://learn.chatgpt.com/docs/codex/cli), signed in by you. For speech on an NVIDIA card: `.venv\Scripts\python -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12>=9,<10"`.

To remove TerpPilot, run `remove.cmd`. It asks about each thing first. Python, Claude Code and Codex stay.
</details>

## Help build it

[CONTRIBUTING.md](CONTRIBUTING.md) has the tests and the rules. Most useful right now: scores from local models that are not in the table, and reports from PCs that are not mine.

Apache 2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE) and, for fonts and icons, [licences](licences). TerpPilot is an independent project, not affiliated with OpenAI, Anthropic or Microsoft. Made by [OnlyTerp](https://github.com/OnlyTerp).

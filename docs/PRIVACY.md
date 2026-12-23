# Privacy

TerpPilot has no server of its own, no account and no statistics. Nothing is sent to its makers. What it sends goes to the services **you** chose in `data/setup.toml`, and to nobody else.

Ask it any time: **"What leaves this PC?"** and **"What do you have on me?"**

## What goes where

| | Everything local | Local brain, ChatGPT voice | Claude, local voice | Claude, ChatGPT voice (the default) | API key, local voice |
|---|---|---|---|---|---|
| Your microphone, during a call | stays | OpenAI | stays | OpenAI | stays |
| Your requests and the talk around them | stays | OpenAI, by voice | Anthropic | Anthropic, OpenAI | the service of your key |
| Text, names and values in the window a request is about, and which windows and tabs are open | stays | stays | Anthropic | Anthropic | the service of your key |
| The title of the window in front, during a call | stays | OpenAI | with a request, Anthropic | OpenAI, and Anthropic with a request | with a request, the service of your key |
| What it says to you, and what it asks before a yes | stays | OpenAI | stays | OpenAI | stays |
| A picture of the window, when a request needs one | stays | stays | Anthropic | Anthropic | the service of your key |
| What you told it to remember | stays | OpenAI, when a call opens | Anthropic, with each request | both | the service of your key, with each request |
| The last ten lines of the call before, if it was under 12 hours ago | stays | OpenAI, when a call opens | stays | OpenAI, when a call opens | stays |

With ChatGPT as the brain, read OpenAI where it says Anthropic. If you give hard questions to another model in `[thinker]`, those go there. A local model on **another** PC in your home gets everything a brain gets, over your own network.

**Everything local** means `use = "local"` for the brain with an address on this PC (`127.0.0.1`), no other `[thinker]`, and `use = "local"` or `"none"` for the voice. Then nothing is sent at all. `lab/privacy_test.py offline` starts the whole app that way and fails on any connection to anywhere but this PC. In TerpPilot's own process it sees every connection before it opens. The programs it starts are looked at about ten times a second, so there it could miss one that is very short, and it does not see UDP. It types its requests and does not open a call, because the tests never use a microphone. Installing is another matter: that downloads programs and models. What your model server does by itself is up to that server.

Claude Code and Codex are programs of Anthropic and OpenAI. What they report about their own use is in their settings, not in TerpPilot's. Cua Driver, which does the clicking, has statistics as well; TerpPilot starts it with them switched off.

**When the microphone is open:** during a call, and while you dictate: as long as you hold the key, or after a tap until you tap it again. Three quiet minutes end both. If the connection drops, the call comes back by itself for up to two minutes, and then the microphone is open again. It does not come back after sleep, while the screen is locked, on hold, or once you said stop. Outside a call, the sound of your dictation stays on this PC, whichever voice you chose. While you dictate, it also looks whether you press a key or a mouse button, to know that you changed windows yourself. Which one is not kept.

### Only when you ask for it

- **A web page you want opened** is opened by your own browser, as if you had clicked it.
- **"What is this video about?"** gets the captions from YouTube, without your sign-in. With everything local it only reads the transcript on the page.
- **A message to Codex, Claude or another AI app** goes to that app and its service. So does what you ask it about. To know who is working, TerpPilot looks at the chats of those apps now and then; with everything local only when you ask or open that page.
- **"Install VLC", "what needs updating"** go through winget, Windows' own package manager. It looks the name up in Microsoft's list and gets the program from its maker. What it found is told to your brain and voice, like everything else it does.
- **Background agents** run on your Claude plan and see the files of their job. Without Claude in your setup there are none.
- **"Hear what the PC plays"** is a switch, and off until you turn it on. It keeps three minutes in memory, never on disk. Only the words you ask about go to the brain and the voice.
- **Other programs that may use your PC** through TerpPilot: a switch as well, also off. They get what the windows show, but no password manager and nothing private.
- **"Tidy up after dictating"** is a switch, and off. With it, or when you say "tidy that up", the text you dictated goes to your brain once, to mend slips.
- **Add-ons that others wrote** may only do what they asked for. The settings page shows it. Those with "web" can reach the internet.
- **Servers you connected** (`[servers.NAME]` in `data/setup.toml`, none unless you write one there) get what you have them look up or do. They are programs of others with your rights, and what they send on is up to their makers, also with everything local.

## Never read, never written down

- **Password boxes.** Not read, in normal windows and on pages. What you tell it to type into one is not shown on the bar and not logged.
- **Password managers.** 1Password, Bitwarden, KeePass, LastPass, Dashlane, Proton Pass, NordPass, Enpass, RoboForm, Keeper, and the password pages of Chrome and Edge. Not read, not pictured, nothing is clicked or typed there. What they copy to the clipboard is skipped.
- **Secrets in logs.** Passwords, API keys, card numbers, one-time codes, seed phrases and the like are replaced by `(not kept)` before a line is written. What you dictate is not logged either. "Remember my password" is refused.

This goes by patterns. A password in the middle of a sentence that does not say it is one cannot be recognized. And what you *say* to a cloud voice or brain has been sent by then: type passwords yourself.

## Apps and sites it leaves alone

> "Never look at Chase." "Don't look at this site." "This window is private." "What's private?"

From then on it does not read that window, take its picture, click or type in it. The brain only learns that a private window is open, not its title. It can still open, move and close it. "You can look at Chase again" takes it back, after your yes.

The list is `data/private.txt`, one name per line, and you can edit it. A name covers the app, its site and every window with that word in its title; `chase.com` works too. A line `not Bitwarden` lets it look at that password manager.

Three limits. A page is known by its title or its address, and the address is only seen once the page has been in front during a request or a call. Until then a page that does not have the name in its title is listed among the open windows like any other. If you have the live voice on, it hears what you say about a private window. And a screenshot *you* ask for is taken, whatever is on the screen; it goes to your Screenshots folder and your clipboard, not to a model.

## What is on your disk

Plain files in the `data` folder, for you to open, change or delete.

| File | What it is | "Delete everything" |
|---|---|---|
| `calls/` | One log per call, and one per day for what you typed: what you said, what it said, did and how long it took. **Deleted after 30 days** | deletes it |
| `agents.jsonl`, `agents.old.jsonl` | Which other program asked for what. No window contents. **Lines go after 30 days** | deletes it |
| `memory.md` | What you told it to remember | deletes it |
| `memory/` | What it learned from how you ask: which button worked for which words, and your last corrections. The settings page shows all of it under Memory | deletes it |
| `lists/` | Your lists and quick notes: a text file for each, one thing per line | deletes it |
| `agents_open.json` | Messages to your AI apps that are not answered yet | deletes it |
| `timers.json`, `timers.unreadable.json` | Running timers, and a damaged copy of that file if there was one | deletes it |
| `habits.json`, `habits.unreadable.json` | Routines, watches, schedules | deletes it |
| `feedback.md` | "That was wrong": your words, and what had just happened. Stays until you delete it | deletes it |
| `media.json` | Names of the clips it made, and old names of files it renamed | deletes it, not the clips |
| `system.json` | Your saved window layouts with the titles of the windows in them, and what was last moved, renamed or binned, so that it can be put back | deletes it |
| `winget.txt` | What Windows' package manager wrote while it installed, updated or removed the last program. The next one overwrites it | deletes it |
| `menus/` | What is in the menus of your apps, with the window's title as file name. **Deleted after 30 days** | deletes it |
| `addons-data/` | What add-ons by others keep, and what a server you connected writes into the folder it is started in | deletes it |
| `installers/` | The setup scripts of Cua Driver and other programs that `install.cmd` started, and what they said | stays |
| `voices/` | Files of another voice, if you put them there | stays |
| `settings.json`, `settings.unreadable.json`, `setup.toml`, `setup.before.toml`, `choices.json` | Your switches, a damaged copy of them if there was one, your setup, the setup file before the settings page changed it, and what each choice there was set to | stays |
| `private.txt` | The apps and sites it leaves alone | stays |
| `words.txt` | Names and words you want it to hear right, if you made that file | stays |
| `obs.key` | The password of OBS's remote control, if you gave it one in the settings. OBS gets proof that it is known, never the password itself | deletes it |
| `agents.key` | The key for other programs, only while that switch is on | stays |
| `windows.json` | How the Windows settings it changed for you were before, so they can be put back | stays |
| `learned`, `hints.json`, `shell.json`, `shell-*/`, `window/` | How many of the first tips you did, which hints you have had, where the bar sits, and the empty browser profile the bar runs in | stays |
| `agents/`, `addons/` | An empty folder for new Codex chats, and add-ons you put there | stays |

Another number of days: `"keep": 7` in `data/settings.json`, and `0` keeps logs for good. If you had TerpPilot before logs were deleted by themselves, it says `0` there: nothing you already have goes without your word. The settings page shows which it is.

Outside that folder it only writes what you asked for: screenshots, clips, and the work of background agents in `TerpPilot` in your user folder. "Delete everything" leaves these alone, because they are your files. While it cuts a clip there are temporary files, which go when it is done. Timers and reminders also stand on Windows' own list of notifications, with their text, so that they ring when TerpPilot is closed.

Only in memory, and gone when you close it: the last 20 texts you copied, the last requests, the text of the last places you looked at during a call (for "what changed?"), and the sound of a call. No sound is ever written to disk.

## Make it forget

- **"Forget the last ten minutes."** Also "the last hour", "today", "this conversation". Said just like that it happens at once; more than a day back, or in other words, it asks first. Those lines go out of every log, along with what you told it to remember in that time and all copied texts. A message that still waits for a closed AI chat does not go out any more, and it says which one. Files it moved in that time cannot be put back by voice any more. Things to remember from before its last start have no date, so those stay, and it says so. The models start a new conversation, and an open call with the live voice reconnects. Timers, routines and the private list stay.
- **"Delete everything you have on me."** It says what there is and waits for your yes. Then the files marked above are gone, for good.

What has already reached Anthropic, OpenAI or another service is there under their terms, and TerpPilot cannot take it back. It says so when you ask.

# What is new

Every release, the newest first. To get it, close TerpPilot and run `update.cmd`: your settings and history stay. `.venv\Scripts\python src\doctor.py --report` says which one you have.

## 0.3.1

One repair, for a fault described very well in [issue 7](https://github.com/OnlyTerp/TerpPilot/issues/7).

### Fixed

- **The tab you see is the one it reads and presses.** A browser window can hold several pages that all say they are visible: tabs behind in Brave, a split view, developer tools at the side. TerpPilot took the first one. In a split view of Chrome a press went to the page on the other side. Now the browser's own page window decides, and the title when there are several.

### Known gaps

- Brave itself has not been tried here. Its tabs behind were rebuilt with stand-ins; the split view and the developer tools were tested in a real Chrome.
- What 0.3.0 cannot do yet is listed below.

### Thanks

- [specnaz308](https://github.com/specnaz308) found this in Brave, with the exact lines and a way to repair it.

## 0.3.0

More than 25 new parts, many of them answered at once and without a model, a Minecraft teammate that plays in a real world, and an installer that takes finished releases.

### New

**Your day and your things**

- **Your day.** Paste your calendar's private address once in the settings. It only reads it, and answers without a model. Try this: "What does my day look like?"
- **Alarms and reminders.** At a clock time, on a date or every day. They ring until you say okay, snooze or stop, also after a restart. Try this: "Remind me every weekday at nine to take my vitamins."
- **Weather.** Your town is asked for once and stays on your PC. Try this: "Do I need a coat tonight?"
- **Your own papers.** It finds the answer in your files and names the file and the page. Try this: "What does my lease say about pets?"
- **What did I miss?** Switch on "Read my notifications" and it answers from Windows' own list, without the programs you leave out. Nothing of it is logged. Try this: "Anything from Sam?"
- **Sticky notes that find their place.** A small note comes up beside a name, an error or a page whenever it is in the window you use. Try this: "Whenever Maria Lopez comes up, remind me she pays cash."

**Writing**

- **Change text by voice.** Mark it, hold Ctrl+Alt+D and say how you want it. Names, numbers and links stay. Try this: "Shorter and more polite."
- **Dictation that fits the place.** No last full stop in a chat, greeting and closing on lines of their own in a mail, and texts you saved once. Try this: "Save this as a snippet called my address."
- **A second look before you send.** A wrong weekday, a total that does not add up, the wrong name, a forgotten attachment: underlined and said, never changed. Try this: "Check this before I send it."
- **Google Sheets and Docs.** The one open in your browser is read whole, filled in and checked. Try this: "Put 45 in C7."

**Your PC**

- **What is wrong with it?** Printer, Wi-Fi, sound, updates, slowness: it looks, says the likely cause, and repairs after your yes. Try this: "Why is my PC so slow?"
- **What is it doing?** One sentence about downloads, errors, noise and load, at once. Try this: "Is that download done?"
- **Room on the disk.** Numbers first, one list, one yes. Files only go to the Recycle Bin. Try this: "What is eating my space?"
- **Music by name.** It starts behind the window you work in, in the player you have open. Try this: "Play some jazz."
- **Hold, double-click, middle-click.** Also in windows in the background, and it lets go when you say stop. Try this: "Hold space until I say stop."
- **Two or three screens.** It puts windows and drawings on the one you name, and says so when there is none. Try this: "Put this on the left half of my second screen."
- **It knows when you play.** It never presses, types or reads in a game, answers in one sentence and turns the game down while it talks. Try this: "What time is it?"

**Learning and agents**

- **Follow a video with me.** It plays one step, stops, points at the place in your own window, and goes on when you did it. Try this: "Follow this video with me."
- **Skills you have.** What you made for Claude Code or Codex works by voice. You see each one before its first use. Try this: "Use my release notes skill on this page."
- **An agent waits for you.** It tells you once when one is stuck or has a question. With a switch you answer Claude Code's permission questions by voice, with the whole command on your screen. Try this: "Who is waiting for me?"
- **Brief one agent on another's work.** You read half a page before it goes out. A second agent can read the changes and run the tests on a copy. Try this: "Brief Codex on what Claude did."
- **Commands in a console window.** It reads what stands there, and runs what you say after your yes. Passwords there stay yours. Try this: "Run git status in this window and tell me what it says."
- **A Minecraft teammate.** A second player in a private world on your own PC. It gets wood, stone and iron, comes, follows and hands you things. It is off until you [set it up](docs/MINECRAFT.md). Try this: "Get ten iron."

**What it asks and what it shows**

- **The question says what happens.** To whom, for how much, and what came from a page and not from you. Its buttons are named after it. Try this: "Send this to Sam."
- **Your PC cannot give it orders.** A video, call or stream that plays does not count as you, and while somebody can be heard from it a yes to something risky needs a click or a key. Try this: "Stop", while a video is playing.
- **When it is your turn.** A page wants a password, a code or proof that you are human: it says so in one sentence, waits, and goes on by itself. Try this: "Sign me in here."
- **Last request.** A page in the panel shows what each model was sent, what it answered and how long each part took, without passwords. Open the panel from the bar. Try this: "Undo that", then look there.

### Fixed

- Say stop, or go on with your sentence, and the answer it is writing ends at once.
- When something does not work out, it says which step did not go or what it misses, instead of asking you to check the window.
- A small local model finds the option you named in a long list, picks the row that is called just that, and notices at once when a window asks something before it closes.
- A shortcut that a program ignores no longer ends in "saved": it looks again first.
- A choice in a form that resets other fields is noticed before it saves, and they are put back.
- Rename, save as and close without saving take fewer waits, and exactly the named button is pressed or nothing.
- Keyboard shortcuts work in normal Windows programs that stay in the background. One that the program's own menu calls Delete or Send asks first.
- Dates, months and times on web pages are read as they are now, set in any language, and put back right by "undo that".
- Programs that Windows enlarges get the pointer in the right place.
- Windows says which program wants to use TerpPilot, and you let each one in once.
- Setup and `update.cmd` bring a finished release, check that it arrived unchanged, and say which one it is. Before, they took whatever was newest at that minute.
- The health check survives a graphics card that crashes speech recognition, and says how to go around it.
- A rule you say with pauses, such as "When I ask for a price. Just say the number.", is kept in your words, without another question.

### Known gaps

- Repairs for the printer, Wi-Fi and sound were tried with stand-ins, not on a broken PC.
- Stopping an answer at once with ChatGPT only works where no Codex hooks or notify program are set up.
- The Minecraft teammate does not smelt, guard, fight for you, sleep or use chests yet, and nobody has played a whole evening with it.
- Google Sheets and Docs were filled in on practice pages, and only read on real ones.

## 0.2.0

The first big update. More than 40 parts were built or rebuilt, each one tried by a second tester. [The scores](docs/MODELS.md) show how well it does its jobs, with everything that went wrong.

### New

- **Undo the whole last request.** Text, files, windows and settings go back to how they were. What cannot be taken back, it tells you. Try this: "Undo that."
- **Whole lists in one go.** You see every item before anything that needs your yes. Try this: "Unsubscribe from all of these except my bank."
- **Work across two windows.** It reads one while it fills in the other, and copies every row exactly. Try this: "Copy the order numbers and totals from this page into the spreadsheet."
- **Type or dictate instead of calling.** Ctrl+Alt+K opens a line to type in. Hold Ctrl+Alt+D, speak and let go, and your words stand where the cursor is. Try this: "Type what I say."
- **Show it a job once.** From then on you can ask for it with other names. Try this: "Watch me do this: send the weekly report to Sam."
- **It tells you when something happens.** A message in an open tab, a render that is done, a page that changed. Try this: "When Sam writes, read it to me."
- **Ask several agents at once.** It passes your question to the Claude, Codex and Antigravity apps you have open, and compares the answers. Try this: "Ask Claude and Codex what we should charge, and tell me where they disagree."
- **Spreadsheets and documents in LibreOffice.** Totals, sorting, looks and text, right in the open file. Try this: "Put a total under column C."
- **Files and downloads.** It chooses files in upload windows, saves where you say, and shows its plan before it tidies up. Try this: "Clean up my downloads."
- **Shopping lists and notes.** They work at once, without a model, and lie in plain text files. Try this: "Add milk and eggs to my shopping list."
- **Install, update and remove programs.** It finds the exact one in Windows' own package manager, shows it, and asks. Try this: "What needs updating?"
- **Less nagging from Windows.** Ads, tips, file endings, the old right-click menu: you see each setting before the yes, and can take it back. Try this: "Turn off the ads in the Start menu."
- **OBS while you play.** Scenes, sources, microphone and clips, also when it is minimised. Going live and ending a stream always ask. Try this: "Am I live?"
- **Tools you have already.** Name an MCP server in your settings file, and it uses that instead of the website. What is not plain looking asks every time. Try this: "Make an issue of this error in GitHub."
- **More of the screen.** Drag and drop, right-click menus, date boxes, sliders, very long lists, and web apps that paint their own buttons. Try this: "Put the film card under Doing."
- **Your data in your hands.** Name apps and sites it must never look at, and delete what it knows. Try this: "Forget the last ten minutes."
- **Five more languages.** Spanish, German, French, Portuguese and Italian, under Settings, Language. Try this: "Abre YouTube y baja un poco."
- **Not sure what to say?** You get three things that work in the window you have open. Try this: "What can you do?"

### Fixed

- An "OK" that deletes, sends, buys or installs now waits for your yes, because the question above the button is read too. The card says what will happen, to whom and with which text.
- A press that did nothing is noticed and told, and not simply called done.
- Before it pastes into a terminal, or writes a formula that could send your cells somewhere, it shows you the whole of it and asks.
- When the internet goes away or the PC sleeps in the middle of something, it says so, waits, and goes on.
- With the local voice, "um", a pause to think, or a cough no longer cuts you off.
- Local models that write a few words before their first step no longer lose that step.
- Setup goes on where it was cut off, no longer needs Node.js, and `remove.cmd` takes TerpPilot off your PC again.

### Known gaps

- It was built and measured on one PC, mostly with practice windows and computer-made speech. Expect more mistakes in your own apps.
- The steps for spreadsheets and documents are built for Excel and Word too, but were never tried in the real programs. Google Docs and Sheets show it little or nothing.
- Programs, OBS and MCP servers were tried with stand-ins, not by really installing something, going live or changing anything in a real account.
- Some older programs ignore presses from the background. It tells you that nothing changed.
- "Undo" cannot bring back what was sent, bought or posted.
- Planned requests run only while TerpPilot is open.
- In the other five languages, the settings page and the buttons on the bar are still English, and nobody has tried them with real speakers.
- Nobody has tried an API key that costs money yet.

### Thanks

- [ai-ag2026](https://github.com/ai-ag2026) found out why local models lost their first step, with a clear report and a tested repair.

## 0.1.0

The first public version, 22 December 2026. It had no release page of its own.

### New

- **Talk to your PC.** It answers out loud and presses the real buttons in the apps and tabs you have open, while your mouse stays yours. Try this: "Open YouTube and play the second video."
- **Pictures that explain.** It draws over the screen. Try this: "Draw me a diagram of how a rocket gets to orbit."
- **Your choice of brain.** A Claude or ChatGPT plan, an API key, or a model on your own graphics card. Try this: "What is this page about?"

### Known gaps

- English only, and tried on one PC.

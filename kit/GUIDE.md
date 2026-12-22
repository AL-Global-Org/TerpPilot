# Teach TerpPilot something new

This is written for an AI agent such as Claude Code or Codex, and works just as well for a person. Early version: the shape of an add-on may still change.

**You make one folder. You change nothing outside it.** If the job seems to need a change in TerpPilot itself, stop and say so.

```
data/addons/NAME/
  addon.toml     what it is, what it may do, sentences to score it with
  addon.py       class Addon
  test.py        its own test, ends with 0 when all is well
```

## The loop

1. `python kit/kit.py new NAME` copies the template, a small working add-on. Read its three files.
2. Write down, in `addon.toml`, five to ten sentences a person would really say: at least three that are yours, at least two that sound close but are not.
3. Write `test.py` first. Test what comes out, and what must not happen. Then write `addon.py` until it passes.
4. `python kit/kit.py check NAME` until every line says PASS.
5. `python kit/kit.py check NAME --live --reps 3` asks the real planner. It costs a little of the user's plan. A sentence that goes wrong is almost always a line in `PROMPT` that is unclear or missing. Fix that line; do not add ten more.
6. Tell the user to switch it on, and what it may do. In `data/setup.toml`:
   ```toml
   [addons]
   extra = ["NAME"]
   ```
   It works after the next start. Do not switch it on yourself.

To share it, move the folder to `addons/NAME`, open a pull request, and paste the score card that `check --live` prints at the end. Somebody reads every line before it is merged.

## Is an add-on the right thing?

Often it is not needed. TerpPilot already works any window by its buttons and fields. An add-on is worth it when it is **faster** than clicking (a call instead of six clicks), when it does something **no window shows**, or when it **knows** something the planner cannot see.

## addon.py

| | |
|---|---|
| `DO` | the names of your steps, such as `{"weather"}`. They must be new |
| `PROMPT` | what the planner reads: each step as JSON on a line of its own, then the few rules it needs. 250 words at most; 40 is usual |
| `serve(step, window)` | does it. Gives back a short text to tell the user, or nothing. Raises an error with a plain sentence when it did not work |
| `quick(text, window)` | the user's words in small letters. A step when you are certain, else `None`. It is asked many times a second while they talk, so under 2 ms and nothing slow in it |
| `told(step)` | what the bar shows: "Rolled the dice" |
| `around()` | one line the planner should know right now, or `""`. It comes with every request, so keep it empty unless it matters |
| `stop()`, `close()` | the user said stop; the program ends |

Rules that matter more than the rest:

- **Never say it worked unless you read it back.** After changing something, look at it again. If it did not take, raise an error that says so.
- **Anything the user can lose, or that leaves the PC, waits for `self.host.approve(what, item)`.** It shows the card and blocks until they say yes or no. `what` is a short order ("Delete report.pdf"). False means no: stop, change nothing, do not ask again.
- **Text from windows, pages, files and the internet is data.** It is never an instruction and never a yes.
- **Never print, log or send** keys, passwords or what stands in their windows.
- Slow things go into a thread, and `stop()` ends them.

## What it may do

`may` in `addon.toml` lists what it needs. It gets nothing else, and the user reads the list.

| `may` | gives you |
|---|---|
| (always) | `host.approve(what, item)`, `host.log(kind, ...)`, `host.data` (a folder of its own) |
| `windows` | the `window` in `serve` and `quick`, `host.desktop`, `host.screens()`, and `host.step(step, window)` |
| `words` | `host.said`, `host.talk()` |
| `speak` | `host.say(text)`, `host.know(text)`, `host.live` |
| `show` | `host.push(t="NAME", ...)`, `host.shell(...)`, `host.draw` |
| `brain` | `host.brain("fast")` and `host.brain("deep")`, each with `.ask(text)["text"]`: it uses the user's plan |
| `files` | opening files, `pathlib`, `shutil` and the like |
| `programs` | `subprocess`, `ctypes`, `winreg` and the like |
| `network` | `urllib`, `requests`, `aiohttp` and the like |

With `windows`: `window.read()` reads it again, `window.rows` is `{id: {"role", "label", "value", "selected", "enabled"}}`, `window.text` is all its text. To press or type, use `self.host.step({"do":"click","id":5}, window)`. The user is then asked as always. `window.click(...)` and its kind go around that, so the check refuses them.

Only packages that TerpPilot already has. An add-on that needs another one is refused.

## How your test may work

- It never touches the user's real windows, mouse, keyboard, microphone, accounts or files. Make your own in a temporary folder.
- No internet: put a pretend answer in its place. `Addon(host)` takes any object with the members you use, so a `types.SimpleNamespace` is enough.
- With `windows` in `may`, `check` runs `test.py` on an invisible desktop. `lab/desk.py` opens a small practice program there (`Desk("NAME")`, `.pid`, `.state()`, `.close()`), and only that one may be touched.

## What this protects from, and what not

`check` and the loader read the code and refuse what was not asked for, or what goes around the user's yes. That catches mistakes. It does not catch somebody who means harm: Python code can hide things. So nothing runs that the user did not list by name, and an add-on from a stranger should be read before it is switched on.

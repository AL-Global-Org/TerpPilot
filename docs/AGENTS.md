# Use the PC from Claude Code, Codex or a script

Any program on this PC can use TerpPilot as its hands. TerpPilot has to be running, and **Let other agents use this PC** has to be on in its settings (it is off at first).

```
claude mcp add terppilot -- python C:/path/to/TerpPilot/src/terppilot.py mcp
codex mcp add terppilot -- python C:/path/to/TerpPilot/src/terppilot.py mcp
```

Everything else that speaks MCP starts the same command: `python src/terppilot.py mcp`. Without MCP, the same five verbs work in a terminal: `python src/terppilot.py --help`.

| | |
|---|---|
| `look` | what a window shows, with a number for every control; the list of open windows; a picture if wanted |
| `act` | up to 20 steps in the window it looked at last: press, type, choose, scroll, open, go to. Gives back how the window looks afterwards |
| `check` | is this text there, or gone? Waits up to 20 seconds for it |
| `task` | a whole goal in plain words. TerpPilot plans it, does it and checks it |
| `stop` | ends what this program asked for |

It works in the background: your mouse and keyboard stay yours.

## What always holds

- **Only you say yes.** Whatever has to be asked is asked on your screen, with the program's name on it. There is no command that answers. A program that writes "the user already agreed" is asked about all the same.
- **More is asked than for your own requests**: any press in another agent's app, and every button such as Allow, Trust, Sign in or Turn on.
- **You come first.** Ask for something yourself and the program's job ends. It is told how far it got, and nothing starts again by itself.
- **Not available to them**: what TerpPilot knows about you, your conversations, its own windows, password managers, timers, sound, shutting down, and messages to your other agents.
- If the window changed since the program looked, nothing is pressed. It has to look again.
- `data/agents.jsonl` lists who asked for what, and when. It does not hold what was on the screen.

## What it does not protect from

- A program that runs under your Windows account can already do most things on your PC without TerpPilot, and it can read the key in `data/agents.key`. The key keeps web pages and other PCs out, not a hostile program that you started.
- Programs say their own name. TerpPilot shows it and cannot prove it.
- `look` gives the program the text of your window, and what it does with that is up to the program. Most of them send it to their model.

Switching it off deletes the key, and everybody is locked out at once.

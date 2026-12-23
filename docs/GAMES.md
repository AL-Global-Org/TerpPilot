# Games and streams

A second player in Minecraft that you talk to is something else: see [MINECRAFT.md](MINECRAFT.md).

## In a game

TerpPilot leaves a game alone. What it never does there:

- It never presses, clicks, scrolls or types in the window of a game, whoever asks: you, a model, a routine or another program.
- It never reads or changes the memory of a game, and it never loads anything into it.
- It does not read the controls of its window.

So it cannot play for you, and that is meant to stay so: an anti-cheat takes a program that presses keys for a cheat, whatever it was for.

Every other window works as usual, and so do timers, music, notes and questions. "What does this item do?" is answered from a picture of the game, taken only when you ask.

How it knows a game: from the file its window belongs to. That is on the list Windows keeps for Game Mode, or lies in a folder of Steam, Epic, Riot, Xbox, GOG, EA, Ubisoft or Roblox, or comes with an anti-cheat. **"This is a game"** and **"This is not a game"** put it right, and your word counts more. It is kept in `data/games.txt`.

While you play it says one sentence and has the rest if you ask for more; all of it is on the bar. While it talks the game goes down to 40 percent, and then back to where it was. If you move the slider yourself meanwhile, that stays.

## On a stream

When OBS goes live, Windows' pop-ups go off, and when the stream ends they come back. If your mail, your bank or an app on your private list is open just then, the bar says so once, without its name. If Do Not Disturb was on already, it is left as it was. If you close TerpPilot in the middle of a stream, they stay off until you start it again.

It knows from the log OBS writes for itself (`%APPDATA%\obs-studio\logs`). It looks there for two lines, "Streaming Start" and "Streaming Stop", and keeps nothing of it. Other streaming programs are not known to it.

Each of these four has a switch in the settings.

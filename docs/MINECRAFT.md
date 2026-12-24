# A Minecraft teammate

A player of its own that you talk to: "get ten iron", "come here", "how is it going". It walks, digs and crafts by itself, and tells you when it is done or when something goes wrong. An early version, off until you switch the add-on **mate** on in the settings.

It does not touch your own game. No key is pressed in your window and nothing is loaded into it: it is a second player who joins the world you are in.

## Try it without Minecraft

"Start the practice world with my Minecraft teammate and have it get ten iron." That world is made up and small, and it says so. It needs [Node.js](https://nodejs.org/), nothing else.

## In a real world

It joins a **private server on your own PC**, never one on the internet. It has no Minecraft account, so the server has to let players in without one, and therefore must not be reachable from outside.

1. Get the server for Java Edition from [minecraft.net](https://www.minecraft.net/download/server), into a folder of its own. Start it once. It writes `eula.txt` and stops. Read the licence, and if you accept it, write `eula=true` there yourself: neither TerpPilot nor the teammate does that for you.
2. In `server.properties`: `server-ip=127.0.0.1` (only this PC gets in), `online-mode=false` (players without an account), `server-port=25571`. Keep it a world of its own, not a copy you care about.
3. In another folder: `npm install mineflayer@4.39.1 --ignore-scripts`. That is the library it speaks to the game with, about 500 MB with the data of every version.
4. In TerpPilot's folder, write `data/addons-data/mate/world.json`:

```json
{"port": 25571, "version": "26.1.2", "parts": "C:/where/you/put/it/node_modules"}
```

Start the server, join it yourself with Multiplayer, Direct Connection, `127.0.0.1:25571`, and say "have my teammate get ten iron". If it is still in the practice world, send it away first: "my teammate should leave".

## What it does and does not

- Gets wood, stone, coal and iron, and makes the tools for it. Comes, follows, waits, gives you things, walls itself in, eats.
- Runs from creepers, keeps out of lava and water, and never digs straight down, except out of a treetop through its leaves.
- Digs only what looks like nature. It leaves planks, glass, bricks and logs without leaves alone. It can still take a tree you planted, or dig a hole where you do not want one.
- It knows where ore is, also through stone: the game tells every player's program what is in the ground around it.
- Does not smelt, guard, fight for you, sleep or use chests yet.
- "Stop" ends what it does. When TerpPilot closes, it leaves.

## How it did

The scores are [on the front page](../README.md#how-well-it-works), counted by the server and not by the teammate. It got its ten iron in a few minutes, and never died on the way. The one time it did not, it got stuck at eight and said so. Before those runs came eight first tries that all failed, and the program was still being improved in between.

Following is the weakest part: when you run, it can fall more than 24 blocks behind, and then it catches up. What it gives you can land beside you, and then you have to pick it up. No person has played a whole evening with it yet.

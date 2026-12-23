'use strict'
/* What to do next to have so many of something. A pure function: it reads the bag and what is near, and changes nothing.
   Two things it never does: dig for something with a tool that gets nothing out of it, and make something without the material. */

// what comes out of the ground: the block it is in, and the pickaxes that get it out
const ANY = ['stone_pickaxe', 'wooden_pickaxe']
const FROM = {
  log: { block: 'log', tools: null }, dirt: { block: 'dirt', tools: null }, sand: { block: 'sand', tools: null },
  cobblestone: { block: 'stone', tools: ANY }, coal: { block: 'coal_ore', tools: ANY }, raw_iron: { block: 'iron_ore', tools: ['stone_pickaxe'] }
}
const RECIPES = {
  planks: { makes: 4, of: { log: 1 } }, stick: { makes: 4, of: { planks: 2 } }, crafting_table: { makes: 1, of: { planks: 4 } }, torch: { makes: 4, of: { coal: 1, stick: 1 } },
  wooden_pickaxe: { makes: 1, of: { planks: 3, stick: 2 }, table: true }, stone_pickaxe: { makes: 1, of: { cobblestone: 3, stick: 2 }, table: true },
  stone_sword: { makes: 1, of: { cobblestone: 2, stick: 1 }, table: true }
}
const SAID = { iron: 'raw_iron', iron_ore: 'raw_iron', coal_ore: 'coal', wood: 'log', stone: 'cobblestone', table: 'crafting_table', pickaxe: 'stone_pickaxe', sword: 'stone_sword', sticks: 'stick', torches: 'torch', logs: 'log' }      // how he or the planner calls it. state.py has the same list
const WORN = 5            // uses left at which a tool no longer counts as one
const most = 64

const named = what => { const w = String(what || '').toLowerCase().trim().replace(/ /g, '_').replace(/^(?:dark_)?[a-z]+_(?=(?:logs?|planks)$)/, ''); return Object.hasOwn(SAID, w) ? SAID[w] : w }
const known = what => Object.hasOwn(FROM, named(what)) || Object.hasOwn(RECIPES, named(what))
const clamp = n => { n = Math.trunc(Number(n)); return Number.isFinite(n) ? Math.max(1, Math.min(most, n)) : 1 }
const has = (bag, what) => bag[what] || 0
/* Tools count only while they still have something in them. bag.left says how many uses. */
const sound = (bag, tool) => has(bag, tool) > 0 && (bag.left?.[tool] ?? Infinity) > WORN
const count = (bag, what) => /_(pickaxe|sword)$/.test(what) ? Number(sound(bag, what)) : has(bag, what)
const best = (bag, tools) => tools ? tools.find(t => sound(bag, t)) : null
/* Can it be made here and now? */
const makeable = (bag, near, what) => Object.hasOwn(RECIPES, what) && (!RECIPES[what].table || !!near.table) && Object.entries(RECIPES[what].of).every(([x, n]) => has(bag, x) >= n)

/* All the wood for the way to a stone pickaxe is cut in one go, with enough left for a second one deep down. */
function wood (bag, near) {
  if (best(bag, ANY)) return 0
  const worth = 4 * has(bag, 'log') + has(bag, 'planks') + has(bag, 'stick') / 2 + 4 * (has(bag, 'crafting_table') || near.table ? 1 : 0)
  return Math.ceil((20 - worth) / 4)
}

function need (what, n, bag, near, deep = 0) {
  if (count(bag, what) >= n) return null
  if (deep > 8) return { do: 'cannot', what }
  const made = RECIPES[what]
  if (made) {
    const times = Math.ceil((n - count(bag, what)) / made.makes)
    for (const [x, k] of Object.entries(made.of)) {
      const first = need(x, Math.min(k * times, 64), bag, near, deep + 1)
      if (first) return first
    }
    if (made.table && !near.table) return has(bag, 'crafting_table') ? { do: 'place', what: 'crafting_table' } : need('crafting_table', 1, bag, near, deep + 1)
    return makeable(bag, near, what) ? { do: 'craft', what } : { do: 'cannot', what }
  }
  const ore = FROM[what]
  if (!ore) return { do: 'cannot', what }
  if (ore.tools && !best(bag, ore.tools)) return need(ore.tools[0] === 'stone_pickaxe' && ore.tools.length > 1 ? 'wooden_pickaxe' : ore.tools[0], 1, bag, near, deep + 1)
  return { do: 'mine', what: ore.block, tool: best(bag, ore.tools) }
}

/* The next step towards n of what: mine, craft, place, or null when the bag has them. near: {table: is one in reach}. */
function next (bag, near, what, n) {
  what = named(what); n = clamp(n)
  const step = need(what, n, bag, near)
  const tools = RECIPES[what]?.table || FROM[what]?.tools                 // a table and tools are on the way there, so all the wood first
  if (step && step.do !== 'cannot' && tools && wood(bag, near) > 0) return { do: 'mine', what: 'log', tool: null }
  return step
}

module.exports = { next, named, known, clamp, count, has, makeable, sound, best, FROM, RECIPES, ANY, WORN }

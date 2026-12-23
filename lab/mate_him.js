'use strict'
/* Come, follow, stop and give, in a real Minecraft server on this PC, with a second player in the place of the user. Only what that player sees and gets counts.
     node lab/mate_him.js --port 25571 --version 26.1.2 --parts FOLDER/node_modules        the server has to be running (lab/mate_real.js --him 1 starts one for it) */
const path = require('path'), { spawn } = require('child_process'), { createRequire } = require('module')
const word = (n, or) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : or }, sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
const from = createRequire(path.resolve(word('parts'), 'x.js')), mineflayer = from('mineflayer'), { pathfinder, Movements, goals } = from('mineflayer-pathfinder'), { Vec3 } = from('vec3'), args = ['--port', word('port'), '--version', word('version'), '--parts', word('parts')]
let id = 0, bad = 0, last = {}, said = []
const check = (what, ok, more) => { if (!ok) bad++; console.log(`${ok ? 'PASS' : 'FAIL'} ${what}${more === undefined ? '' : ': ' + JSON.stringify(more)}`) }
const until = async (f, s) => { const end = Date.now() + s * 1000; while (Date.now() < end) { if (f()) return true; await sleep(100) } return !!f() }
async function main () {
  const him = mineflayer.createBot({ host: '127.0.0.1', port: Number(word('port')), username: 'Somebody', auth: 'offline', version: word('version'), viewDistance: 'short', hideErrors: true })
  await new Promise(resolve => him.once('spawn', resolve)); await him.waitForChunksToLoad(); await sleep(1500)
  him.loadPlugin(pathfinder); const how = new Movements(him); how.canDig = false; how.liquidCost = 80; how.allow1by1towers = false; him.pathfinder.setMovements(how)
  const body = spawn(process.execPath, [...(process.env.MATE_PROF ? ['--cpu-prof', '--cpu-prof-dir=' + process.env.MATE_PROF] : []), path.join(__dirname, '../addons/mate/body/main.js'), ...args, '--trace'], { stdio: ['pipe', 'pipe', 'inherit'], windowsHide: true }), send = m => body.stdin.write(JSON.stringify({ id: ++id, ...m }) + '\n')
  require('readline').createInterface({ input: body.stdout }).on('line', l => { const m = JSON.parse(l); if (m.t === 'state') last = m; if (m.t === 'event') said.push(m) })
  let wet = false; setInterval(() => {          // in water he keeps his head up, as anybody at the keyboard would: standing on the sea floor until he drowns tests nothing
    const now = him.entity?.isInWater && !him.pathfinder.isMoving(); if (now !== wet) { wet = now; him.setControlState('jump', !!now) } }, 100).unref()
  const mate = () => him.players.TerpPilot?.entity, far = () => mate() ? mate().position.distanceTo(him.entity.position) : 999, came = is => said.some(m => m.id === id && m.is === is)
  check('he sees it come into the world', await until(mate, 40)); await until(() => last.t, 10)
  let ran = 0, turn = 0
  const walk = async s => {          // over the ground, round water and fire, with the library's own way finder. Another direction when it cannot go on
    const start = him.entity.position.clone(), end = Date.now() + s * 1000; let at = start
    const count = setInterval(() => { const p = him.entity.position.clone(), d = Math.hypot(p.x - at.x, p.z - at.z); if (d < 20) ran += d; at = p }, 250)
    while (Date.now() < end) {
      const p = him.entity.position, old = p.clone()
      him.pathfinder.setGoal(new goals.GoalNearXZ(p.x + 30 * Math.cos(turn), p.z + 30 * Math.sin(turn), 2)); await sleep(Math.min(3000, Math.max(100, end - Date.now())))
      if (him.entity.position.distanceTo(old) < 6) turn += 1.3
    }
    clearInterval(count); him.pathfinder.setGoal(null); him.clearControlStates(); wet = false; await sleep(700); return Math.round(him.entity.position.distanceTo(start))
  }
  const went = await walk(9); console.log(`     he walked off, it is ${Math.round(far())} blocks away`)
  send({ t: 'goal', do: 'come' }); check('"come here": it stands beside him', await until(() => came('done'), 60) && far() < 4.5, { far: +far().toFixed(1), said: said.at(-1)?.is, why: said.at(-1)?.why })
  send({ t: 'goal', do: 'get', what: 'dirt', n: 3 }); check('"get three dirt"', await until(() => came('done') || came('failed'), 60) && came('done'), said.at(-1))
  send({ t: 'goal', do: 'follow' }); let most = 0; ran = 0; const watch = setInterval(() => { most = Math.max(most, far()) }, 250); const way = await walk(20); clearInterval(watch)
  check('"follow me": it stays with him', ran >= 40 && await until(() => far() < 6, 12) && most < 24, { he_ran: Math.round(ran), from_there: way, farthest: Math.round(most), now: +far().toFixed(1) })
  const t = Date.now(); send({ t: 'halt' }); const quick = await until(() => came('halted'), 3) && Date.now() - t; await sleep(600); const at = mate().position.clone(); await sleep(2500)
  check('"stop": it stands still', quick && mate().position.distanceTo(at) < .5, { ms: quick })
  const had = him.inventory.items().filter(i => i.name === 'dirt').reduce((s, i) => s + i.count, 0)
  send({ t: 'goal', do: 'give', what: 'dirt', n: 2 }); const done = await until(() => came('done') || came('failed'), 40), e = said.at(-1)
  const got = await until(() => him.inventory.items().filter(i => i.name === 'dirt').reduce((s, i) => s + i.count, 0) - had === 2, 6)
  check('"give me two dirt": he has two more', done && got, { said: e?.is, why: e?.why, lies: e?.lies, i_live: him.health > 0, more: him.inventory.items().filter(i => i.name === 'dirt').reduce((s, i) => s + i.count, 0) - had })
  const bye = Date.now(); body.stdin.end(); check('it leaves when nobody is there any more', await until(() => !him.players.TerpPilot, 4), { ms: Date.now() - bye })
  him.end(); console.log(bad ? `mate_him: ${bad} FAILED` : 'mate_him: all good'); setTimeout(() => process.exit(bad ? 1 : 0), 300)
}
setTimeout(() => { console.log('mate_him: took too long'); process.exit(2) }, 420000).unref()
main().catch(e => { console.log('FAIL', e.stack); process.exit(1) })

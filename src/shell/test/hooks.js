/* Only loaded with --test: lets the stub server look and act where no real mouse or screen exists. */
const fs = require('fs')
module.exports = ({ ORDER, DO, say, setCursor, win, state, changed }) => {
  ORDER['test'] = async m => {
    let out = null
    try {
      if (m.cursor) setCursor(() => m.cursor)
      if (m.changed) changed()
      if (m.crash) win(m.crash).webContents.forcefullyCrashRenderer()
      if (m.js) out = await win(m.window).webContents.executeJavaScript(m.js, true)
      if (m.picture) { const i = await win(m.window).webContents.capturePage(); fs.writeFileSync(m.picture, i.toPNG()); out = i.getSize() }
      if (m.state) out = state()
    } catch (e) { out = { error: String(e) } }
    say({ t: 'test', id: m.id, out })
  }
}

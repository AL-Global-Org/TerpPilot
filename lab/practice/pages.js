/* Shared by the practice pages: tells the test what is in the page after every change. data is what counts, log is what was touched and when. */
const $ = i => document.getElementById(i), ask = new URLSearchParams(location.search), has = o => (ask.get('options') || '').split(',').includes(o);
let data = {}, log = [], n = 0, last = Promise.resolve();
function save() { const body = JSON.stringify({ window: ask.get('name'), n: ++n, data, log }); last = last.then(() => fetch('/state/' + ask.get('run'), { method: 'POST', body, keepalive: true })).catch(() => 0) }
function touch(what) { const t = Date.now(), e = log[log.length - 1]; if (e && e.what === what) e.last = t; else log.push({ what, first: t, last: t }); save() }
const called = e => (e.getAttribute('aria-label') || e.labels?.[0]?.innerText || e.innerText || e.id || e.tagName).trim().split('\n')[0].slice(0, 40);
addEventListener('click', e => { const b = e.target.closest('button,a,[role=switch],input[type=checkbox],input[type=radio]'); if (b) touch('pressed ' + called(b)) }, true);
addEventListener('input', e => touch('typed in ' + called(e.target)), true);
const el = (tag, more = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(more)) k in e ? e[k] = v : e.setAttribute(k, v); e.append(...kids); return e };

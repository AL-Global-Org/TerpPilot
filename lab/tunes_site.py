"""Practice players for tunes_test.py: pages that are built like the results of YouTube, YouTube Music and Spotify, as these were seen without signing in on
2026-12-23. Same roles, names and addresses, an advert first, and a very quiet tone instead of music. The page itself writes down what plays."""
import http.server, io, json, math, struct, threading, urllib.parse, wave

b = io.BytesIO(); f = wave.open(b, "wb"); f.setnchannels(1); f.setsampwidth(2); f.setframerate(8000)
f.writeframes(b"".join(struct.pack("<h", int(300 * math.sin(i / 3))) for i in range(8000 * 60))); f.close(); TONE = b.getvalue()
STYLE = "<meta charset=utf-8><style>body{font:16px system-ui;margin:12px}.r{display:block;margin:14px 0;padding:10px;background:#eee}a,button{display:inline-block;padding:6px}</style>"
SCRIPT = """<audio id=a src=/tone.wav loop></audio><script>
const M=navigator.mediaSession,A=document.getElementById('a');window.did=[];
function start(name,by){M.metadata=new MediaMetadata({title:name,artist:by||'Lab'});did.push(name);return HOLD?new Promise(()=>{}):A.play()}
M.setActionHandler('play',()=>A.play());M.setActionHandler('pause',()=>A.pause());</script>"""
TUBE = """<title>%(title)s - YouTube</title><div id=top><input role=combobox aria-label="Search" value="%(q)s"></div><div id=body></div>%(script)s<script>
const Q=%(json)s,WAIT=%(wait)s,LIST=Q=>[1,2,3,4].map(i=>[`${Q} mix number ${i}`,`lab${Q.replace(/\\W/g,'')}00${i}`]);
function results(){const w='//www.youtube.com/watch?v=';let h=`<div class=r><button>My Ad Center</button><a href="https://www.googleadservices.com/pagead/aclk?sa=1">Buy a trumpet today</a><span>Sponsored</span><a href="${PRE}${w}advertvideo">Watch</a></div>`;
if(NONE)h='<p>No results found</p><p>Try different keywords or remove search filters</p><button>Filters</button><a href="#">Help</a>';else h+=`<div class=r><a href="${PRE}//www.youtube.com/shorts/shortone111">${Q} in ten seconds</a></div>`+LIST(Q).map(([t,k])=>`<div class=r><a class=v title="${t}" href="${PRE}${w}${k}&list=RD${k}"><h3>${t} 2 hours, 4 minutes</h3></a><br><a href="${PRE}//www.youtube.com/@lab">Lab channel</a><button>Action menu</button></div>`).join('');
document.getElementById('body').innerHTML=h;document.querySelectorAll('a').forEach(a=>a.onclick=e=>{e.preventDefault();if(!a.className){did.push('WRONG '+a.textContent);return}history.pushState(0,'',a.href);setTimeout(()=>watch(a.title),120)})}
function watch(t){document.title=t+' - YouTube';document.getElementById('body').innerHTML='<h1>'+t+'</h1><button id=p>Play (k)</button><div role=slider aria-label="Volume" aria-valuenow=50 tabindex=0>volume</div>';
const p=document.getElementById('p'),say=()=>p.textContent=A.paused?'Play (k)':'Pause (k)';A.onplay=A.onpause=say;p.onclick=()=>A.paused?start(t):A.pause();start(t).catch(()=>did.push('blocked'))}
const PRE=location.origin+'/',k=new URLSearchParams(location.search).get('v');onpopstate=()=>location.reload();
if(k){const m=k.match(/^lab(.*)00(\\d)$/);setTimeout(()=>watch(m?`${m[1]} mix number ${m[2]}`:'Some lecture'),60)}else if(location.pathname.includes('results'))setTimeout(results,WAIT);else document.getElementById('body').innerHTML='<h1>Home</h1>'</script>"""
# YouTube Music and Spotify: buttons that say what they play, and that say Pause once it does
ROWS = """<title>%(title)s</title><div id=top>%(box)s</div><div id=chips></div><div id=body></div><hr><button id=bar>Play</button>%(script)s<script>
let Q=%(json)s,NOW=null;const SPOT=%(spot)s,bar=document.getElementById('bar');
function draw(kind){const n=kind=='lists'?[`${Q} classics`,`${Q} for work`,`Late night ${Q}`]:SPOT?[`${Q} by Somebody Else`,`${Q} two by Another`]:[`${Q} Radio`,`${Q} cafe - Lab band`,`Old ${Q} - Lab band`];
document.getElementById('chips').innerHTML=SPOT&&Q?'<a href="#all">All</a><a href="#p" id=lists>Playlists</a><a href="#s">Songs</a>':'';if(SPOT&&Q)document.getElementById('lists').onclick=e=>{e.preventDefault();setTimeout(()=>draw('lists'),150)};
document.getElementById('body').innerHTML=!Q||NONE?'<p>Nothing here</p>':n.map(x=>`<div class=r><button class=play aria-label="Play ${x}">&#9654;</button> <a href="#x">${x}</a> <button aria-label="Add to Liked Songs">+</button></div>`).join('');
if(LID&&Q){const l=document.createElement('nav');l.style='position:fixed;inset:12px;background:#fff';l.innerHTML='<h2>Your Library</h2><p>Create your first playlist</p>';document.body.append(l);setTimeout(()=>l.remove(),900)}
document.querySelectorAll('.play').forEach(b=>b.onclick=()=>{if(OUT){document.getElementById('body').insertAdjacentHTML('afterbegin','<div role=dialog aria-label="Start listening with a free account"><h2>Start listening with a free account</h2><button>Sign up free</button></div>');did.push('asked to sign in');return}
const x=b.getAttribute('aria-label').slice(5);start(x).then(()=>{document.querySelectorAll('.play').forEach(o=>o.setAttribute('aria-label',o.getAttribute('aria-label').replace('Pause ','Play ')));b.setAttribute('aria-label','Pause '+x);bar.textContent='Pause';document.title=SPOT?'Lab band - '+x:document.title})})}
bar.onclick=()=>did.push('WRONG bar');const box=document.querySelector('input');if(box)box.onkeydown=e=>{if(e.key=='Enter'){Q=box.value;setTimeout(()=>draw(),200)}};setTimeout(()=>draw('%(lists)s'),%(wait)s)</script>"""
wait, flags = [80], dict(none=False, out=False, hold=False, lid=False)      # how long the results take; nothing found, signed out, a player that never starts, something over it at first


class Site(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_GET(self):
        at = urllib.parse.urlsplit("http:" + self.path.lstrip("/").join(["//", ""])); q = urllib.parse.parse_qs(at.query); kind = "text/html"
        if self.path == "/tone.wav": body, kind = TONE, "audio/wav"
        else:
            asked = (q.get("search_query") or q.get("q") or [urllib.parse.unquote(at.path.partition("/search/")[2]).removesuffix("/playlists")])[0]
            on = {n.upper(): v for n, v in flags.items()}; script = "<script>const " + ",".join(f"{n}={json.dumps(v)}" for n, v in on.items()) + "</script>" + SCRIPT
            more = dict(q=asked, json=json.dumps(asked), wait=wait[0], script=script, spot="false", box="", lists="lists" if at.path.endswith("/playlists") else ""); host = at.hostname or ""
            if host == "www.youtube.com": page = TUBE % dict(more, title=asked or "Home")
            elif host == "music.youtube.com": page = ROWS % dict(more, title="YouTube Music", box=f'<input role=combobox aria-label="Search songs, albums, artists, podcasts" value="{asked}">')
            elif host == "open.spotify.com": page = ROWS % dict(more, title=f"Search for {asked} | Spotify", spot="true", box='<input role=combobox aria-label="What do you want to play?">')
            else: page = "<title>Budget - my work</title><h1>Budget</h1><textarea aria-label=Notes></textarea>"
            body = ("<!doctype html>" + STYLE + page).encode()
        self.send_response(200); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.end_headers()
        try: self.wfile.write(body)
        except OSError: pass


class Quiet(http.server.ThreadingHTTPServer):
    def handle_error(self, *a): pass         # a browser that is closed hangs up in the middle


server = Quiet(("127.0.0.1", 0), Site); threading.Thread(target=server.serve_forever, daemon=True).start()
AT = f"http://127.0.0.1:{server.server_address[1]}/"          # AT + "//www.youtube.com/results?..." is that page here: the rules see the real address in it

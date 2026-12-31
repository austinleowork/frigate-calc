"""The Frigate multiplier: wins pay 1.2x while the Frigate is up, and nothing changes while it isn't."""
import os, pathlib, sys, json, time, subprocess
sys.dont_write_bytecode = True
ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tempfile
SHOTS = pathlib.Path(tempfile.gettempdir()) / "frigate-shots"; SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8561", "-d", ROOT], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL); time.sleep(1); U = "http://localhost:8561/"; bad = []; errs = []
def ok(c, m):
    print('  ok ' if c else '  BAD', m)
    if not c: bad.append(m)
def sched(up):
    now = int(time.time() * 1000); e = [{"map": "Dam", "start": now - 6e5, "end": now + 3e6}] if up else [{"map": "Dam", "start": now + 36e5, "end": now + 72e5}]
    return json.dumps({"updated": now, "na": {"through": now + 9e7, "frigate": e}, "eu": {"through": now + 9e7, "frigate": []}})
BET = 10000
# game: (what to run, how long until it has paid out, how much of the bet is left on the way in)
PLAYS = {
  'mines': ("g.bal-=10000;g.run={bet:10000,mines:3,at:[22,23,24],open:[0,1,2,3,4,5]};save();cash()", 100),
  'chicken': ("g.bal-=10000;g.run={bet:10000,level:'Easy',lane:6,dead:20};save();cash()", 100),
  'crash': ("g.bal-=10000;g.round={bet:10000,crash:50,t0:Date.now(),auto:0,cashed:0};phase='fly';cashNow(3)", 100),
  'crash half': ("g.bal-=10000;g.round={bet:10000,crash:5,t0:Date.now(),auto:0,cashed:0,half:4,banked:20000};g.bal+=20000;phase='fly';blowUp()", 100),
  'race': ("g.bet=10000;g.bal-=10000;g.racing=10000;w=newWorld(g.level);w.t=60;phase='race';cash()", 100),
  'lockpick': ("g.bal-=10000;g.round={id:'a',bet:10000,lvl:5,spot:50,at:50,hp:1,picks:3,marks:[],opened:true};save();cash()", 100),
  'roulette': ("chip=1000;for(let i=0;i<10;i++)place('red');for(let i=0;i<5;i++)place('black');Math.random=()=>ORDER.indexOf('1')/ORDER.length+1e-6;spin();quick=true", 9000),
  'baccarat': ("Math.random=(s=>()=>(s=(s*16807)%2147483647)/2147483647)(7);g.bets.P=10000;ui();deal();quick=true", 9000),
}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox", "--host-resolver-rules=MAP *.firebaseio.com 127.0.0.1:1", "--no-proxy-server"])
    def page(up, size=(1200, 800), bal=1000000):
        c = b.new_context(viewport={"width": size[0], "height": size[1]})
        c.route("**/*", lambda r: r.fulfill(status=200, content_type="application/json", body=sched(up)) if 'schedule.json' in r.request.url else r.continue_() if 'localhost' in r.request.url else r.abort())
        c.add_init_script("if(!localStorage['frigate-bank'])localStorage['frigate-bank']='%s'" % json.dumps({"bal": bal, "best": bal, "refills": 0}))
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e))); return g
    bal = lambda g: g.evaluate("JSON.parse(localStorage['frigate-bank']).bal")
    for name, (js, ms) in PLAYS.items():
        got = {}
        for up in (False, True):
            g = page(up); g.goto(U + name.split()[0] + '.html'); g.wait_for_timeout(500); g.evaluate("()=>{" + js + "}"); g.wait_for_timeout(ms); got[up] = bal(g) - 1000000
            if up: toast = g.evaluate("(document.getElementById('boost')||{}).textContent")
            g.context.close()
        if got[False] > 0: ok(got[True] == got[False] + int(got[False] * .2 + 1e-6) and 'multiplier' in (toast or ''), f"{name}: {got[False]} normally, {got[True]} with the Frigate up | {toast}")
        else: ok(got[True] == got[False], f"{name}: a loss stays a loss {got}")
    g = page(True); g.goto(U + 'mines.html'); g.wait_for_timeout(1500); ok('The Frigate is up' in g.inner_text('#boost'), g.inner_text('#boost').replace('\n', ' ')); g.screenshot(path=str(SHOTS / 'boost_up.png'))
    g.goto(U + 'poker.html'); g.wait_for_timeout(1500); ok(g.evaluate("!document.getElementById('boost') && Bank.win(5000)===0") and bal(g) == 1000000, 'poker has no multiplier')
    g.goto(U + 'crash.html'); g.wait_for_timeout(1500); ok(g.evaluate("Bank.win(-500)===0&&Bank.win(0)===0"), 'losing pays nothing')
    for nm, size in (('d', (1200, 800)), ('m', (390, 844))):
        g = page(True, size); g.goto(U + 'blackjack.html'); g.wait_for_timeout(1500); g.evaluate("Bank.win(1000);Bank.win(500)"); g.wait_for_timeout(500); ok('+300' in g.inner_text('#boost') and g.evaluate("document.documentElement.scrollWidth<=innerWidth"), nm + ' two wins add up on one banner'); g.screenshot(path=str(SHOTS / f'boost_{nm}.png'))
    for bank, me, seen in (({"bal": 5000, "best": 5000, "refills": 0}, 0, True), ({"bal": 55000, "best": 55000, "refills": 0}, 0, True), ({"bal": 5000, "best": 5000, "refills": 2}, 0, False), ({"bal": 5000, "best": 5000, "refills": 0}, 1, False), ({"bal": 1, "best": 3e9, "refills": 0, "lvl": 4}, 0, False)):
        g = page(False); g.goto(U + 'calc.html'); g.evaluate("([b,m])=>{localStorage['frigate-bank']=JSON.stringify(b);if(m)localStorage['frigate-me']=JSON.stringify({id:'a'.repeat(16),key:'b'.repeat(24),name:'x'})}", [bank, me]); g.goto(U + 'garage.html'); g.wait_for_timeout(300); ok(g.is_visible('.stars') == seen, f"new player tour {'shows' if seen else 'hides'} for {bank} nickname {bool(me)}")
srv.kill(); print('bad', bad, errs); sys.exit(1 if bad or errs else 0)

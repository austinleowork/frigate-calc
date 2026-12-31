"""Barn Find: the money always adds up, a refresh can't change or repay a lot, and it plays on desktop and phone."""
import os, pathlib, sys, json, time, subprocess, tempfile
sys.dont_write_bytecode = True
ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
SHOTS = pathlib.Path(tempfile.gettempdir()) / "frigate-shots"; SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8571", "-d", ROOT], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL); time.sleep(1); U = "http://localhost:8571/barn.html"; bad = []; errs = []
def ok(c, m):
    print('  ok ' if c else '  BAD', m)
    if not c: bad.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    def page(size=(1200, 800), bal=1000000, up=False, fast=True):
        now = int(time.time() * 1000); s = json.dumps({"updated": now, **{k: {"through": now + 9e7, "frigate": [{"map": "Dam", "start": now - 6e5, "end": now + 3e6}] if up else []} for k in ('na', 'eu')}})
        c = b.new_context(viewport={"width": size[0], "height": size[1]}, reduced_motion='reduce' if fast else 'no-preference')
        c.route("**/*", lambda r: r.fulfill(status=200, content_type="application/json", body=s) if 'schedule.json' in r.request.url else r.continue_() if 'localhost' in r.request.url else r.abort())
        c.add_init_script("if(!localStorage['frigate-bank'])localStorage['frigate-bank']='%s'" % json.dumps({"bal": bal, "best": bal, "refills": 0}))
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e))); g.goto(U); g.wait_for_timeout(400); return g
    bal = lambda g: g.evaluate("JSON.parse(localStorage['frigate-bank']).bal")
    idle = lambda g: g.wait_for_function("()=>!busy && performance.now()>lock")
    rig = lambda g, **k: g.evaluate("k=>{Object.assign(g.lot,k);save();ui()}", k)
    def buy(g):
        while g.inner_text('#go') != 'Pull the tarp': g.click('#go'); idle(g)
    g = page(); g.click('#go'); ok(bal(g) == 999900, 'paddle costs 10%'); rig(g, k=7, boss=2, gus=0, signs=[2, 2, 2, 2]); g.click('.clue >> nth=0'); g.click('.clue >> nth=2'); ok(g.locator('.clue:not(:disabled)').count() == 0, 'two looks, no more')
    idle(g); buy(g); ok(bal(g) == 999900 - 500 + 6000, 'won at 500, race car banked'); ok('999,400' in g.inner_text('#bal') and 'race' not in g.inner_text('#msg'), 'and the page keeps quiet about it: ' + g.inner_text('#bal'))
    g.reload(); g.wait_for_timeout(400); ok(g.inner_text('#go') == 'Pull the tarp' and '999,400' in g.inner_text('#bal'), 'refresh before the tarp keeps the lot'); g.click('#go'); idle(g); ok(bal(g) == 1005400 and 'You win 5,500' in g.inner_text('#msg'), g.inner_text('#msg')); g.reload(); g.wait_for_timeout(300); ok(bal(g) == 1005400 and g.evaluate("g.found.racer") == 1, 'refresh after pays nothing more')
    g.click('#go'); rig(g, k=0, boss=6, gus=1); g.click('#go'); idle(g); lot = g.evaluate("JSON.stringify(g.lot)"); m = bal(g); g.reload(); g.wait_for_timeout(300); ok(g.evaluate("JSON.stringify(g.lot)") == lot and bal(g) == m, 'refresh mid auction changes nothing'); g.click('#no'); idle(g); ok(bal(g) == m and g.evaluate("g.lot") is None and 'The Boss lost' in g.inner_text('#msg'), 'walk away: ' + g.inner_text('#msg'))
    q = page(bal=1000000); q.click('#go'); rig(q, k=9, boss=-1, gus=-1); r = q.context.new_page(); r.goto(U); r.wait_for_timeout(300); r.click('#go'); idle(r); r.click('#go'); idle(r); m = bal(r); q.evaluate("tap()"); q.wait_for_timeout(600); ok(m == 1000000 - 100 - 200 + 25000 and bal(q) == m, f'two tabs, one Frigate {m}')
    f = page(up=True); f.wait_for_timeout(1500); f.click('#go'); rig(f, k=6, boss=-1, gus=-1); f.click('#go'); idle(f); f.click('#go'); idle(f); ok(bal(f) == 1000000 - 100 - 200 + 3000 + 540, f'Frigate multiplier on the profit {bal(f)}')
    z = page(bal=105); z.click('#go'); rig(z, boss=14, gus=14)
    while z.is_enabled('#go'): z.click('#go'); idle(z)
    ok(z.is_disabled('#go') and z.is_enabled('#no'), 'broke bidder can still walk: ' + z.inner_text('#go')); z.click('#no'); idle(z); ok(z.inner_text('#go') == 'Refill 5,000', 'then refill'); z.click('#go'); ok(bal(z) == 5000, 'refilled')
    # A few hundred real lots, with the bank checked against the rules every time
    a = page(bal=50000000); wrong = a.evaluate("""async()=>{ window.setTimeout = (f => (h, ms, ...x) => f(h, 0, ...x))(window.setTimeout); let wrong = 0, wins = 0;
      for (let q = 0; q < 250; q++) { lock = 0; const m0 = g.bal; view = null; next(); const l = { ...g.lot }, fee = l.size * FEE; look(pick(CLUES)); let t = 0; const stop = Math.floor(Math.random() * 12);
        while (g.lot && g.lot.phase !== 'won' && g.lot.at + 1 < STEPS.length && t++ < stop) { lock = 0; await bid(); }
        let want = m0 - fee; if (g.lot && g.lot.phase === 'won') { want += FINDS[l.k].worth * l.size - g.lot.paid; wins++; lock = 0; await unveil(); } else await walk(); if (Math.abs(g.bal - want) > 1 || g.lot) wrong++; }
      return [wrong, wins]; }"""); ok(wrong[0] == 0 and wrong[1] > 20, f'250 lots, {wrong[1]} bought, {wrong[0]} with the wrong money')
    for nm, size in (('d', (1200, 800)), ('m', (390, 844))):
        g = page(size, 250000, fast=False); g.click('#go'); g.wait_for_timeout(900); rig(g, k=6, boss=2, gus=2, signs=[2, 1, 2, 0]); g.click('.clue >> nth=1'); g.click('.clue >> nth=2'); g.wait_for_timeout(500); g.click('#go'); idle(g); g.screenshot(path=str(SHOTS / f'barn_{nm}1.png')); ok(g.evaluate("(r=>r.bottom<=innerHeight)(document.getElementById('go').getBoundingClientRect())") and g.evaluate("document.documentElement.scrollWidth<=innerWidth"), nm + ' button on screen, no sideways scroll'); buy(g); g.click('#go'); idle(g); g.wait_for_timeout(300); g.screenshot(path=str(SHOTS / f'barn_{nm}2.png')); g.wait_for_timeout(900)
srv.kill(); print('bad', bad, errs); sys.exit(1 if bad or errs else 0)

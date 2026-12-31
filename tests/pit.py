"""Pit Stop: a stop played with a real mouse and keyboard, money that adds up, refreshes, two tabs, and the layout."""
import os, pathlib, sys, json, time, subprocess, tempfile
sys.dont_write_bytecode = True
ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
SHOTS = pathlib.Path(tempfile.gettempdir()) / "frigate-shots"; SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8572", "-d", ROOT], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL); time.sleep(1); U = "http://localhost:8572/pit.html"; bad = []; errs = []
def ok(c, m):
    print('  ok ' if c else '  BAD', m)
    if not c: bad.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    def page(size=(1200, 800), bal=1000000, up=False):
        now = int(time.time() * 1000); s = json.dumps({"updated": now, **{k: {"through": now + 9e7, "frigate": [{"map": "Dam", "start": now - 6e5, "end": now + 3e6}] if up else []} for k in ('na', 'eu')}})
        c = b.new_context(viewport={"width": size[0], "height": size[1]})
        c.route("**/*", lambda r: r.fulfill(status=200, content_type="application/json", body=s) if 'schedule.json' in r.request.url else r.continue_() if 'localhost' in r.request.url else r.abort())
        c.add_init_script("if(!localStorage['frigate-bank'])localStorage['frigate-bank']='%s'" % json.dumps({"bal": bal, "best": bal, "refills": 0}))
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e))); g.goto(U); g.wait_for_timeout(400); return g
    bal = lambda g: g.evaluate("JSON.parse(localStorage['frigate-bank']).bal")
    def stop(g, down, up):                                        # a whole stop, as a player would
        down(); up(); g.wait_for_function("phase==='wheel'")
        for i in range(4): down(); g.wait_for_function("k=>S.k>k||S.down!==null&&needle(now())>.8", arg=i, polling=8); up(); g.wait_for_timeout(60)
        down(); g.wait_for_function("phase!=='fuel'||S.down!==null&&tank(now())>=1", polling=8); up(); g.wait_for_function("phase==='light'&&now()>=S.green", polling=8); down(); up()
    done = lambda g: g.wait_for_function("phase==='done'")
    # Slow rivals, so where this lands never depends on how fast the test machine is
    easy = lambda g: g.evaluate("RACES.sunday.par=[60,61,62,63,64]")
    g = page(); easy(g); g.hover('#main'); stop(g, g.mouse.down, g.mouse.up); ok(g.evaluate("S.place") == 1, 'mouse: out in first'); ok(g.evaluate("S.wheels.length") == 4 and g.evaluate("S.clock") > 3, 'four wheels, sensible clock ' + str(g.evaluate("S.clock")))
    lost = g.evaluate("S.bad"); want = 1000000 - 1000 + (0 if lost else 1600); ok(bal(g) == want and '999,000' in g.inner_text('#bal'), f'banked {bal(g)}, hidden until the flag'); done(g); ok(('You lose' if lost else 'You win 600') in g.inner_text('#msg'), g.inner_text('#msg')); g.wait_for_timeout(100)
    g.reload(); g.wait_for_timeout(300); ok(bal(g) == want, 'refresh after pays nothing more')
    k = page(); easy(k); stop(k, lambda: k.keyboard.down('Space'), lambda: k.keyboard.up('Space')); ok(k.evaluate("S.place") == 1, 'keyboard works too'); lost = k.evaluate("S.bad"); k.reload(); k.wait_for_timeout(300); ok(bal(k) == 1000000 - 1000 + (0 if lost else 1600), 'refresh during the drive still pays')
    to_light = "f=>{S.k=4;S.mark=null;S.wheels=[0,0,0,0].map(()=>({q:.9,risk:0}));S.clock=5;S.fuel=f;phase='light';S.t0=now()-400;S.green=now()+9e4}"
    def begin(z): z.evaluate("press()"); z.wait_for_function("phase==='wheel'")
    m = page(); begin(m); ok(bal(m) == 999000, 'bet taken up front'); m.reload(); m.wait_for_timeout(300); ok(bal(m) == 999000 and 'walked out' in m.inner_text('#msg'), 'leaving mid-stop loses the bet'); m.reload(); m.wait_for_timeout(300); ok(bal(m) == 999000, 'but only once')
    w = page(); w.click('#main'); w.wait_for_function("phase==='wheel'"); w.wait_for_timeout(1500); ok(w.evaluate("clockAt(now())") == 0 and w.inner_text('#main') == 'Hold to start', 'the clock waits for you'); w.keyboard.press('Space'); w.wait_for_timeout(300); ok(w.evaluate("clockAt(now())") == 0, 'a stray tap does not start it'); w.keyboard.down('w'); w.wait_for_timeout(300); ok(0 < w.evaluate("clockAt(now())") < 2 and w.evaluate("S.down!==null"), 'holding W starts it'); w.keyboard.up('w')
    j = page(); easy(j); begin(j); j.evaluate(to_light, 1); j.evaluate("press()"); ok(abs(j.evaluate("S.clock") - 6.2) < .01 and j.evaluate("S.jump"), 'leaving on red adds 1.2 seconds'); done(j); ok(bal(j) == 1000600, 'full tank and tight wheels always finish')
    e = page(); begin(e); e.evaluate(to_light, 0); e.evaluate("press()"); done(e); ok(bal(e) == 999000 and 'out of fuel' in e.inner_text('#msg'), 'empty tank: ' + e.inner_text('#msg'))
    f = page(up=True); easy(f); f.wait_for_timeout(1200); begin(f); f.evaluate(to_light, 1); f.evaluate("press()"); done(f); ok(bal(f) == 1000720, f'Frigate multiplier on the profit {bal(f)}')
    q = page(); easy(q); begin(q); q.evaluate(to_light, 1); r = q.context.new_page(); r.goto(U); r.wait_for_timeout(300); q.evaluate("press()"); q.wait_for_timeout(300); ok(bal(q) == 999000 and bal(r) == 999000, f'two tabs: the old one cannot pay {bal(r)}')
    z = page(bal=50); ok(z.is_visible('#refill') and z.inner_text('#main') == 'Free practice', 'broke: refill or practice'); easy(z); begin(z); z.evaluate(to_light, 1); z.evaluate("press()"); done(z); ok(bal(z) == 50, 'practice pays nothing'); z.wait_for_timeout(100); z.click('#refill'); ok(bal(z) == 5000, 'refilled')
    h = page(bal=9000000); caps = []
    for i in range(3): h.click(f'.rc >> nth={i}'); h.click('#max'); caps.append(h.evaluate("g.bet"))
    ok(caps == [100000, 250000, 500000], f'top bets {caps}'); h.click('.rc >> nth=0'); ok(h.evaluate("g.bet") == 100000, 'going back to a smaller race lowers the bet')
    # Every payout, without the pictures
    wrong = h.evaluate("""()=>{let wrong=0;for(const id of IDS)for(let q=0;q<400;q++){g.race=id;g.bet=100;phase='idle';lock=0;const m=g.bal;start();const f=Math.random();S.k=4;S.mark=null;S.clock=RACES[id].par[0]-1+Math.random()*4;S.fuel=f;S.wheels=[0,0,0,0].map(()=>({q:.7,risk:Math.random()*.3}));phase='light';S.t0=now()-400;S.green=now()-1;S.mark=S.green;press();const want=S.bad?0:Math.floor(100*RACES[id].pays[S.times.filter(t=>t<S.clock).length]);if(g.bal!==m-100+want)wrong++;}phase='idle';S=null;return wrong}"""); ok(wrong == 0, f'1,200 stops, {wrong} with the wrong money')
    for nm, size in (('d', (1200, 800)), ('m', (390, 844))):
        g = page(size, 250000); g.screenshot(path=str(SHOTS / f'pit_{nm}1.png')); ok(g.evaluate("$('main').getBoundingClientRect().bottom<=innerHeight") and g.evaluate("document.documentElement.scrollWidth<=innerWidth"), nm + ' button on screen, no sideways scroll'); begin(g); g.evaluate(to_light, 1); g.evaluate("press()"); g.wait_for_timeout(3000); g.screenshot(path=str(SHOTS / f'pit_{nm}2.png'))
srv.kill(); print('bad', bad, errs); sys.exit(1 if bad or errs else 0)

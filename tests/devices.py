"""One save on two devices, using a fake database: nothing gets lost, nothing pays twice, and one device plays at a time."""
import os, pathlib, sys, tempfile, json
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
SHOTS = pathlib.Path(tempfile.gettempdir()) / "frigate-shots"; SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
import fake_db as fb
fb.run(8573); U = "http://localhost:8573/"; bad = []; errs = []
def ok(c, m):
    print('  ok ' if c else '  BAD', m)
    if not c: bad.append(m)
with sync_playwright() as p:
    # Goodbye messages skip the test's own blocking, so the real database is cut off in the browser itself
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox", "--host-resolver-rules=MAP *.firebaseio.com 127.0.0.1:1", "--proxy-bypass-list=*.firebaseio.com"])
    def device(bal, size=(1200, 800), **more):
        c = b.new_context(viewport={"width": size[0], "height": size[1]}); keep = {'frigate-bank': json.dumps({"bal": bal, "best": bal, "refills": 0, "lvl": more.pop('lvl', 0)}), **{'frigate-' + k.replace('_', '-'): v if isinstance(v, str) else json.dumps(v) for k, v in more.items()}}
        c.add_init_script("window.SAVE_DB='http://localhost:8573';if(!localStorage['frigate-bank'])Object.assign(localStorage,%s)" % json.dumps(keep)); c.route("**/*", lambda r: r.continue_() if 'localhost' in r.request.url else r.abort()); return c
    def page(c, f='garage.html'):
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(f + str(e))); g.goto(U + f); g.wait_for_timeout(250); return g
    settle = lambda g: (g.wait_for_function("Sync.state==='ok'"), g.wait_for_timeout(150))
    go = lambda g, f: (g.goto(U + f), settle(g))
    bank = lambda g: g.evaluate("JSON.parse(localStorage['frigate-bank'])"); bal = lambda g: bank(g)['bal']
    cloud = lambda code: json.loads(fb.db['saves'][code]['s'])['k']; cbal = lambda code: json.loads(cloud(code)['frigate-bank'])['bal']
    spend = lambda g, by: g.evaluate("by=>{const x=Bank.link({},'bal');x.bal+=by}", by)
    saved = lambda g, code: (g.wait_for_function("()=>{const l=JSON.parse(localStorage['frigate-link']);return l.base.bal===JSON.parse(localStorage['frigate-bank']).bal}", timeout=15000), ok(cbal(code) == bal(g), f'the shared save has {cbal(code)}'))
    lost = lambda g: g.wait_for_selector('#otherdevice button', timeout=9000)
    def link(g, code, mine=False):
        g.fill('#devin', code.lower().replace('-', ' ')); g.click('#dev form button'); g.wait_for_selector('#devtheirs'); g.screenshot(path=str(SHOTS / 'devices_pick.png')); g.click('#devmine' if mine else '#devtheirs'); g.wait_for_selector('#devcode'); settle(g)
    def new(g): g.click('#devnew'); g.wait_for_selector('#devcode'); return g.inner_text('#devcode')

    A = device(5000000000, lvl=6, own_flat='1', best_flat='9.5', me={"id": "a" * 16, "key": "b" * 24, "name": "Austin"}); a = page(A); code = new(a); ok(cbal(code) == 5000000000, 'made ' + code)
    C = device(7000, (390, 844), lvl=1, own_ellis='1', own_flat='1', best_flat='8.9', me={"id": "c" * 16, "key": "d" * 24, "name": "Phone"}, poker_key={"x": 1}); c = page(C); fb.put(fb.db, ['players', 'c' * 16], {'name': 'Phone'}); link(c, code)
    k = bank(c); ok(k['bal'] == 5000000000 and k['lvl'] == 6 and k['best'] == 5000000000, f"phone has {k['bal']}, level {k['lvl']}"); ok(c.evaluate("[localStorage['frigate-own-flat'],localStorage['frigate-own-ellis'],localStorage['frigate-best-flat'],JSON.parse(localStorage['frigate-me']).name,localStorage['frigate-poker-key']].join()") == '1,1,8.9,Austin,{"x": 1}', 'cars from both, best time, one name, poker key stays put'); ok('c' * 16 not in fb.db['players'], 'the old leaderboard row is gone')
    lost(a); ok('another device' in a.inner_text('#otherdevice'), 'the computer notices right away'); a.screenshot(path=str(SHOTS / 'devices_lost.png')); a.evaluate("Bank.refill()"); ok(bal(a) == 5000000000, 'and nothing it does sticks')
    spend(c, 250); saved(c, code); a.click('#otherdevice button'); a.wait_for_load_state(); settle(a); ok(bal(a) == 5000000250 and a.evaluate("localStorage['frigate-own-ellis']") == '1', 'computer takes over with the new balance and the car'); lost(c)

    # moving between pages right after a win, over and over
    for i in range(6): spend(a, 100); a.goto(U + ('pit.html' if i % 2 else 'slots.html')); a.wait_for_timeout(30 * i)
    settle(a); ok(bal(a) == 5000000850, f'six quick page changes keep every win {bal(a)}'); saved(a, code)
    c.reload(); settle(c); ok(bal(c) == 5000000850, 'phone agrees'); lost(a)

    # the answer to a save goes missing: it must not count twice
    c.evaluate("window.realFetch=fetch;window.fetch=async(u,o)=>{const r=await realFetch(u,o);if(o&&o.method==='POST'&&u.includes('PATCH')){window.fetch=realFetch;throw 1}return r}"); spend(c, 1000); c.wait_for_timeout(4200); saved(c, code); a.reload(); settle(a); ok(bal(a) == 5000001850, f'a lost answer counts once {bal(a)}')
    # played offline on one device while the other kept going
    lost(c); c.reload(); settle(c); lost(a); C.set_offline(True); spend(c, 5000); c.wait_for_timeout(3600); a.reload(); settle(a); spend(a, -300); saved(a, code); C.set_offline(False); lost(c); c.reload(); settle(c); ok(bal(c) == 5000001850 + 5000 - 300, f'offline winnings and the other device add up {bal(c)}'); saved(c, code)
    # two pages open on one device
    c2 = page(C, 'plinko.html'); settle(c2); spend(c, 10); spend(c2, 20); saved(c, code); ok(bal(c) == bal(c2) == 5000006580, f'two tabs on one phone {bal(c2)}'); a.reload(); settle(a); ok(bal(a) == 5000006580, 'computer agrees'); lost(c); lost(c2)
    c.reload(); settle(c); c2.wait_for_timeout(800); settle(c2); ok(c2.locator('#otherdevice').count() == 0, 'taking over in one tab wakes the other')

    # the same crash flight on both devices
    lost(a); go(a, 'crash.html'); a.evaluate("g.bet=1000;press();g.round.crash=50;save()"); m = bal(a); saved(a, code); go(c, 'crash.html'); ok(bal(c) == m and c.evaluate("!!g.round&&phase==='fly'"), 'the flight moved to the phone'); c.wait_for_timeout(1500); c.evaluate("document.getElementById('go').click()"); won = bal(c); ok(won > m, f'cashed out on the phone {won - m}')
    lost(a); a.evaluate("document.getElementById('go').disabled=false;document.getElementById('go').onclick&&document.getElementById('go').onclick()"); saved(c, code); a.reload(); settle(a); ok(bal(a) == won, f'and only there {bal(a)}')
    # both finish it before either hears about the other
    go(a, 'crash.html'); a.evaluate("lock=0;g.bet=1000;press();g.round.crash=50;save()"); m = bal(a); saved(a, code); go(c, 'crash.html'); a.wait_for_timeout(100); r = c.evaluate("""([L,m])=>{const k=Sync.collect(),b=JSON.parse(k['frigate-bank']),at=x=>JSON.stringify({...b,bal:x}),hash=s=>{let h=5381;for(let i=0;i<s.length;i++)h=h*33^s.charCodeAt(i);return(h>>>0)+1},base={bal:m,refills:b.refills,h:Object.fromEntries(Object.entries(k).map(([a,v])=>[a,hash(v)]))};const S={...k,'frigate-bank':at(m+1500),'frigate-crash':'{"s":1}'},l={...k,'frigate-bank':at(m+1700),'frigate-crash':'{"l":1}'};return JSON.parse(Sync.join(S,l,base)['frigate-bank']).bal}""", [0, m]); ok(r == m + 1500, 'the same bet finished twice pays once')
    # opening the wrong way round
    P = device(9000000, (390, 844), lvl=2, wrong='1'); q = page(P); E = device(5000); e = page(E); c3 = new(e); q.goto(U + 'garage.html#link=' + c3); q.wait_for_selector('#devmine'); ok('9,000,000' in q.inner_text('#devmine') and '5,000' in q.inner_text('#devtheirs'), 'shows both saves first: ' + q.inner_text('#devmine')); q.click('#devmine'); q.wait_for_selector('#devcode'); settle(q); ok(bal(q) == 9000000 and cbal(c3) == 9000000, 'kept the balance they picked')
    ok(json.loads(json.loads(q.evaluate("localStorage['frigate-before-link']"))['frigate-bank'])['bal'] == 9000000, 'the old save is backed up in the browser')
    lost(e); e.reload(); settle(e); ok(bal(e) == 9000000, 'the other device gets it'); lost(q); q.reload(); settle(q); spend(q, 77); q.click('#devundo'); q.click('#devundo'); q.wait_for_selector('#devnew'); ok(bal(q) == 9000000 and not q.evaluate("localStorage['frigate-link']||''"), 'undo brings back the old save')
    e.reload(); settle(e); e.click('#devoff'); e.click('#devoff'); e.wait_for_selector('#devnew'); ok(bal(e) >= 9000000, 'stop syncing keeps the chips'); q.fill('#devin', 'AAAA-BBBB-2222'); q.click('#dev form button'); q.wait_for_timeout(300); ok('Nobody has' in q.inner_text('#devnote'), q.inner_text('#devnote')); q.fill('#devin', 'nope'); q.click('#dev form button'); ok('looks like' in q.inner_text('#devnote'), q.inner_text('#devnote'))
    X = device(4321); x = page(X); x.evaluate("(()=>{let s='';for(let k=4194304;k>=1;k/=2)try{localStorage.setItem('zz',s+'x'.repeat(k));s+='x'.repeat(k)}catch{}})()"); x.fill('#devin', code); x.click('#dev form button'); x.click('#devtheirs'); x.wait_for_timeout(500); ok('no room' in x.inner_text('#devnote') and bal(x) == 4321 and not x.evaluate("localStorage['frigate-link']||''"), 'no room for a backup: nothing changes')
    ok(x.evaluate("new Set(Array.from({length:500},()=>Sync.clean('k7qm 4xwp 9rtd'))).size") == 1 and __import__('re').fullmatch('([A-HJKMNP-Z2-9]{4}-){2}[A-HJKMNP-Z2-9]{4}', code) is not None, 'long random code, pasted any way: ' + code)
    # a wiped browser
    W = device(5000); w = page(W); link(w, code); ok(bal(w) == cbal(code) and bank(w)['lvl'] == 6, f'a wiped browser gets it all back {bal(w)}')
    # poker: chips on the table while another device takes over
    go(w, 'poker.html'); m = bal(w); w.evaluate("localStorage['frigate-poker']=JSON.stringify({code:'ABCDE',sid:'x',paid:500,last:500})"); go(a, 'garage.html'); lost(w); w.evaluate("refund('back')"); ok(bal(w) == m + 500, 'poker chips still come back'); saved(a, code); w.reload(); w.wait_for_timeout(600); settle(w); ok(bal(w) == m + 500, f'and reach the shared save {bal(w)}'); saved(w, code)
    # before the rules are published, or with the database down, everything still plays
    fb.down['on'] = True; go2 = page(W, 'pit.html'); go2.wait_for_timeout(700); ok(go2.locator('#otherdevice').count() == 0 and go2.evaluate("Sync.state") == 'shut', 'database shut: the game still opens'); m = bal(go2); spend(go2, 40); ok(bal(go2) == m + 40, 'and still saves here'); n = page(device(5000)); n.click('#devnew'); n.wait_for_timeout(400); ok('switched on' in n.inner_text('#devnote'), n.inner_text('#devnote')); fb.down['on'] = False; saved(go2, code)
    # every page, linked, on the first visit
    for f in sorted(x.name for x in fb.ROOT.glob('*.html') if 'const Sync' in x.read_text()):
        g = page(W, f); settle(g); bad.append(f) if g.locator('#otherdevice').count() else None; g.close()
    ok(bal(go2) == m + 40, f'opening every page moves no chips {bal(go2)}')
    for nm, s in (('d', (1200, 800)), ('m', (390, 844))):
        g = page(device(1234567, s, lvl=3)); g.locator('#dev').screenshot(path=str(SHOTS / f'devices_{nm}1.png')); new(g); g.locator('#dev').screenshot(path=str(SHOTS / f'devices_{nm}2.png')); ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"), nm + ' no sideways scroll')
print('bad', bad, errs[:5]); os._exit(1 if bad or errs else 0)

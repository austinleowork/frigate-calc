"""Buy levels and check what they unlock."""
import os, pathlib, sys, tempfile
sys.dont_write_bytecode = True
ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
SHOTS = pathlib.Path(tempfile.gettempdir()) / "frigate-shots"; SHOTS.mkdir(exist_ok=True)
import subprocess,time,json
from playwright.sync_api import sync_playwright
srv=subprocess.Popen([sys.executable,"-m","http.server","8551","-d",ROOT],stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL);time.sleep(1);U="http://localhost:8551/";bad=[]
def ok(c,m):print('  ok ' if c else '  BAD',m);bad.append(m) if not c else 0
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None,args=["--no-sandbox"]);er=[]
  def ctx(w,h,bank):
    c=b.new_context(viewport={"width":w,"height":h});c.add_init_script("if(!localStorage['frigate-bank'])localStorage['frigate-bank']='%s'"%json.dumps(bank));c.route("**/*",lambda r:r.continue_() if 'localhost' in r.request.url and 'schedule.json' not in r.request.url else r.abort());g=c.new_page();g.on("pageerror",lambda e:er.append(g.url[-16:]+str(e)));return g
  bk=lambda g:g.evaluate("JSON.parse(localStorage['frigate-bank'])")
  g=ctx(1300,900,{"bal":4000,"best":5000,"refills":0});g.goto(U+'garage.html');ok(g.is_disabled('#lvgo') and '50K' in g.inner_text('#lvgo'),g.inner_text('#lvgo'));ok('50,000' in g.inner_text('#fuel'),g.inner_text('#fuel'));g.click('#fuel');g.wait_for_timeout(1000);g.click('#lvgo');ok('again' in g.inner_text('#lvgo'),g.inner_text('#lvgo'));g.click('#lvgo');k=bk(g);ok(k['bal']==4000 and k['lvl']==1,'bought level 1: %s'%k);ok(g.evaluate("document.querySelectorAll('#felts .sw:not(:disabled)').length")==2,'one felt unlocked');g.click('#felts .sw >> nth=1')
  g.goto(U+'blackjack.html');ok(g.evaluate("getComputedStyle(document.querySelector('#felt stop')).stopColor")=='rgb(163, 58, 76)','blackjack wears it');g.click('#mfree');ok(g.evaluate("getComputedStyle(document.querySelector('#felt stop')).stopColor")=='rgb(47, 111, 168)','free bet stays blue');ok(g.evaluate("document.querySelector('[data-add=\"10000000\"]').hidden"),'10M chip locked')
  g.evaluate("Bank.refill()");ok(bk(g)['lvl']==1,'refill keeps the level')
  for nm,w,h in(('d',1300,900),('m',390,844)):
    g=ctx(w,h,{"bal":2500000000000,"best":2500000000000,"refills":0});g.goto(U+'garage.html');spent=0
    for i in range(12):g.click('#lvgo');g.click('#lvgo')
    k=bk(g);ok(k['lvl']==12 and 2500000000000-k['bal']==g.evaluate("Bank.PRICE.reduce((a,b)=>a+b)"),'all 12 levels, left %d'%k['bal']);ok(g.is_hidden('#lvgo'),g.inner_text('#lvnext'));g.click('#felts .sw >> nth=6');g.click('#backs .sw >> nth=6');g.evaluate("document.querySelector('#lv details').open=true");g.wait_for_timeout(1500);g.screenshot(path=str(SHOTS/f"lv{nm}_ga.png"),full_page=False)
    for f in('blackjack','baccarat','roulette','craps','derby','show','slots','plinko','stack','mines','crash','chicken'):
      g.goto(U+f+'.html');g.wait_for_timeout(350);n=g.evaluate("[...document.querySelectorAll('.chip')].filter(e=>e.offsetParent).map(e=>e.textContent).join(' ')")
      if f in('slots','plinko','stack'):g.click('#max');n='top bet '+g.inner_text('#bet')
      if f in('mines','crash','chicken'):
        for _ in range(24):
          if g.is_enabled('#more'):g.click('#more')
        n='bet '+g.inner_text('#bet')+' over '+str(g.evaluate("(e=>e.scrollWidth-e.clientWidth)(document.getElementById('bet'))"))
      print('    ',nm,f,n,'overflow',g.evaluate("document.documentElement.scrollWidth-innerWidth"));g.screenshot(path=str(SHOTS/f"lv{nm}_{f}.png"))
  g=ctx(1300,900,{"bal":7300000000,"best":9e9,"refills":3,"lvl":7});g.goto(U+'garage.html');g.click('#lvgo');g.wait_for_timeout(200);g.screenshot(path=str(SHOTS/"lvg.png"));g.evaluate("localStorage['frigate-look']=JSON.stringify({felt:3,back:4})");g.goto(U+'poker.html');g.wait_for_timeout(500);g.click('#practice');g.wait_for_timeout(5000);g.screenshot(path=str(SHOTS/"lvp.png"));print('bad',bad,er)
srv.kill()
sys.exit(1 if bad or er else 0)

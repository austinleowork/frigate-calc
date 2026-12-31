"""Play the same saved bet in two tabs. GLITCH means it paid twice."""
import os, pathlib, sys, tempfile
sys.dont_write_bytecode = True
ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
SHOTS = pathlib.Path(tempfile.gettempdir()) / "frigate-shots"; SHOTS.mkdir(exist_ok=True)
import subprocess,time,sys
from playwright.sync_api import sync_playwright
D=ROOT;srv=subprocess.Popen([sys.executable,"-m","http.server","8501","-d",D],stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL);time.sleep(1);U="http://localhost:8501/"
bad=[]
def bal(p):return p.evaluate("JSON.parse(localStorage['frigate-bank']).bal")
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None,args=["--no-sandbox"])
  def two(f):
    c=b.new_context();c.route("**/*",lambda r:r.continue_() if 'localhost' in r.request.url and 'schedule.json' not in r.request.url else r.abort());a=c.new_page();a.goto(U+f);a.evaluate("localStorage['frigate-bank']=JSON.stringify({bal:1000000,best:1e9,refills:0})");a.reload();a.wait_for_timeout(300)
    def b2():
      q=c.new_page();q.goto(U+f);q.wait_for_timeout(300);return q
    return a,b2,c
  def rep(n,v,good):
    if v>good:bad.append(n)
    print(('ok     ' if v<=good else 'GLITCH ')+n,v)
  def t(n,f):
    try:f()
    except Exception as e:bad.append(n);print('ERR',n,str(e)[:160])
  def roul():
    a,b2,c=two('roulette.html');a.evaluate("chip=1000;place('red')" if a.evaluate("typeof place")=='function' else "0");m=bal(a);B=b2();B.evaluate("(document.getElementById('clear')||document.getElementById('down')||document.querySelector('#undo')).click()");x=bal(a);a.evaluate("(document.getElementById('clear')||document.getElementById('down')||document.querySelector('#undo')).click()");rep('roulette clear twice (bet left %d)'%m,bal(a),1000000)
  def crp():
    a,b2,c=two('craps.html');a.evaluate("chip=1000;place('field')");m=bal(a);B=b2();B.evaluate("(document.getElementById('clear')||document.getElementById('down')||document.querySelector('#undo')).click()");a.evaluate("(document.getElementById('clear')||document.getElementById('down')||document.querySelector('#undo')).click()");rep('craps clear twice (bet left %d)'%m,bal(a),1000000)
  def mine():
    a,b2,c=two('mines.html');a.evaluate("g.bet=1000;g.mines=3;g.bal-=1000;g.run={bet:1000,mines:3,at:[22,23,24],open:[0,1,2,3]};save();draw()");B=b2();
    for q in(a,B):q.evaluate("document.getElementById('cash').disabled=false;document.getElementById('cash').onclick()");q.wait_for_timeout(200)
    one=a.evaluate("Math.floor(1000*pays(3,4))");rep('mines cash twice',bal(a),999000+one)
  def chick():
    a,b2,c=two('chicken.html');a.evaluate("g.bal-=1000;g.run={bet:1000,level:'Easy',lane:5,dead:20};save();draw()");B=b2()
    for q in(a,B):q.evaluate("document.getElementById('cash').disabled=false;document.getElementById('cash').onclick()");q.wait_for_timeout(200)
    rep('chicken cash twice',bal(a),999000+a.evaluate("Math.floor(1000*pays('Easy',5))"))
  def crash():
    go="document.getElementById('go').disabled=false;document.getElementById('go').click()"
    for first in('old','new'):                     # the flight survives a second tab, and only the first cash out pays
      a,b2,c=two('crash.html');a.evaluate("g.bet=1000;press();g.round.crash=50;save()");B=b2();a.wait_for_timeout(2000)
      if not B.evaluate("phase=='fly'"):bad.append('crash flight');print('BROKEN crash flight did not survive a second tab')
      x,y=(a,B) if first=='old' else (B,a);x.evaluate(go);won=bal(x)      # the tab that cashed out: the other one can see it late on a busy machine
      if won<=1000000:bad.append('crash cash');print('BROKEN crash cash out did not pay',won)
      y.wait_for_timeout(200);y.evaluate(go);y.wait_for_timeout(100);rep('crash cash twice, %s tab first (won %d)'%(first,won-999000),bal(a),won)
      if bal(a)!=won:bad.append('crash balance');print('BROKEN crash balance moved',bal(a))
      c.close()
    a,b2,c=two('crash.html');a.evaluate("g.bet=1000;press();g.round.crash=1.5;g.round.t0=Date.now()-60000;phase='idle';save()");a.reload();a.wait_for_timeout(300);rep('crash blew up while away',bal(a),999000)
  def race():
    a,b2,c=two('race.html');a.evaluate("g.bet=1000;press();w.t=60");m=bal(a);B=b2();B.wait_for_timeout(200)
    for q in(a,B):q.evaluate("if(phase=='race')cash()");q.wait_for_timeout(200)
    rep('race cash after a second tab (bet left %d)'%m,bal(a),999000)
    a,b2,c=two('race.html');a.evaluate("g.bet=1000;press();w.t=60;cash()");won=bal(a)
    if won<=1000000:bad.append('race cash');print('BROKEN race cash out did not pay',won)
  def bj():
    a,b2,c=two('blackjack.html');a.evaluate("g.bet=1000;g.chips-=1000;g.phase='play';g.at=0;g.hands=[{c:[['10','♠'],['K','♥']],stake:1000}];g.dealer=[['10','♦'],['7','♣']];g.deck=shuffled();save();still();ui()");B=b2();r=[]
    for q in(a,B):
      q.evaluate("document.getElementById('stand').disabled=false;act(stand)");q.wait_for_timeout(3500);r.append(bal(a))
    rep('blackjack win twice %s'%r,r[1],r[0])
  for n,f in dict(roulette=roul,craps=crp,mines=mine,chicken=chick,crash=crash,race=race,blackjack=bj).items():t(n,f)
srv.kill()
sys.exit(1 if bad else 0)

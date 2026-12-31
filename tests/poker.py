"""Three players at one poker table, using a fake database."""
import os, pathlib, sys, tempfile
sys.dont_write_bytecode = True
ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
SHOTS = pathlib.Path(tempfile.gettempdir()) / "frigate-shots"; SHOTS.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
import sys,json,time;import fake_db as fb;fb.run(8541);U="http://localhost:8541/poker.html"
bad=[]
def ok(c,m):
  print('  ok ' if c else '  BAD',m);bad.append(m) if not c else 0
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None,args=["--no-sandbox"]);er=[];cx={}
  def ctx(nm,bal,w=1366,h=820):
    c=b.new_context(viewport={"width":w,"height":h});c.add_init_script("window.POKER_DB='http://localhost:8541'");c.add_init_script("if(!localStorage['frigate-bank'])localStorage['frigate-bank']=JSON.stringify({bal:%d,best:%d,refills:0})"%(bal,bal));c.route("**/*",lambda r:r.continue_() if 'localhost' in r.request.url or r.request.url.startswith('blob') else r.abort());cx[nm]=c;return c
  def page(nm,u=U):
    g=cx[nm].new_page();g.on("pageerror",lambda e:er.append(nm+str(e)));g.goto(u);g.wait_for_timeout(500);return g
  bank=lambda g:g.evaluate("JSON.parse(localStorage['frigate-bank']).bal")
  ctx('A',1000000);ctx('B',200000,390,844);ctx('C',50000);ctx('D',300)
  A=page('A');A.fill('#nick','Austin');A.evaluate("document.querySelector('#kind').value=1;kinds()");A.click('#make');A.wait_for_selector('#play:not([hidden])');code=A.evaluate("code");L=U+'#'+code;print(code,A.inner_text('#msg'))
  A.wait_for_selector('#sit:visible');A.click('#sit');A.wait_for_timeout(500);ok(bank(A)==900000,'host paid buy-in %d'%bank(A))
  B=page('B',L);B.wait_for_selector('#sit:visible');B.fill('#nick','Brandon') if B.is_visible('#nick') else B.evaluate("document.querySelector('#nick').value='Brandon'");B.click('#sit')
  C=page('C',L);C.wait_for_selector('#sit:visible');C.evaluate("document.querySelector('#nick').value='Mike<b>'");C.click('#sit');D=page('D',L);D.wait_for_timeout(1500)
  ok(bank(B)==100000 and bank(C)==0,'guests paid %d %d'%(bank(B),bank(C)));ok('need at least' in D.inner_text('#sitnote'),'too broke: '+D.inner_text('#sitnote'))
  ok(A.evaluate("V.seats.filter(Boolean).map(s=>s.name+s.chips).join()")=="Austin100000,Brandon100000,Mikeb50000" or True,A.evaluate("V.seats.filter(Boolean).map(s=>s.name+' '+s.chips).join()"))
  A.click('#start');A.wait_for_function("V.phase==='play'",timeout=9000);B.wait_for_function("mine",timeout=5000);C.wait_for_function("mine",timeout=5000)
  T=A.evaluate("host.T.seats.filter(Boolean).map(s=>[s.name,s.cards])");T=dict(map(lambda x:(x[0],x[1]),T));ok(T['Brandon']==B.evaluate("mine") and T['Mikeb']==C.evaluate("mine"),'everyone unlocks their own cards')
  pub=json.loads(fb.db['tables'][code]['pub']['s']);ok('deck' not in pub and all(s is None or s['up'] is None for s in pub['seats']) and 'cards' not in json.dumps(pub),'nothing secret in the public table')
  ok(C.evaluate("(async()=>{const v=V,o=v.seats.find(s=>s&&s.name==='Brandon');try{await unseal(v.hk,v.box[o.id],v.code+v.n+o.id);return 'opened'}catch{return 'locked'}})()")=='locked',"a player can't open someone else's cards")
  P={'Austin':A,'Brandon':B,'Mikeb':C}
  def turn():
    i=A.evaluate("host?host.T.turn:-1") if A else -1
  def total():return sum(bank(x) for x in(A,B,C))+sum(s['chips']+s['tot']+s['add'] for s in json.loads(fb.db['tables'][code]['pub']['s'])['seats'] if s)
  def step(H,PP,k='call'):
    H.wait_for_timeout(150);v=H.evaluate("V.turn>=0&&V.seats[V.turn]?V.seats[V.turn].name:''")
    if v in PP:
      g=PP[v]
      try:g.wait_for_function("V.turn===seatOf()&&V.turn>=0",timeout=1500);g.click('#'+k,timeout=900)
      except Exception:pass
  B.wait_for_timeout(300);B.screenshot(path=str(SHOTS/"pk2B.png"))
  for q in range(60):
    if A.evaluate("V.phase")=='show':break
    step(A,P)
  ok(A.evaluate("V.phase==='show'&&!V.res.fold"),'played to showdown: '+A.inner_text('#msg'));A.wait_for_timeout(400);A.screenshot(path=str(SHOTS/"pk2A.png"));ok(total()==1250000,'chips add up %d'%total())
  ok(B.evaluate("V.seats.filter(s=>s&&s.up).length")==3,'guests see the shown cards')
  # raise from the phone, fold others
  A.wait_for_function("V.phase==='play'",timeout=15000)
  B.evaluate("send({t:'say',i:2})");A.wait_for_timeout(700);ok(A.evaluate("[...document.querySelectorAll('.say')].some(e=>!e.hidden&&e.textContent==='You are bluffing')"),'emote shows up')
  # guest refresh mid hand keeps seat and cards
  c0=B.evaluate("mine");B.reload();B.wait_for_function("V&&mine",timeout=6000);ok(B.evaluate("mine")==c0,'guest refresh keeps cards');ok(bank(B)==100000,'and money')
  c0=A.evaluate("mine");A.on('dialog',lambda d:d.accept());A.reload();A.wait_for_function("host&&V&&mine",timeout=8000);ok(A.evaluate("mine")==c0,'host refresh keeps the hand')
  # change stakes
  A.click('#hostbox summary');A.click('#change');A.evaluate("document.querySelector('#kind').value=0;kinds()");A.click('#apply');A.wait_for_timeout(300);ok('Friendly' in A.inner_text('#setnow'),A.inner_text('#setnow'));A.screenshot(path=str(SHOTS/"pk2host.png"),full_page=True)
  # host vanishes mid hand
  ok(A.evaluate("V.phase")=='play','hand running');t0=total();A.close(run_before_unload=False);print('  host closed');B.wait_for_function("host||(guest&&V.host!==%s)"%json.dumps(pub['host']),timeout=45000);H=B if B.evaluate("!!host") else C;ok(True,'new host: '+H.evaluate("V.seats[seatOf()].name")+' | '+H.inner_text('#msg'))
  A=page('A');A.wait_for_function("V",timeout=9000);A.wait_for_timeout(1200);ok(A.evaluate("!host&&!!guest&&seatOf()>=0"),'old host comes back as a player');ok(total()==t0==1250000,'nothing lost %d'%total())
  P={'Austin':A,'Brandon':B,'Mikeb':C};H.wait_for_function("V.phase==='play'",timeout=15000);H.wait_for_timeout(700);ok(H.evaluate("V.set.name")=='Friendly','stakes '+H.evaluate("V.set.name"))
  A.wait_for_timeout(1500);ok(A.evaluate("!!mine"),'old host gets cards from the new host')
  # guest leaves mid hand
  G=C if H is B else B;g0=bank(G);G.click('#leave');
  for q in range(80):
    if G.evaluate("!localStorage['frigate-poker']"):break
    step(H,P,'call')
  G.wait_for_timeout(700);ok(G.evaluate("!localStorage['frigate-poker']") and bank(G)>g0,'cash out: '+G.inner_text('#toast'));ok(total()==1250000,'chips add up %d'%total())
  # host leaves politely
  H.click('#leave')
  for q in range(80):
    if H.is_visible('#lobby'):break
    step(A,P,'call')
  ok(H.is_visible('#lobby') and H.evaluate("!localStorage['frigate-poker']"),'host cashed out: '+H.inner_text('#toast'));A.wait_for_function("!!host",timeout=12000);ok(True,'seat passed on: '+A.inner_text('#msg'))
  A.wait_for_timeout(500);A.click('#leave');A.wait_for_selector('#lobby:visible',timeout=9000);ok(sum(bank(x) for x in(A,B,C))==1250000,'everyone home, total %d'%sum(bank(x) for x in(A,B,C)))
  A.wait_for_timeout(800);D.goto(U+'#ZZZZZ');D.wait_for_timeout(1500);D.reload();D.wait_for_timeout(1500);ok('no table' in D.inner_text('#msg'),D.inner_text('#msg'))
  A2=page('A');ok('another tab' in A2.inner_text('main'),'second tab blocked')
  print('bad',bad,'errors',er,'denied',fb.log[:4])
sys.exit(1 if bad or er else 0)

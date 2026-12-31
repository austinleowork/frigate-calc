"""Open every page on desktop and phone, rich and broke, and look for problems."""
import os, pathlib, sys, tempfile
sys.dont_write_bytecode = True
ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
SHOTS = pathlib.Path(tempfile.gettempdir()) / "frigate-shots"; SHOTS.mkdir(exist_ok=True)
import subprocess,time,glob,os,re
from playwright.sync_api import sync_playwright
AUTO=('slots.html','stack.html','tower.html','valet.html')  # these refill a broke player on their own
srv=subprocess.Popen([sys.executable,"-m","http.server","8331","-d",ROOT],stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL);time.sleep(1);U="http://localhost:8331/"
pages=sorted(os.path.basename(x) for x in glob.glob(ROOT+'/*.html'))
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None,args=["--no-sandbox"]);bad=0;links=set()
  for nm,w,h in(("desktop",1456,833),("austin",1200,800),("phone",390,844)):
    for bal in (30000000,0):
      c=b.new_context(viewport={"width":w,"height":h});c.route("**/*googleapis*/**",lambda r:r.abort());c.route("**/*firebaseio*/**",lambda r:r.fulfill(status=200,headers={"access-control-allow-origin":"*"},content_type="application/json",body="{}"));g=c.new_page();er=[];g.on("pageerror",lambda e:er.append(str(e)));g.goto(U+"calc.html");g.evaluate("b=>localStorage['frigate-bank']=JSON.stringify({bal:b,best:30000000,refills:3})",bal)
      for f in pages:
        er.clear();r=g.goto(U+f);g.wait_for_timeout(500);x=g.evaluate("""()=>({over:document.documentElement.scrollWidth>innerWidth+1,back:!!document.querySelector('a[href="./"]'),hrefs:[...document.querySelectorAll('a[href]')].map(a=>a.getAttribute('href')),bank:JSON.parse(localStorage['frigate-bank']).bal,txt:document.body.innerText})""")
        links|={l for l in x['hrefs'] if l.endswith('.html')};refill=bool(re.search('refill',x['txt'],re.I));prob=[]
        if er:prob.append(er[:2])
        if x['over']:prob.append('sideways scroll')
        if f!='index.html' and not x['back']:prob.append('no back link')
        if x['bank']!=bal and not(bal==0 and x['bank']==5000 and f in AUTO):prob.append(('balance changed',x['bank']))
        if bal==0 and f not in('index.html','calc.html','goose.html','garage.html','valet.html','poker.html','slots.html','stack.html','tower.html') and not refill:prob.append('no refill when broke')
        if re.search(r'\bNaN\b|undefined|\[object',x['txt']):prob.append('junk text')
        if prob:bad+=1;print(nm,bal,f,prob)
      c.close()
  print(len(pages),'pages x 6, problems:',bad,'| missing links:',[l for l in links if l not in pages],'| never linked:',[f for f in pages if f not in links and f!='index.html'])
srv.kill()
sys.path.insert(0, ROOT + '/tools'); from sync_shared import stale
old = stale(); print('shared code:', old or 'matches on every page'); sys.exit(1 if bad or old else 0)

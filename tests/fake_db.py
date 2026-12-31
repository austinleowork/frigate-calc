# tiny stand-in for the database, with the new security rules re-implemented
import pathlib,json,threading,time,re,queue,copy
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
ROOT=pathlib.Path(__file__).resolve().parent.parent
db={};subs=[];L=threading.Lock();down={'on':False};log=[]
def get(t,p):
  for k in p:
    if not isinstance(t,dict) or k not in t:return None
    t=t[k]
  return t
def put(t,p,v):
  for k in p[:-1]:t=t.setdefault(k,{})
  if v is None:t.pop(p[-1],None)
  else:t[p[-1]]=v
def sub(v,now):
  if isinstance(v,dict):
    if v=={'.sv':'timestamp'}:return now
    return {k:sub(x,now) for k,x in v.items() if x is not None}
  return v
def allowed(old,new,p,now):
  if p[0] in('players','keys'):return len(p)==2
  if p[0]=='saves':
    o=old.get('saves',{}).get(p[1]);s=new.get('saves',{}).get(p[1]);return len(p)==2 and bool(re.fullmatch('[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}',p[1])) and s is not None and s['v']==(o['v']+1 if o else 1) and set(s)=={'s','v','d','t'} and len(s['s'])<200000 and bool(re.fullmatch('[a-z0-9]{8}',s['d'])) and s['t']==now
  if p[0]!='tables' or len(p)<3 or not re.fullmatch('[A-Z2-9]{5}',p[1]):return False
  o=old.get('tables',{}).get(p[1],{});n=new['tables'][p[1]]
  if p[2]=='own':
    s=n['own'];return re.fullmatch('[a-z2-7]{24}',s['s']) and s['n']==now and set(s)=={'s','n'} and ('own' not in o or o['own']['s']==s['s'] or o.get('pub',{}).get('x') is True or now-o['pub']['t']>15000)
  if p[2]=='pub':
    s=n['pub'];return n.get('own',{}).get('n')==now and s['t']==now and len(s['s'])<20000 and set(s)<={'s','t','x'}
  if p[2]=='in':
    s=n['in'][p[3]];return re.fullmatch('[0-9a-f]{16}',p[3]) and s['t']==now and len(s['p'])<120 and len(s['q'])<6000
class H(BaseHTTPRequestHandler):
  protocol_version='HTTP/1.1'
  def log_message(s,*a):pass
  def out(s,c,b,t='application/json'):
    s.send_response(c);s.send_header('Access-Control-Allow-Origin','*');s.send_header('Content-Type',t);s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
  def do_GET(s):
    u=urlparse(s.path)
    if re.fullmatch('/[a-z]+[.]html',u.path) and (ROOT/u.path[1:]).exists():return s.out(200,(ROOT/u.path[1:]).read_bytes(),'text/html')
    if not u.path.endswith('.json') or u.path=='/schedule.json':return s.out(404,b'')
    if down['on']:return s.out(401,b'{}')
    p=[x for x in u.path[:-5].split('/') if x]
    if 'event-stream' not in s.headers.get('Accept',''):return s.out(200,json.dumps(get(db,p)).encode())
    if len(p)!=3 or p[2] not in('pub','in','d'):return s.out(401,b'{}')
    q=queue.Queue();s.send_response(200);s.send_header('Access-Control-Allow-Origin','*');s.send_header('Content-Type','text/event-stream');s.send_header('Connection','close');s.end_headers()
    with L:q.put(('put',{'path':'/','data':copy.deepcopy(get(db,p))}));subs.append((p,q))
    try:
      while 1:
        try:e,d=q.get(timeout=5);s.wfile.write(f'event: {e}\ndata: {json.dumps(d)}\n\n'.encode())
        except queue.Empty:s.wfile.write(b'event: keep-alive\ndata: null\n\n')
        s.wfile.flush()
    except Exception:
      subs.remove((p,q));s.close_connection=True
  def do_POST(s):
    b=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
    if down['on']:return s.out(401,b'{}')
    with L:
      now=int(time.time()*1000);new=copy.deepcopy(db)
      for k,v in b.items():put(new,k.split('/'),sub(v,now))
      if not all(allowed(db,new,k.split('/'),now) for k in b):log.append(('denied',list(b)));return s.out(401,b'{}')
      db.clear();db.update(new)
      for k in b:
        kp=k.split('/')
        for p,q in list(subs):
          if kp[:len(p)]==p:q.put(('put',{'path':'/'+'/'.join(kp[len(p):]),'data':get(db,kp)}))
          elif p[:len(kp)]==kp:q.put(('put',{'path':'/','data':get(db,p)}))
    s.out(200,b'')
def run(port=8455):
  h=ThreadingHTTPServer(('127.0.0.1',port),H);h.daemon_threads=True;threading.Thread(target=h.serve_forever,daemon=True).start();return h

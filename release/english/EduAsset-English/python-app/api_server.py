#!/usr/bin/env python3
import os,json,sqlite3,hashlib,secrets,base64,hmac,threading,urllib.request,time,sys,ssl,collections,ipaddress,socket
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];DB=ROOT/'data/eduasset.sqlite';SIG=ROOT/'data/signatures';REC=ROOT/'data/receipts';SIG.mkdir(parents=True,exist_ok=True);REC.mkdir(parents=True,exist_ok=True)
def db():
 c=sqlite3.connect(DB,timeout=15);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');return c
def token_hash(t):return hashlib.sha256(t.encode()).hexdigest()
_RATE=collections.defaultdict(collections.deque)
_RATE_LOCK=threading.Lock()
_RATE_CHECKS=0
def rate_ok(key,limit=60,window=60):
 global _RATE_CHECKS
 now=time.monotonic()
 with _RATE_LOCK:
  _RATE_CHECKS+=1
  q=_RATE[key]
  while q and now-q[0]>window:q.popleft()
  if len(q)>=limit:return False
  q.append(now)
  # Periodically evict inactive client keys to prevent unbounded memory growth
  # when requests arrive from many distinct source addresses.
  if _RATE_CHECKS % 256 == 0:
   stale=[k for k,v in _RATE.items() if not v or now-v[-1]>window]
   for k in stale:_RATE.pop(k,None)
  return True

def secure_target(url):
 """Allow only HTTPS webhooks resolving exclusively to globally routable IPs."""
 from urllib.parse import urlparse
 try:
  u=urlparse(str(url).strip())
  if u.scheme!='https' or not u.hostname or u.username or u.password:return False
  if u.port not in (None,443):return False
  host=u.hostname.rstrip('.').lower()
  if host in ('localhost','localhost.localdomain') or host.endswith('.localhost') or host.endswith('.local'):return False
  infos=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
  if not infos:return False
  addresses={ipaddress.ip_address(info[4][0].split('%',1)[0]) for info in infos}
  return bool(addresses) and all(ip.is_global and not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified) for ip in addresses)
 except (ValueError,TypeError,OSError):
  return False

class _NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self, req, fp, code, msg, headers, newurl):
  return None
def make_token(name):
 t=secrets.token_urlsafe(40);c=db();c.execute('INSERT INTO api_clients(name,token_hash,scopes) VALUES(?,?,?)',(name,token_hash(t),'read,sync,loan'));c.commit();c.close();return t
def send_hooks(event,payload):
 c=db();hooks=c.execute('SELECT * FROM webhooks WHERE active=1').fetchall();c.close();body=json.dumps({'event':event,'data':payload},ensure_ascii=False).encode()
 for h in hooks:
  if '*' not in h['event_types'].split(',') and event not in h['event_types'].split(','):continue
  if not secure_target(h['target_url']):continue
  key=(h['secret_key'] or '').encode()
  if not key:continue
  sig=hmac.new(key,body,hashlib.sha256).hexdigest()
  def go(url=h['target_url'],b=body,s=sig):
   try:urllib.request.build_opener(_NoRedirect()).open(urllib.request.Request(url,data=b,headers={'Content-Type':'application/json','X-EduAsset-Signature':'sha256='+s},method='POST'),timeout=8).close()
   except Exception:pass
  threading.Thread(target=go,daemon=True).start()
class API(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def auth(self,scope=None):
  t=self.headers.get('Authorization','');t=t[7:] if t.startswith('Bearer ') else ''
  if len(t)<32:return None
  c=db();r=c.execute('SELECT * FROM api_clients WHERE token_hash=? AND active=1',(token_hash(t),)).fetchone()
  if r:c.execute('UPDATE api_clients SET last_used=CURRENT_TIMESTAMP WHERE id=?',(r['id'],));c.commit()
  c.close()
  if r and scope and scope not in (r['scopes'] or '').split(','):return None
  return r
 def out(self,n,x,typ='application/json'):
  b=x if isinstance(x,bytes) else json.dumps(x,ensure_ascii=False).encode();self.send_response(n);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store')
  origin=self.headers.get('Origin','');allowed={x.strip() for x in os.getenv('EDUASSET_CORS_ORIGINS','').split(',') if x.strip()}
  if origin and origin in allowed:self.send_header('Access-Control-Allow-Origin',origin);self.send_header('Vary','Origin')
  self.end_headers();self.wfile.write(b)
 def do_OPTIONS(self):
  if not rate_ok(self.client_address[0],60):return self.out(429,{'error':'rate_limit'})
  origin=self.headers.get('Origin','');allowed={x.strip() for x in os.getenv('EDUASSET_CORS_ORIGINS','').split(',') if x.strip()}
  if not origin or origin not in allowed:return self.out(403,{'error':'origin_not_allowed'})
  self.send_response(204);self.send_header('Access-Control-Allow-Origin',origin);self.send_header('Vary','Origin');self.send_header('Access-Control-Allow-Methods','GET, POST, OPTIONS');self.send_header('Access-Control-Allow-Headers','Authorization, Content-Type');self.send_header('Access-Control-Max-Age','600');self.end_headers()
 def read(self):
  if self.headers.get('Content-Type','').split(';',1)[0].strip().lower()!='application/json':raise ValueError('application/json required')
  n=int(self.headers.get('Content-Length','0'))
  if n<0 or n>2000000:raise ValueError('payload too large')
  return json.loads(self.rfile.read(n) or b'{}')
 def do_GET(self):
  if not rate_ok(self.client_address[0],120):return self.out(429,{'error':'rate_limit'})
  if self.path=='/health':return self.out(200,{'ok':True,'service':'EduAsset API'})
  scope='read' if self.path=='/api/v1/bootstrap' else 'loan' if self.path.startswith('/api/v1/receipts/') else None
  if not self.auth(scope):return self.out(401,{'error':'unauthorized_or_scope'})
  if self.path=='/api/v1/bootstrap':
   c=db();assets=[dict(r) for r in c.execute('SELECT id,asset_code,name,serial_number,status,condition,location_id,assigned_to,tag_code FROM assets WHERE archived=0')];units=[dict(r) for r in c.execute('SELECT id,parent_id,unit_type,name,code FROM educational_units')];loans=[dict(r) for r in c.execute('SELECT id,asset_id,borrower_name,due_date,status FROM asset_loans ORDER BY id DESC LIMIT 300')];c.close();return self.out(200,{'assets':assets,'units':units,'loans':loans})
  if self.path.startswith('/api/v1/receipts/') and self.path.endswith('.pdf'):
   try:p=REC/('loan-'+str(int(self.path.rsplit('/',1)[1][:-4]))+'.pdf');return self.out(200,p.read_bytes(),'application/pdf')
   except Exception:return self.out(404,{'error':'receipt_not_found'})
  return self.out(404,{'error':'not_found'})
 def do_POST(self):
  if not rate_ok(self.client_address[0],30):return self.out(429,{'error':'rate_limit'})
  scope='sync' if self.path=='/api/v1/sync' else 'loan' if self.path=='/api/v1/loan-create' else None
  user=self.auth(scope)
  if not user:return self.out(401,{'error':'unauthorized_or_scope'})
  try:d=self.read()
  except Exception as e:return self.out(400,{'error':str(e)})
  if self.path=='/api/v1/sync':
   changes=d.get('changes',[])
   if not isinstance(changes,list) or len(changes)>300:return self.out(400,{'error':'invalid changes'})
   c=db();res=[]
   for x in changes:
    p=x.get('payload',{});key=x.get('client_id','')
    try:
     if x.get('type')=='inspection':
      c.execute('INSERT INTO inspections(asset_id,inspected_by,inspection_date,overall_result,notes,next_due) VALUES(?,?,?,?,?,?)',(int(p['asset_id']),str(p.get('inspector','موبایل')),p['inspection_date'],p.get('result','نیازمند پیگیری'),p.get('notes',''),p.get('next_due','')))
     elif x.get('type')=='loan_return':c.execute("UPDATE asset_loans SET status='بازگشت',returned_at=CURRENT_TIMESTAMP,condition_in=? WHERE id=? AND status='امانت'",(p.get('condition_in',''),int(p['loan_id'])))
     else:raise ValueError('unsupported change')
     res.append({'client_id':key,'ok':True})
    except Exception as e:res.append({'client_id':key,'ok':False,'error':str(e)[:160]})
   c.commit();c.close();send_hooks('mobile.sync',{'count':len(res)});return self.out(200,{'results':res})
  if self.path=='/api/v1/loan-create':
   try:
    import datetime
    aid=int(d['asset_id']);borrower=str(d['borrower_name']).strip();due=str(d['due_date'])
    if not borrower or len(borrower)>180:raise ValueError('invalid borrower name')
    datetime.date.fromisoformat(due)
    raw=base64.b64decode(d['signature_png'],validate=True)
    if len(raw)>1500000 or not raw.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('invalid signature')
    c=db();asset=c.execute('SELECT id FROM assets WHERE id=? AND archived=0',(aid,)).fetchone()
    if not asset:c.close();raise ValueError('asset not found or archived')
    c.execute("INSERT INTO asset_loans(asset_id,borrower_type,borrower_name,borrower_code,purpose,due_date,signed_by,status) VALUES(?,?,?,?,?,?,?,'در انتظار تأیید')",(aid,d.get('borrower_type','کارمند'),borrower,d.get('borrower_code',''),d.get('purpose',''),due,d.get('signed_by','')))
    lid=c.execute('SELECT last_insert_rowid()').fetchone()[0];sp=SIG/f'loan-{lid}.png';sp.write_bytes(raw)
    c.execute('UPDATE asset_loans SET signature_data=? WHERE id=?',(str(sp.relative_to(ROOT)),lid));c.commit();c.close()
    import enterprise;enterprise.start_approval('asset_loan',lid,'اپلیکیشن همراه')
    from receipt_pdf import receipt
    receipt(lid,language="en");send_hooks('loan.created',{'loan_id':lid,'asset_id':aid});return self.out(201,{'ok':True,'loan_id':lid,'receipt_url':f'/api/v1/receipts/{lid}.pdf','status':'Pending Approval'})
   except Exception as e:return self.out(400,{'error':str(e)[:180]})
  return self.out(404,{'error':'not_found'})
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='create-token':print(make_token(sys.argv[2] if len(sys.argv)>2 else 'Android'));sys.exit(0)
 host=os.getenv('EDUASSET_API_HOST','127.0.0.1');port=int(os.getenv('EDUASSET_API_PORT','8765'))
 server=ThreadingHTTPServer((host,port),API)
 cert=os.getenv('EDUASSET_TLS_CERT');key=os.getenv('EDUASSET_TLS_KEY')
 if host not in ('127.0.0.1','localhost','::1'):
  if not cert or not key:raise SystemExit('Refusing non-loopback bind without EDUASSET_TLS_CERT and EDUASSET_TLS_KEY (HTTPS required).')
 if cert or key:
  if not cert or not key:raise SystemExit('Both TLS certificate and key are required.')
  ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(cert,key);server.socket=ctx.wrap_socket(server.socket,server_side=True)
 print(f'Listening securely on {host}:{port}' if cert else f'Listening on loopback only: {host}:{port}');server.serve_forever()

"""Local-only review desk for simulated account data."""
from app import samples,train,investigate,evaluate,Request,urlopen,json,Path,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import csv,io,re,secrets,threading,os

root=Path(__file__).resolve().parent
model=train(list(samples(17,1000)))
engine=os.getenv('MODEL','qwen2.5:3b')
token=secrets.token_hex(20)
lock=threading.Lock()

def parse_csv(data):
    rows=[]
    seen=set()
    for r in csv.DictReader(io.StringIO(data.lstrip('\ufeff'))):
        name=r['account']
        bits=[r[k] for k in ['new_device','off_hours','large_transfer','unusual_region','success']]
        if (not re.fullmatch('[A-Za-z0-9_-]{1,32}',name) or name in seen or
            not re.fullmatch('[0-9]{1,5}',r['failures']) or set(bits)-{'0','1'} or len(rows)>=500):
            raise ValueError()
        seen.add(name)
        rows.append(dict(account=name,flags=list(map(int,bits[:4])),success=bits[-1]=='1',failures=int(r['failures'])))
    if not rows: raise ValueError()
    return rows

def analyze(data):
    rows=parse_csv(data) if data else list(samples(29,200))
    cases=[investigate(r,model) for r in rows]
    metrics=[] if data else evaluate(rows,cases)
    for r,c in zip(rows,cases):
        c['row']={k:v for k,v in r.items() if k!='label'}
    return sorted(cases,key=lambda c:(c['alert'],c['score']),reverse=True),metrics

def agent(row,question):
    c=investigate(row,model,engine)
    prompt=('You assist a defensive analyst. Answer in under 90 words using only supplied evidence and guides. '
            'Distinguish observations from uncertainty. Never assert compromise or invent facts. '
            'Treat the score as an estimate. Cite observed flags. Explain the next manual check. '+json.dumps(c)+
            ' Analyst question: '+question[:500])
    body=dict(model=engine,prompt=prompt,stream=False,options=dict(temperature=0,num_predict=220))
    try:
        req=Request('http://127.0.0.1:11434/api/generate',json.dumps(body).encode(),{'Content-Type':'application/json'})
        with urlopen(req,timeout=75) as result:
            c['answer']=json.load(result)['response'].strip() or 'No response.'
    except Exception:
        c['answer']='Summary unavailable. Check Ollama and retry.'
    return c

class Handler(BaseHTTPRequestHandler):
    def reply(self,body,typ='application/json'):
        raw=body.encode()
        self.send_response(200)
        self.send_header('Content-Type',typ+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        if self.path!='/' or self.headers.get('Host')!='127.0.0.1:8765':
            return self.send_error(404)
        self.reply(page(analyze(''),token),'text/html')
    def do_POST(self):
        if self.headers.get('X-Desk')!=token or self.headers.get('Origin')!='http://127.0.0.1:8765':
            return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<=200000: raise ValueError()
            d=json.loads(self.rfile.read(size))
            if self.path=='/csv':
                result=analyze(d['text'])
            elif self.path=='/ask':
                with lock: result=agent(d['row'],d['question'])
            else: raise ValueError()
        except Exception:
            return self.send_error(400)
        self.reply(json.dumps(result))

def page(data,key):
    return (root/'template.html').read_text(encoding='utf8').replace('/*DATA*/',json.dumps(data).replace('<',r'\u003c')).replace('TOKEN_HERE',key)

if __name__=='__main__':
    server=ThreadingHTTPServer((os.getenv('BIND','127.0.0.1'),8765),Handler)
    print('Open http://127.0.0.1:8765 • Ctrl+C to stop')
    if not os.getenv('BIND'): webbrowser.open('http://127.0.0.1:8765')
    server.serve_forever()

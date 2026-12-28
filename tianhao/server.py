"""One-user, loopback-only application host. No user data are written here."""
from __future__ import annotations
import argparse, http.server, json, secrets, threading, time, webbrowser, sys, os
from urllib.parse import urlsplit, parse_qs
from . import VERSION, optics, panel, review, overlap, continuity, workflow, study, robust, transport, device
from .optics import InputError
from functools import lru_cache
from pathlib import Path

STATIC={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),
        '/ui.css':('ui.css','text/css; charset=utf-8'),'/mark.svg':('mark.svg','image/svg+xml')}
CSP="default-src 'self'; connect-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
STOCK={'assay':'ark2.csv','ligand':'ligands.csv'}

@lru_cache(maxsize=4)
def stock(name):
    return (panel.ASSETS/STOCK[name]).read_text(encoding='utf8')

class _DeviceBatch:
    """Read one image at a time from a length-prefixed, filename-free upload."""
    def __init__(self, stream, size):
        self.stream, self.left = stream, size
        self.count = self._integer()
        if not 1 <= self.count <= 3000:
            raise InputError("Choose 1 to 3,000 image files.")

    def _take(self, n):
        if n > self.left:
            raise InputError("Invalid batch length.")
        block = self.stream.read(n)
        if len(block) != n:
            raise InputError("Incomplete batch upload.")
        self.left -= n
        return block

    def _integer(self):
        return int.from_bytes(self._take(4), 'big')

    def __len__(self):
        return self.count

    def __iter__(self):
        for index in range(self.count):
            n = self._integer()
            if not 1 <= n <= 24 * 1024**2:
                raise InputError(f"File {index} must contain 1 byte to 24 MiB.")
            yield self._take(n)
        if self.left:
            raise InputError("Unexpected data at the end of the batch.")


def prepare_batch(stream, size, query):
    args = parse_qs(query, max_num_fields=1, keep_blank_values=True)
    if set(args) != {'mode'} or args['mode'][0] not in ('auto', 'rgb', 'bgr', 'raw'):
        raise InputError("Choose Auto, RGB, BGR or Raw.")
    return device.prepare(_DeviceBatch(stream, size), mode=args['mode'][0])


def action(name,data):
    if name=='transfer':
        if not {'X','y','Z'} <= set(data) <= {'X','y','Z','domain','base','kind'}:
            raise InputError("Unexpected transfer input. Use X, y, Z, domain, base and kind.")
        return transport.analyse(**data)
    if name=='robust':
        if set(data)!={'prob','lesions'}:
            raise InputError("Supply grade probabilities and paired tracer measurements.")
        return robust.select(data['prob'], robust.profiles(data['lesions']))
    if name=='info':
        return dict(version=VERSION,providers=review.PROVIDERS,
                    **{k:stock(k) for k in STOCK})
    if name=='example':
        index=data['index']
        if type(index) is not int or not 1<=index<=12:raise InputError('Choose a reference image from 1 to 12.')
        return optics.analyse((panel.ASSETS/'examples'/f'field-{index:02d}.png').read_bytes())
    if name=='retained':
        return study.analyse(data['baseline'],data['updated'],data.get('allowances',[0.0]))
    if name=='study':
        return study.compare(data['baseline'],data['updated'],data.get('allowances',[0.0]))
    if name=='continuity':
        return continuity.solve(data['before'],data['after'],data.get('allowance',0.0))
    if name=='workflow':
        return workflow.run(data)
    if name=='compare':
        return workflow.compare(data['baseline'],data['updated'])
    if name=='overlap':return overlap.audit(data['items'],data['catalogue'])
    if name=='profile':
        a=panel.assay(data['assay'])
        for channel in ['probe','reference','contrast']:
            if channel in a:a[channel].pop('jack')
        a['original']=data['assay'].strip()==stock('assay').strip()
        return a
    if name=='ligands':
        return dict(**panel.ligand(data['ligands']),original=data['ligands'].strip()==stock('ligand').strip())
    if name in ('plan','blind','restore'):
        plan=panel.design(data['items'],panel.assay(data['assay']),data['k'],data['mode'])
        if name=='plan':return plan
        if name=='blind':return {'key':panel.blind(plan),'plan':plan}
        key=data['key']
        panel.validate_key(key)
        if plan['flat'] or len(key)!=plan['k']*2:raise InputError('Assignment and panel do not match.')
        actual={(r['key'],r['unit'],r['arm'],r['pair']) for r in plan['cases'] if r['pair']}
        if {(r['key'],r['unit'],r['arm'],r['pair']) for r in key}!=actual or any(
            type(r['position']) is not int or r['position']!=i or set(r)!={'position','token','arm','pair','unit','key'}
            for i,r in enumerate(key,1)):
            raise InputError('The saved assignment differs from the current panel.')
        return dict(plan=plan,key=key)
    if name=='readback':return panel.readback(data['key'],data['signals'])
    if name=='preview':return review.prompt(data['summary'],data['focus'])
    if name=='review':return review.ask(data)
    if name in ('alive','quit'):return dict(status='ok')
    raise InputError('Unknown operation.')

class Host(http.server.ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def __init__(self,port=0):
        self.secret=secrets.token_urlsafe(32)
        self.work=threading.BoundedSemaphore(3)
        self.last=time.monotonic()
        super().__init__(('127.0.0.1',port),Handler)
        self.host='127.0.0.1:'+str(self.server_port)
        self.origin='http://'+self.host
    def handle_error(self,*args):pass
    def get_request(self):
        s,a=super().get_request()
        s.settimeout(90)
        return s,a
    def service_actions(self):
        if time.monotonic()-self.last>10800:self.stop()
    def stop(self):
        threading.Thread(target=self.shutdown,daemon=True).start()

class Handler(http.server.BaseHTTPRequestHandler):
    server_version='Tianhao'
    sys_version=''
    def log_message(self,*args):pass
    def accept(self):
        return self.headers.get_all('Host')==[self.server.host] and self.headers.get('Origin',self.server.origin)==self.server.origin and self.headers.get('Sec-Fetch-Site','none') in ('none','same-origin')
    def send(self,code,content,mime='application/json; charset=utf-8'):
        if type(content) is not bytes:content=json.dumps(content,ensure_ascii=False,allow_nan=False).encode('utf8')
        self.send_response(code)
        for k,v in [('Content-Type',mime),('Cache-Control','no-store'),('Content-Length',str(len(content))),
                    ('Referrer-Policy','no-referrer'),('Content-Security-Policy',CSP),('X-Frame-Options','DENY'),
                    ('X-Content-Type-Options','nosniff'),('Cross-Origin-Resource-Policy','same-origin'),
                    ('Connection','close')]:
            self.send_header(k,v)
        self.end_headers()
        self.wfile.write(content)
    def do_GET(self):
        if not self.accept():return self.send(403,{})
        if self.path not in STATIC:return self.send(404,{})
        file,mime=STATIC[self.path]
        return self.send(200,(optics.ROOT/'web'/file).read_bytes(),mime)
    def do_POST(self):
        if not self.accept() or not secrets.compare_digest(self.headers.get('X-Tianhao','').encode(),self.server.secret.encode()):
            return self.send(403,dict(error='This session has ended. Relaunch Tianhao.'))
        if not self.path.startswith('/api/'):return self.send(404,{})
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:
            return self.send(400,dict(error='A fixed content length is required.'))
        try:
            target=urlsplit(self.path)
            name=target.path[5:]
            size=int(self.headers['Content-Length'])
            image=name=='image'
            batch=name=='device'
            limit=256*1024**2 if batch else 24*1024**2 if image or name=='transfer' else 4*1024**2
            if not 0<=size<=limit:return self.send(413,dict(error='The input exceeds the allowed size.'))
            if self.headers.get_content_type()!=('application/octet-stream' if image or batch else 'application/json'):
                return self.send(415,dict(error='Incorrect request format.'))
            if not self.server.work.acquire(timeout=1):return self.send(429,dict(error='Busy. Retry shortly.'))
            try:
                if batch:
                    self.server.last=time.monotonic()
                    return self.send(200,prepare_batch(self.rfile,size,target.query))
                content=self.rfile.read(size)
                if len(content)!=size:raise InputError('Incomplete upload. Try the input again.')
                self.server.last=time.monotonic()
                if image:
                    q=parse_qs(target.query,max_num_fields=4)
                    skip=[int(t) for t in q.get('exclude',[''])[0].split(',') if t]
                    result=optics.analyse(content,skip,scale=q.get('scale',['overview'])[0],
                                           reduced=q.get('reduced',['0'])[0]=='1')
                else:
                    data=json.loads(content)
                    if not isinstance(data,dict):raise InputError('A JSON object is required.')
                    result=action(name,data)
                self.send(200,result)
                if name=='quit':self.server.stop()
            finally:self.server.work.release()
        except InputError as e:self.send(422,dict(error=str(e)))
        except (TypeError,KeyError,ValueError,IndexError,RecursionError,OverflowError,AttributeError):
            self.send(400,dict(error='Check the data format, fields and numeric values.'))
        except (OSError,TimeoutError):return
        except Exception:
            self.send(500,dict(error='The operation could not be completed. Check your inputs and retry.'))

def main():
    p=argparse.ArgumentParser(description='Tianhao | tissue controls for peptide imaging')
    p.add_argument('--no-browser',action='store_true')
    p.add_argument('--port',type=int,default=0)
    a=p.parse_args()
    if not 0<=a.port<=65535:p.error('Choose a port from 0 to 65535.')
    with Host(a.port) as srv:
        link=srv.origin+'/#'+srv.secret
        if sys.platform=='win32' and not a.no_browser:
            try:
                from .desktop import launch
                return launch(srv,link)
            except (ImportError,RuntimeError):
                pass
        print('Tianhao',VERSION,'| Local research workspace')
        print('Keep this window open. End the session in the application or press Ctrl+C.')
        print('Private launch address (do not share)',flush=True)
        print(link,flush=True)
        if not a.no_browser:
            try:webbrowser.open(link,new=2)
            except Exception:pass
        try:srv.serve_forever(poll_interval=.25)
        except KeyboardInterrupt:pass

if __name__=='__main__':main()


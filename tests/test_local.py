"""Application boundary regression tests. No remote requests or provider credentials."""
import http.client, http.server, json, unittest, threading
from contextlib import contextmanager
from tianhao import server, review
from tianhao.optics import InputError
from unittest.mock import patch

@contextmanager
def local(app):
    with app as http:
        thread=threading.Thread(target=http.serve_forever,kwargs={'poll_interval':.03},daemon=True)
        thread.start()
        try:yield http
        finally:http.shutdown();thread.join(2)

class Echo(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        self.server.received=(self.path,self.headers.get('Authorization'),json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send_response(self.server.status)
        if self.server.status==302:self.send_header('Location','/ignore')
        self.end_headers()
        self.wfile.write(json.dumps({'choices':[{'message':{'content':self.server.answer}}]}).encode())

class LocalSession(unittest.TestCase):
    def setUp(self):
        ctx=local(server.Host())
        self.http=ctx.__enter__()
        self.addCleanup(ctx.__exit__,None,None,None)
    def request(self,method,path,headers,body=None):
        c=http.client.HTTPConnection('127.0.0.1',self.http.server_port,timeout=3)
        try:
            c.request(method,path,body=body,headers=headers)
            v=c.getresponse()
            return v.status,v.read(),dict(v.getheaders())
        finally:c.close()
    def post(self,data,path='info',**headers):
        h={'X-Tianhao':self.http.secret,'Content-Type':'application/json',**headers}
        return self.request('POST','/api/'+path,h,json.dumps(data).encode())
    def test_session(self):
        self.assertEqual(self.post({})[0],200)
        for h in ({'Host':'example.invalid'},{'Origin':'https://example.invalid'},
                  {'Sec-Fetch-Site':'cross-site'},{'X-Tianhao':''}):
            self.assertEqual(self.post({},**h)[0],403)
    def test_static_policy(self):
        for name in server.STATIC:
            status,data,headers=self.request('GET',name,{})
            self.assertEqual(status,200)
            self.assertIn("frame-ancestors 'none'",headers['Content-Security-Policy'])
            self.assertEqual(headers['Cache-Control'],'no-store')
            self.assertNotIn(self.http.secret.encode(),data)
            self.assertFalse(any(k.lower()=='access-control-allow-origin' for k in headers))
        for path in ['/api/info','/random-path','/assets/ark2.csv']:
            self.assertEqual(self.request('GET',path,{})[0],404)
    def test_content_validation(self):
        self.assertEqual(self.post({},**{'Content-Type':'text/plain'})[0],415)
        self.assertEqual(self.post([],path='profile')[0],422)
        self.assertEqual(self.post({'unknown':True},path='plan')[0],400)
        self.assertEqual(self.post({},path='example')[0],400)
        self.assertEqual(self.post({},path='unknown')[0],422)
        self.assertEqual(self.post({'index':0},path='example')[0],422)
    def test_summary_counts(self):
        for data in [{'images':False},{'images':'file A'},{'note':'test'},{'cases':-1},{'cases':1.2}]:
            self.assertEqual(self.post(dict(summary=data,focus='controls'),path='preview')[0],422)
    def test_quit_requires_session(self):
        self.assertEqual(self.post({},path='quit',**{'X-Tianhao':'wrong'})[0],403)
        self.assertEqual(self.post({})[0],200)

class ReviewBoundary(unittest.TestCase):
    def setUp(self):
        context=local(http.server.HTTPServer(('127.0.0.1',0),Echo))
        self.s=context.__enter__()
        self.addCleanup(context.__exit__,None,None,None)
        self.s.status=200
        self.s.answer='["source","identity","profile"]'
        self.s.received=None
        self.form=dict(provider='Custom',model='test',key='test-only',base=f'http://127.0.0.1:{self.s.server_port}/v1',
                       summary={'images':4,'flagged':1,'cases':3,'subjects':12},focus='quality')
    def test_allowlist(self):
        for url in ['http://example.invalid/v1','http://127.0.0.1:9000/v1?key=example','https://user@example.invalid/v1',
                    'http://localhost:70000/','http://localhost/v1/chat/completions','file:///example']:
            with self.assertRaises(InputError):review.route('Custom',url)
        with patch('socket.getaddrinfo',return_value=[(0,0,0,0,('192.168.1.77',443))]):
            with self.assertRaises(InputError):review.route('Custom','https://example.invalid/v1')
    def test_request_and_response(self):
        out=review.ask(self.form)
        path,auth,body=self.s.received
        self.assertEqual(path,'/v1/chat/completions')
        self.assertEqual(auth,'Bearer test-only')
        self.assertEqual(set(body),{'messages','model'})
        self.assertEqual(body['messages'][0]['content'],review.prompt(self.form['summary'],'quality')['prompt'])
        self.assertNotIn('test-only',str(body)+str(out))
        self.assertEqual(len(out['cards']),3)
    def test_unquoted_id_array(self):
        self.s.answer='[profile, field, separation]'
        self.assertEqual(review.ask(self.form)['ids'],['profile','field','separation'])
    def test_unrecognised_outputs(self):
        for s in ('summary','[profile,field,test]', '[profile,field,separation] extra', '[]','["source","source","identity"]','["source","identity","unknown"]','["source","profile",{}]'):
            self.s.answer=s
            with self.assertRaises(InputError):review.ask(self.form)
    def test_redirects_and_errors(self):
        for code in (302,400,401,403,429,500):
            self.s.status=code
            with self.assertRaisesRegex(InputError,str(code)) as ctx:review.ask(self.form)
            self.assertNotIn('test-only',str(ctx.exception))
            self.assertEqual(self.s.received[0],'/v1/chat/completions')
    def test_disabled_automatic_send(self):
        self.assertIsNone(self.s.received)
        server.action('preview',self.form)
        self.assertIsNone(self.s.received)
if __name__=='__main__':unittest.main()


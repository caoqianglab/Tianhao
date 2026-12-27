"""Check replay of real development images and locked specimen keys."""
import unittest,base64,csv
from tianhao import panel as p, optics as o, overlap
from tianhao.server import action,stock
from test_science import records
import numpy as np

class Workspace(unittest.TestCase):
    def test_real_models(self):
        for name in ('overview','field'):
            model=o.model(name)
            self.assertEqual(len(model['start']),192)
            self.assertEqual(len(model['names']),77)
    def test_replay(self):
        for i in (1,6,12):
            a=action('example',dict(index=i))
            self.assertTrue(a['example'])
            raw=base64.b64decode(a['preview'].split(',')[1],validate=True)
            b=o.analyse(raw,reduced=True)
            self.assertEqual(a['digest'],b['digest'])
            self.assertEqual(a['prob'],b['prob'])
            d=o.analyse(raw,scale='field',reduced=True)
            self.assertEqual(a['alternative'],d['prob'])
            self.assertEqual(a['prob'],d['alternative'])
    def test_key_restore(self):
        d=dict(items=records(),mode='contrast',k=3,assay=stock('assay'))
        result=action('blind',d)
        d['key']=result['key']
        self.assertEqual(action('restore',d),result)
        d['key'][0]['unit']='Mismatch'
        with self.assertRaises(o.InputError):action('restore',d)
    def test_overlap(self):
        a=['a'*64,'b'*64,'c'*64]
        text='\ufeff"sha256"\r\n"'+a[0]+'"\r\n'+a[1]+'\n'+a[0].upper()+'\n'
        q=overlap.audit(a,text)
        self.assertEqual((q['rows'],q['unique'],q['duplicates']),(3,2,a[:2]))
        for invalid in ['sha256\n','id\n'+a[0],'sha256\n?'+'0'*63,'sha256\n"'+a[0]]:
            with self.assertRaises(o.InputError):overlap.audit(a,invalid)
    def test_spatial_fields(self):
        raw=(p.ASSETS/'examples/field-01.png').read_bytes()
        a=o.analyse(raw,preview=False)
        self.assertGreater(a['valid'],0)
        self.assertNotIn('preview',a)
        f,_=o.features(o.rescale(o.load_image(raw)))
        for v in [o.model(),o.model('field')]:
            idx=np.arange(len(v['names']))
            x=np.array([f[k] for k in v['names']],dtype='f4')
            direct=[]
            for t in v['start']:
                while v['feature'][t]>=0:
                    j=v['feature'][t]
                    t=v['left'][t] if x[j]<=v['threshold'][t] else v['right'][t]
                direct.append(v['vote'][t])
            np.testing.assert_allclose(np.mean(direct,axis=0),o.infer(x,v)[0],rtol=0,atol=1e-12)
if __name__=='__main__':unittest.main()


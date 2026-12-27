"""Deterministic unit and regression checks using public data and arithmetic fixtures."""
import unittest, io, math, itertools, random, json
from pathlib import Path
import numpy as np
from PIL import Image
from tianhao import optics as o, panel as p
from tianhao.optics import InputError
from tianhao.server import stock, action

def records(n=12):
    rand=random.Random(186)
    rows=[]
    for k in range(n):
        v=np.array([rand.random() for _ in range(4)])
        rows.append(dict(unit=f'T{k}',digest=f'{k:064x}',tissue=rand.uniform(.02,.9),brown=rand.random(),
                         prob=(v/v.sum()).tolist(),alternative=(v[::-1]/v.sum()).tolist()))
    return rows

def img(mode,size,value,fmt='PNG'):
    f=io.BytesIO()
    Image.new(mode,size,value).save(f,format=fmt)
    return f.getvalue()

class OpticalChecks(unittest.TestCase):
    def setUp(self):
        self.data=(p.ASSETS/'examples'/'field-01.png').read_bytes()
        self.rgb=o.rescale(o.load_image(self.data))
    def test_bad_inputs(self):
        for raw in (b'',b'not a tissue image',img('RGB',(2048,100),'white'),img('RGB',(53,71),'white')):
            with self.assertRaises(InputError):o.load_image(raw)
        for raw in (img('RGB',(100,100),'white'),img('RGBA',(210,120),(100,95,13,0)),img('RGB',(72,72),'black'),img('RGB',(90,90),(110,50,21))):
            with self.assertRaises(InputError):o.features(o.rescale(o.load_image(raw)))
    def test_grid_and_masks(self):
        f,m=o.features(self.rgb)
        self.assertTrue(len(f)==77 and len(m['grid'])==144)
        self.assertEqual(sum(v is not None for v in m['grid']),m['valid'])
        self.assertAlmostEqual(m['pixels']/self.rgb.shape[0]/self.rgb.shape[1],m['tissue'],places=12)
        for ix in [[-1],[0,144],[True],list(range(144)),['3'],[3.4]]:
            with self.assertRaises(InputError):o.features(self.rgb,ix)
        _,g=o.features(self.rgb,[m['hot']])
        self.assertIsNone(g['grid'][m['hot']])
        self.assertEqual(g['region'][m['hot']],0.)
    def test_mask_removes_all_pixel_influence(self):
        rgb=self.rgb.copy()
        _,d=o.features(rgb)
        hot=d['hot']
        h,w=np.array(rgb.shape[:2])//12
        q,r=divmod(hot,12)
        rgb[q*h:q*h+h,r*w:r*w+w]=[110,25,16]
        self.assertEqual(o.features(self.rgb,[hot]),o.features(rgb,[hot]))
    def test_probabilities_and_serialisation(self):
        f,d=o.features(self.rgb)
        v=o.score(f)
        self.assertAlmostEqual(sum(v['prob']),1)
        self.assertLessEqual(v['entropy'],1.)
        self.assertGreaterEqual(v['entropy'],0.)
        self.assertAlmostEqual(sum(i*w for i,w in enumerate(v['prob'])),v['expected'])
        self.assertEqual(json.loads(json.dumps(d,allow_nan=False)),d)
        self.assertEqual(o.model()['names'].tolist(),list(f))
    def test_geometric_invariance(self):
        f,_=o.features(self.rgb)
        for a in [self.rgb[::-1],self.rgb[:,::-1],self.rgb.transpose(1,0,2)]:
            g,_=o.features(a)
            np.testing.assert_allclose(list(g.values()),list(f.values()),atol=2e-5,rtol=1e-5)
    def test_multiframe(self):
        b=io.BytesIO()
        im=Image.new('RGB',(96,96),'white')
        im.save(b,format='TIFF',save_all=True,append_images=[im])
        with self.assertRaises(InputError):o.load_image(b.getvalue())
    def test_unspecified_scale(self):
        with self.assertRaises(InputError):o.model('invalid')

class Profiles(unittest.TestCase):
    def setUp(self):
        self.text=stock('assay')
        self.a=p.assay(self.text)
    def test_original_structure(self):
        self.assertEqual((self.a['rows'],self.a['subjects'],self.a['multiple']),(36,34,2))
        self.assertEqual(self.a['counts'],[3,12,11,8])
        self.assertAlmostEqual(self.a['probe']['weights'][0],.357843137254902)
        self.assertEqual(len(self.a['contrast']['jack']),34)
        self.assertNotIn('jack',action('profile',dict(assay=self.text))['probe'])
    def test_midranks(self):
        np.testing.assert_allclose(p.ranks([1,2,4,1]),[.25,.625,.875,.25])
        for key in ('probe','reference','contrast'):
            self.assertAlmostEqual(np.average(self.a[key]['weights'],weights=self.a['counts']),.5)
            self.assertTrue(all(lo<=hi for lo,hi in zip(self.a[key]['lo'],self.a[key]['hi'])))
    def test_permuting_input(self):
        header,*data=self.text.splitlines()
        self.assertEqual(p.assay('\n'.join([header]+data[::-1])),self.a)
    def test_numeric_validation(self):
        for v in ['inf','-inf','NaN','1e300','-1','0',None,True,'1_5','0.1.8']:
            with self.subTest(v=v),self.assertRaises(InputError):p.number(v)
    def test_incomplete_or_malformed(self):
        for text in ['','subject,grade,ratio\n','subject,grade,ratio\nA,1,2','subject,grade,grade,ratio\nA,0,0,1',
                self.text+'\nA01,1,5,3',self.text+'\nA91,3,5,',self.text+'\n=Bad,0,6,8',
                self.text+'\nA91,4,1,5',self.text+'\nA91,0,1,5,7',self.text+'\nA25,2,7,4']:
            with self.assertRaises(InputError):p.assay(text)
    def test_compound_pair_direction(self):
        l=p.ligand(stock('ligand'));self.assertEqual(l['concordant'],6)
        self.assertEqual(l['ties'],0)
        self.assertAlmostEqual(l['rows'][0]['pkd'],9-math.log10(18.6))
        j=p.ligand('candidate,energy,kd_nm\nA,-8,20\nB,-6,10\nC,-5,10')
        self.assertEqual((j['discordant'],j['concordant'],j['ties']),(2,0,1))
        with self.assertRaises(InputError):p.ligand('candidate,energy,kd_nm\nA,-8,20\nA,-6,10')
    def test_flat(self):
        s='subject,grade,ratio\n'+''.join(f'A{i},{i%4},2\n' for i in range(8))
        q=p.assay(s)
        self.assertTrue(q['probe']['flat'])
        with self.assertRaises(InputError):p.design(records(),q,1,'probe')
        with self.assertRaises(InputError):p.design(records(),q,1,'reference')
        self.assertEqual(p.design(records(),q,1,'ordinal')['n'],12)

class Allocation(unittest.TestCase):
    def setUp(self):
        self.a=p.assay(stock('assay'))
        self.rows=records()
        self.plan=p.design(self.rows,self.a,4,'probe')
        self.key=p.blind(self.plan)
    def test_disjoint_and_reproducible(self):
        for m in ['probe','reference','contrast','ordinal']:
            for k in (1,4,6):
                plan=p.design(self.rows,self.a,k,m)
                self.assertEqual(p.design(self.rows[::-1],self.a,k,m),plan)
                for name in ('upper','lower'):
                    self.assertEqual(sum(c['arm']==name for c in plan['cases']),k)
                self.assertEqual(len(p.blind(plan)),k*2)
                self.assertEqual(plan['compare'][m]['same'],k*2)
    def test_optimal_matching(self):
        q=self.plan
        lo=sorted(r['tissue'] for r in q['cases'] if r['arm']=='lower')
        hi=sorted(r['tissue'] for r in q['cases'] if r['arm']=='upper')
        self.assertAlmostEqual(q['mismatch'],min(float(np.mean(np.abs(np.array(lo)-z))) for z in itertools.permutations(hi)))
    def test_replicates(self):
        self.rows[1]['unit']=self.rows[0]['unit']
        g=p.design(self.rows,self.a,4,'probe')
        w=next(r for r in g['cases'] if r['unit']=='T0')
        self.assertEqual((g['n'],w['n']),(11,2))
        np.testing.assert_allclose(w['prob'],np.mean([r['prob'] for r in self.rows[:2]],axis=0))
        self.rows[2]['digest']=self.rows[0]['digest']
        with self.assertRaises(InputError):p.group(self.rows)
    def test_bad_arms(self):
        for k in [0,-1,1.5,True,7]:
            with self.assertRaises(InputError):p.design(self.rows,self.a,k,'probe')
        for r in self.rows:r['prob']=[.25]*4
        plan=p.design(self.rows,self.a,4,'ordinal')
        self.assertTrue(plan['flat'] and plan['boundary_tie'])
        with self.assertRaises(InputError):p.blind(plan)
    def test_identification(self):
        self.assertNotEqual(self.key,p.blind(self.plan))
        self.assertEqual(len(set(r['token'] for r in self.key)),8)
        self.assertEqual(set(p.validate_key(self.key)),{c['token'] for c in self.key})
        with self.assertRaises(InputError):p.validate_key(self.key+self.key)
    def test_return(self):
        s='token,signal,reference\n'+''.join(r['token']+(',8,4' if r['arm']=='upper' else ',2,2')+'\n' for r in self.key)
        b=p.readback(self.key,s)
        self.assertEqual((b['complete'],b['up'],b['median'],b['sign_p']),(4,4,2.,.125))
        self.assertEqual(b['interaction']['median'],1.)
        self.assertEqual(b['comparator']['median'],1.)
        b=p.readback(self.key,s.rsplit('\n',2)[0])
        self.assertEqual((b['complete'],b['signals']),(3,7))
        self.assertEqual(b['sign_p'],.25)
    def test_return_guard(self):
        t=self.key[0]['token']
        for s in ['token,signal\nZZZ,5','token,signal\n'+t+',0',
                  'token,signal,reference\n'+t+',2,','token,signal\n'+t+',5\n'+t+',5',
                  'token,signal,position\n'+t+',1,20']:
            with self.assertRaises(InputError):p.readback(self.key,s)
        self.assertIsNone(p.readback(self.key,'token,signal\n'+t+',1')['median'])
    def test_ties(self):
        b=p.readback(self.key,'token,signal\n'+''.join(r['token']+',11\n' for r in self.key))
        self.assertEqual(b['ties'],4)
        self.assertIsNone(b['sign_p'])
if __name__=='__main__':unittest.main()


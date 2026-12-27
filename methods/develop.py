"""Recreate ADEL image descriptors, the fixed split and the safe model arrays.
Run from any folder with Python 3.11 and methods/requirements.txt installed.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import argparse, csv, zipfile, hashlib, json, sys, io
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from tianhao.optics import features,rescale,pixel_id,load_image,InputError,infer

def savecsv(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader(); w.writerows(rows)
def measure(archive,item):
    name=item['fname']
    data=archive.read('her2_dataset/images/'+name)
    try:
        im=load_image(data)
        a=rescale(im)
        f,detail=features(a)
    except InputError as err:
        return dict(image=name,grade=item['HER2score'],reason=str(err))
    ref=np.asarray(im.resize((24,24),Image.Resampling.BOX),float).ravel()
    ref-=ref.mean()
    fingerprint=ref/np.linalg.norm(ref)
    out=dict(image=name,grade=int(item['HER2score']),split='',digest=pixel_id(a),width=im.width,height=im.height,
        tissue=detail['tissue'],valid=detail['valid'],flags=';'.join(detail['flags']),hot=detail['hot'])
    return (out,f,fingerprint)
def treepack(estimator,names,x):
    pack={k:[] for k in ['feature','threshold','left','right','vote']}
    start=[]
    offset=0
    for e in estimator.estimators_:
        t=e.tree_
        start.append(offset)
        for k,v in [('feature',t.feature),('threshold',t.threshold),
                    ('left',t.children_left+offset),('right',t.children_right+offset),
                    ('vote',t.value[:,0,:]/t.value[:,0,:].sum(axis=1,keepdims=True))]:
            pack[k].append(v)
        offset+=t.node_count
    result=dict(start=np.array(start,dtype='<i4'),names=np.array(names),min=x.min(axis=0),max=x.max(axis=0))
    for k,v in pack.items():
        result[k]=np.concatenate(v).astype({'vote':'<f8','feature':'<i2','threshold':'<f8'}.get(k,'<i4'))
    return result
def train(x,y):
    from sklearn.ensemble import ExtraTreesClassifier
    return ExtraTreesClassifier(n_estimators=192,min_samples_leaf=3,max_features='sqrt',
        max_depth=12,n_jobs=2,random_state=222).fit(x,y)
def run(data,out,deploy=False,example=False):
    out.mkdir(exist_ok=True,parents=True)
    with data.open('rb') as fp:assert hashlib.file_digest(fp,'md5').hexdigest()=='35456e147610932fdd829119ef884b34'
    with zipfile.ZipFile(data) as z:
        rows=list(csv.DictReader(z.read('her2_dataset/labels.csv').decode().splitlines()))
        assert len({r['fname'] for r in rows})==len(rows)==418
        for line in z.read('md5sums.tsv').decode().splitlines():
            key,h=line.split('\t')
            if key in z.namelist():assert hashlib.md5(z.read(key)).hexdigest()==h
        with ThreadPoolExecutor(3) as pool:
            res=list(pool.map(lambda r:measure(z,r),rows))
        rejected=[r for r in res if isinstance(r,dict)]
        res=[r for r in res if not isinstance(r,dict)]
        seen={}
        for r in res:
            seen.setdefault(r[0]['digest'],[]).append(r)
        clean=[]
        for group in seen.values():
            if len(group)==1: clean+=group
            else:
                conflict=len({q[0]['grade'] for q in group})>1
                if not conflict:clean.append(group[0])
                for v in group[int(not conflict):]:
                    rejected.append(dict(image=v[0]['image'],grade=v[0]['grade'],reason='Conflicting duplicate' if conflict else 'Duplicate of '+group[0][0]['image']))
        res=clean
        if rejected:savecsv(out/'rejected.csv',rejected)
        print('Rejected',len(rejected),rejected[:3])
        for g in range(4):
            ids=[r[0] for r in res if r[0]['grade']==g]
            ids.sort(key=lambda a:hashlib.sha256(('Tianhao-01|'+a['image']).encode()).hexdigest())
            for j,r in enumerate(ids):
                r['split']='test' if j<round(.4*len(ids)) else 'development'
        flags=np.array([r[0]['split']=='development' for r in res])
        s=np.array([r[2] for r in res])
        mat=s[~flags]@s[flags].T
        ordered=np.argsort(mat.ravel())[::-1][:20]
        test,trainidx=np.where(~flags)[0],np.where(flags)[0]
        sim=[]
        for k in ordered:
            i,j=np.unravel_index(k,mat.shape)
            sim.append(dict(test=res[test[i]][0]['image'],development=res[trainidx[j]][0]['image'],correlation=mat[i,j]))
        savecsv(out/'similarity.csv',sim)
        names=list(res[0][1])
        x=np.array([list(r[1].values()) for r in res])
        y=np.array([r[0]['grade'] for r in res])
        m=train(x[flags],y[flags]);pack=treepack(m,names,x[flags])
        prob=infer(x,pack)
        if not np.allclose(m.predict_proba(x),prob,atol=1e-12,rtol=0):raise ValueError('Invalid tree conversion')
        print('images',len(y),'development',flags.sum(),'test',sum(~flags),'features',x.shape[1],'max thumbnail r',mat.max())
        savecsv(out/'images.csv',[{**v[0],**v[1],**dict(zip(['p0','p1','p2','p3'],p))} for v,p in zip(res,prob)])
        path=(root/'tianhao/assets') if deploy else out
        path.mkdir(exist_ok=True,parents=True)
        np.savez_compressed(path/'forest.npz',**pack)
        (path/'overview_ids.txt').write_text(''.join(sorted(v[0]['digest']+'\n' for i,v in enumerate(res) if flags[i])),encoding='ascii',newline='\n')
        if example:
            # A demonstration of development images. Never included in held-out performance.
            chosen=[]
            for g in range(4):
                ix=np.where(flags & (y==g))[0]
                selected=sorted(ix,key=lambda i:res[i][0]['digest'])[:3]
                chosen.extend(selected)
            demo=path/'examples'
            demo.mkdir(exist_ok=True)
            files=[]
            for j,i in enumerate(sorted(chosen,key=lambda i:res[i][0]['image'][::-1])):
                v=res[i][0];file=f'field-{j+1:02d}.png'
                d=z.read('her2_dataset/images/'+v['image'])
                im=load_image(d)
                # Preserve native pixels and remove metadata, including any ancillary identifiers.
                Image.fromarray(np.asarray(im)).save(demo/file,optimize=True)
                files.append(dict(image=file,archive=v['image'],grade=v['grade']))
            savecsv(demo/'provenance.csv',files)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--deploy',action='store_true')
    p.add_argument('--example',action='store_true')
    a=p.parse_args();run(a.archive,a.out,a.deploy,a.example)


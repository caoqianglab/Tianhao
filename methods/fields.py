"""Build the second model. Use the publisher's WSI partition only."""
from pathlib import Path
from develop import (np, load_image, rescale, pixel_id, features, InputError, infer, zipfile,
                     ThreadPoolExecutor, savecsv, train, treepack, argparse, root, hashlib)
import tempfile, shutil, re, time
from collections import Counter,defaultdict

def measure(z,name):
    grade=int(re.search(r'class_([0-3])\+?/',name)[1])
    try:
        im=load_image(z.read(name))
        a=rescale(im)
        f,q=features(a)
    except InputError as e:
        return dict(image=name,grade=grade,reason=str(e))
    return (dict(image=name,grade=grade,digest=pixel_id(a),width=im.width,height=im.height,
                 tissue=q['tissue'],valid=q['valid'],flags=';'.join(q['flags']),hot=q['hot']), f)

def inner(archive,part,out):
    with tempfile.TemporaryFile(dir=out) as temp:
        name='WSI-based-dataset/'+part+'_data_wsi.zip'
        with archive.open(name) as f:shutil.copyfileobj(f,temp,1024**2)
        temp.seek(0)
        with zipfile.ZipFile(temp) as z, ThreadPoolExecutor(6) as pool:
            keys=sorted(n for n in z.namelist() if n.endswith('.png') and n.startswith('class_'))
            if len(set(keys))!=len(keys):raise ValueError('Duplicate paths in archive')
            print(part,len(keys),flush=True)
            for i,v in enumerate(pool.map(lambda name:measure(z,name),keys)):
                if (i+1)%1000==0:print('processed',i+1,flush=True)
                yield v

def run(source,out,deploy=False):
    out.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as f:
        if hashlib.file_digest(f,'md5').hexdigest()!='b34b004628283e41b6f2fc9df1f64f0c':
            raise ValueError('Expected HER2-IHC-40x WSI-based split, Zenodo 15179608')
    seen=set()
    rejected=[]
    with zipfile.ZipFile(source) as z:
        for part in ['train','test']:
            keep=[]
            groups=defaultdict(list)
            for v in inner(z,part,out):
                if type(v) is dict:
                    rejected.append(dict(split=part,**v))
                else:groups[v[0]['digest']].append(v)
            for key,rows in groups.items():
                conflict=len(set(r[0]['grade'] for r in rows))>1
                for i,(meta,f) in enumerate(rows):
                    reason=('Cross-partition repeat' if key in seen else 'Conflicting label' if conflict else
                            'Repeat in partition' if i else '')
                    if reason:
                        rejected.append(dict(split=part,image=meta['image'],grade=meta['grade'],reason=reason))
                    else:keep.append((meta,f))
            seen.update(groups.keys())
            x=np.array([list(f.values()) for meta,f in keep],float)
            y=np.array([meta['grade'] for meta,f in keep])
            if part=='train':
                names=list(keep[0][1])
                clf=train(x,y)
                pack=treepack(clf,names,x)
                path=(root/'tianhao/assets') if deploy else out
                np.savez_compressed(path/'fields.npz',**pack)
                (path/'field_ids.txt').write_text(''.join(sorted(v[0]['digest']+'\n' for v in keep)),encoding='ascii',newline='\n')
            prob=infer(x,pack)
            if not np.allclose(prob,clf.predict_proba(x),atol=1e-12,rtol=0):
                raise ValueError('Mismatch in compact model')
            print(part,'retained',len(y),np.bincount(y),flush=True)
            savecsv(out/(part+'.csv'),[{**v[0],**v[1],**dict(zip(['p0','p1','p2','p3'],p))}
                                             for v,p in zip(keep,prob)])
    if rejected:savecsv(out/'rejected.csv',rejected)
    print('Rejected',Counter(a['reason'] for a in rejected),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('archive',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--deploy',action='store_true')
    a=ap.parse_args()
    run(a.archive,a.out,a.deploy)


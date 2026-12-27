"""Compare provenance of the two HER2-IHC-40x archives. No model fitting or image exchange."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import argparse,hashlib,zipfile,io,csv,tempfile,shutil,re,json
from PIL import Image

def inspect(z,file):
    raw=z.read(file)
    with Image.open(io.BytesIO(raw)) as im:
        w,h=im.size
        mode=im.format
    return dict(file=file,grade=int(re.search(r'class_([0-3])\+?/',file)[1]),
                extension=Path(file).suffix,encoding=mode,width=w,height=h,
                bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def scan(src,variant,dest):
    expected={'wsi':'b34b004628283e41b6f2fc9df1f64f0c','patch':'c05d1e73335912cbdd8e46e349d5ec72'}
    with src.open('rb') as fp:
        if hashlib.file_digest(fp,'md5').hexdigest()!=expected[variant]:raise ValueError('Unexpected source archive')
    ledger=[]
    ids={}
    with zipfile.ZipFile(src) as outer:
        for part in ('train','test'):
            keys=[v for v in outer.namelist() if Path(v).name.startswith(part+'_') and v.endswith('.zip')]
            if len(keys)!=1:raise ValueError('Check the source partition')
            with tempfile.TemporaryFile(dir=dest) as tf:
                with outer.open(keys[0]) as reader:shutil.copyfileobj(reader,tf,1024**2)
                tf.seek(0)
                with zipfile.ZipFile(tf) as z,ThreadPoolExecutor(4) as pool:
                    names=[n for n in z.namelist() if not n.endswith('/') and n.startswith('class_')]
                    data=list(pool.map(lambda fn:inspect(z,fn),names))
            ids[part]=set(a['sha256'] for a in data)
            print(variant,part,len(data),len(ids[part]),Counter(a['encoding'] for a in data),flush=True)
            ledger.extend([dict(archive=variant,partition=part,**v) for v in data])
    with (dest/(variant+'_manifest.csv')).open('w',newline='',encoding='utf8') as fp:
        w=csv.DictWriter(fp,ledger[0],lineterminator='\n');w.writeheader();w.writerows(ledger)
    return ids

def run(wsi,patch,dest):
    dest.mkdir(exist_ok=True,parents=True)
    lanes={}
    for key,f in [('wsi',wsi),('patch',patch)]:
        prior=dest/(key+'_manifest.csv')
        if prior.exists():
            with prior.open('r',encoding='utf8') as fp:rows=list(csv.DictReader(fp))
            obj={p:set(r['sha256'] for r in rows if r['partition']==p) for p in ('train','test')}
        else:obj=scan(f,key,dest)
        for k,v in obj.items():lanes[key+'_'+k]=v
    shared={k:{j:len(a&b) for j,b in lanes.items()} for k,a in lanes.items()}
    (dest/'matched_files.json').write_text(json.dumps(shared,indent=2),encoding='utf8')
    print(shared)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('wsi','patch','output'):ap.add_argument(k,type=Path)
    args=ap.parse_args()
    run(args.wsi,args.patch,args.output)


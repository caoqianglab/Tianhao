"""Scale-limited optical features. Neither cell segmentation nor clinical scoring."""
from __future__ import annotations
from pathlib import Path
from io import BytesIO
from functools import lru_cache
import math, hashlib, base64, warnings
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

ROOT = Path(__file__).resolve().parent
SIDE, GRID, MIN_PIXELS = 576, 12, 256
LIMIT = 32_000_000
# Columns correspond to approximate haematoxylin and DAB optical-density directions.
STAIN = np.array([[.650,.268],[.704,.570],[.286,.776]], np.float64)
UNMIX = np.linalg.pinv(STAIN).astype('f4')
LUT = np.log(np.arange(1,257,dtype='f4'))

class InputError(ValueError):
    pass

def load_image(payload, reduced=False):
    if not payload or len(payload) > 24*1024**2:
        raise InputError('Choose a non-empty image up to 24 MiB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(BytesIO(payload),formats=['PNG','JPEG','TIFF','WEBP','BMP']) as im:
                if reduced:
                    if im.format!='PNG' or min(im.size)<48 or max(im.size)>SIDE or any(v%GRID for v in im.size):
                        raise InputError('Invalid project image. Use a Tianhao project saved by this version.')
                elif min(im.size)<64 or im.width*im.height>LIMIT or max(im.size)>10*min(im.size):
                    raise InputError('Use an RGB tissue overview or field from 64 px to 32 MP, with aspect ratio at most 10:1.')
                if getattr(im,'n_frames',1)!=1:
                    raise InputError('Use one RGB plane. Export a single overview or field from a slide pyramid.')
                im=ImageOps.exif_transpose(im)
                if im.mode in ('RGBA','LA','P') or 'transparency' in im.info:
                    rgb=Image.new('RGB',im.size,'white')
                    a=im.convert('RGBA')
                    rgb.paste(a,mask=a.getchannel('A'))
                    return rgb
                return im.convert('RGB')
    except InputError: raise
    except Exception as exc:
        raise InputError('Cannot decode this image. Use PNG, JPEG, BMP, WebP or a single RGB TIFF.') from exc

def rescale(image):
    m=min(1,SIDE/max(image.size))
    size=tuple(max(GRID,GRID*round(d*m/GRID)) for d in image.size)
    return np.asarray(image.resize(size, Image.Resampling.BOX))

def pixel_id(rgb):
    return hashlib.sha256(str(rgb.shape).encode()+rgb.tobytes()).hexdigest()

def _blocks(v):
    h,w=v.shape
    return v.reshape(GRID,h//GRID,GRID,w//GRID).transpose(0,2,1,3).reshape(GRID*GRID,-1)

def _stats(f,name,values):
    x=values.astype('f4',copy=False)
    qs=np.percentile(x,[10,50,75,90,95,99])
    for s,v in zip(('mean','sd','p10','p50','p75','p90','p95','p99'),[x.mean(),x.std(),*qs]):
        f[name+'_'+s]=float(v)

def features(rgb,exclude=()):
    h,w=rgb.shape[:2]
    if any(isinstance(t,bool) or not isinstance(t,int) or not 0<=t<GRID**2 for t in exclude):
        raise InputError('Invalid field selection.')
    allowed=np.ones(GRID**2,bool)
    if exclude:allowed[list(exclude)]=False
    roi=np.repeat(np.repeat(allowed.reshape(GRID,GRID),h//GRID,axis=0),w//GRID,axis=1)
    if not roi.any():raise InputError('At least one field must remain.')
    whites=np.array([np.searchsorted(np.cumsum(np.bincount(c[roi],minlength=256)),roi.sum()*.985) for c in rgb.transpose(2,0,1)]).clip(220,255)
    dr,dg,db=np.maximum(0,(LUT[whites]-LUT[rgb])).transpose(2,0,1)
    mx=rgb.max(axis=2)
    mn=rgb.min(axis=2)
    chroma=mx-mn
    tissue=roi & (mx>35) & (mn>9) & ((chroma>=11)|((dr+dg+db)>.38)) & (dr+dg+db>.095)
    n=int(tissue.sum())
    if n<MIN_PIXELS or n<.002*h*w:
        raise InputError('Too little analysable tissue. Check the stain, crop or field mask.')
    if float(np.std(dg[tissue])+np.std(db[tissue]))<.014 or np.mean(chroma[tissue])<3:
        raise InputError('Insufficient colour or contrast for H–DAB analysis.')
    H,D=[np.maximum(0,u[0]*dr+u[1]*dg+u[2]*db) for u in UNMIX]
    brown=db-dr
    share=D/(.02+H+D)
    bmask=(brown>.060)&(D>.095)
    frac=n/(w*h)
    f={}
    for name,v in [('dab',D),('haem',H),('share',share),('brown',brown),('density',dr+dg+db)]:
        _stats(f,name,v[tissue])
    for cut in (.05,.1,.2,.4,.65):
        f['above_'+str(cut)]=float((D[tissue]>cut).mean())
    f['brown_area']=float(bmask[tissue].mean())
    f['relative_dab']=float(D[tissue].sum()/(H[tissue].sum()+D[tissue].sum()+1e-6))
    valid=_blocks(tissue)
    counts=valid.sum(1)
    used=counts>=max(8,.04*valid.shape[1])
    if not used.any():raise InputError('No field reaches the minimum tissue coverage.')
    def local(v):
        return (_blocks(v)*valid).sum(1)/np.maximum(1,counts)
    values=local(D)
    area=local(bmask)
    for k,v in [('field_dab',values),('field_share',local(share)),('field_brown',area)]:
        _stats(f,k,v[used])
    f['field_hot']=float(values[used].max())
    f['field_spread']=float(np.percentile(values[used],90)-np.percentile(values[used],10))
    for key,v in (('dab',D),('haem',H)):
        diffs=[]
        for axis in (0,1):
            good=np.take(tissue,range(tissue.shape[axis]-1),axis=axis)&np.take(tissue,range(1,tissue.shape[axis]),axis=axis)
            diffs.append(np.abs(np.diff(v,axis=axis))[good])
        a=np.concatenate(diffs)
        f[key+'_edge']=float(a.mean()) if a.size else 0.
        f[key+'_edge90']=float(np.percentile(a,90)) if a.size else 0.
    flags=[]
    if frac<.025:flags.append('Sparse tissue')
    if frac>.93:flags.append('Dense field')
    if used.sum()<6:flags.append('Few occupied fields')
    if min(whites)<230:flags.append('Dark reference')
    if f['dab_edge']+f['haem_edge']<.016:flags.append('Low texture')
    details=dict(tissue=frac,pixels=n,valid=int(used.sum()),white=whites.tolist(),flags=flags,
                 mean=f['dab_mean'],brown=f['brown_area'],spread=f['field_spread'],
                 texture=f['dab_edge']+f['haem_edge'],hot=int(np.argmax(np.where(used,values,-1))),
                 grid=[round(float(v),6) if ok else None for v,ok in zip(values,used)],
                 region=[round(float(c/valid.shape[1]),5) for c in counts])
    if not all(math.isfinite(x) for x in f.values()):raise InputError('Feature computation failed.')
    return f,details

@lru_cache(maxsize=2)
def model(scale='overview'):
    if scale not in ('overview','field'):raise InputError('Unknown image scale.')
    path='fields.npz' if scale=='field' else 'forest.npz'
    with np.load(ROOT/'assets'/path,allow_pickle=False) as z:
        return {k:z[k] for k in z.files}

def infer(matrix,trees=None):
    a=model() if trees is None else trees
    x=np.atleast_2d(matrix).astype('f4')
    indices=np.broadcast_to(a['start'],(len(x),len(a['start']))).copy()
    idx=np.arange(len(x))[:,None]
    for _ in range(18):
        sp=a['feature'][indices]
        if (sp<0).all():break
        left=x[idx,sp.clip(0)]<=a['threshold'][indices]
        indices=np.where(sp<0,indices,np.where(left,a['left'][indices],a['right'][indices]))
    if (a['feature'][indices]>=0).any():raise RuntimeError('Unreadable model')
    return a['vote'][indices].mean(axis=1,dtype=float)

def score(f,scale='overview'):
    a=model(scale)
    x=np.array([f[k] for k in a['names']],float)
    p=infer(x,a)[0]
    p=p/p.sum()
    shift=int(((x<a['min'])|(x>a['max'])).sum())
    return dict(prob=p.tolist(),expected=float(p@np.arange(4)),upper=float(p[2:].sum()),
                entropy=float(-(p*np.log2(p.clip(1e-14))).sum()/2),outside=shift)

@lru_cache(maxsize=1)
def development_ids():
    return set().union(*((ROOT/'assets'/name).read_text(encoding='ascii').splitlines()
                        for name in ('overview_ids.txt','field_ids.txt')))

def analyse(payload,exclude=(),preview=True,scale='overview',reduced=False):
    if not isinstance(exclude,(tuple,list)) or len(exclude)>GRID**2:raise InputError('Invalid field selection.')
    im=load_image(payload,reduced)
    size=list(im.size)
    a=np.asarray(im) if reduced else rescale(im)
    f,data=features(a,exclude)
    data.update(score(f,scale))
    data.update(scale=scale,alternative=score(f,'field' if scale=='overview' else 'overview')['prob'])
    data.update(size=size,shape=list(a.shape[:2]),digest=pixel_id(a),excluded=sorted(set(exclude)))
    data['example']=data['digest'] in development_ids()
    if data['outside']>=8:data['flags'].append('Outside training range')
    if preview:
        o=BytesIO()
        Image.fromarray(a).save(o,format='PNG',compress_level=2)
        data['preview']='data:image/png;base64,'+base64.b64encode(o.getvalue()).decode('ascii')
    return data


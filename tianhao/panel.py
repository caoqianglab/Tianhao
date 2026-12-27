"""Cross-study rank profiles, specimen-level allocation and paired readback."""
from __future__ import annotations
import csv, hashlib, io, json, math, re, secrets
from collections import defaultdict, Counter
import numpy as np
from .optics import InputError, ROOT

ASSETS=ROOT/'assets'
ORDINAL=np.arange(4,dtype=float)/3
LIMIT=600

def text_id(value, label='Identifier'):
    if not isinstance(value,str):raise InputError(f'{label} must be text.')
    code=value.strip()
    if not re.fullmatch(r'[\w][\w .()+-]{0,47}',code):
        raise InputError(f'{label} must start with a letter, digit or underscore. Use up to 48 letters, numbers, spaces, . ( ) + - or _.')
    return code

def number(x,lo=1e-12,hi=1e12):
    try:
        if isinstance(x,bool): raise ValueError
        if isinstance(x,str) and not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?',x.strip()):
            raise ValueError
        v=float(x)
        if not lo<=v<=hi:raise ValueError
        return v
    except (ValueError,TypeError,OverflowError):
        raise InputError(f'Enter a number from {lo:g} to {hi:g}.') from None

def table(s,required,optional=(),limit=LIMIT):
    if not isinstance(s,str) or len(s)>900000:raise InputError('Use a UTF-8 CSV file under 900 kB.')
    try:
        reader=csv.reader(io.StringIO(s.lstrip('\ufeff'),newline=''),strict=True)
        header=[c.strip().lower() for c in next(reader)]
        if len(set(header))!=len(header) or not set(required)<=set(header) or set(header)-set(required)-set(optional):
            raise InputError('Required CSV columns are '+', '.join(required)+('. Optional column is '+', '.join(optional) if optional else '')+'.')
        data=[]
        for i,row in enumerate(reader,2):
            if row==[]:continue
            if len(row)!=len(header):raise InputError(f'Check the column count on CSV line {i}.')
            data.append(dict(zip(header,[v.strip() for v in row])))
            if len(data)>limit:raise InputError(f'A maximum of {limit} rows can be analysed together.')
        if not data:raise InputError('The CSV has no data rows.')
        return data
    except (StopIteration,csv.Error):
        raise InputError('Check CSV encoding and quotation marks.') from None

def ranks(x):
    """Relative midranks. Equal observations receive the same rank."""
    x=np.asarray(x,float)
    z=np.sort(x)
    return (np.searchsorted(z,x,'left')+np.searchsorted(z,x,'right'))/(2.*len(x))

def assay(csv_text):
    raw=table(csv_text,['subject','grade','ratio'],['reference'])
    multi='reference' in raw[0]
    grouped=defaultdict(list)
    for i,row in enumerate(raw,2):
        try:
            code=text_id(row['subject'],'Subject')
            if not re.fullmatch(r'[0123]\+?',row['grade']):raise InputError('Grade must be 0, 1+, 2+ or 3+.')
            g=int(row['grade'][0])
            grouped[code].append((g,number(row['ratio']),number(row['reference']) if multi else 0.))
        except InputError as e:raise InputError(f'Row {i}. {e}') from None
    subjects=[]
    for key,v in sorted(grouped.items()):
        if len({a[0] for a in v})>1:
            raise InputError('One subject has discordant grades. Adjudicate the grade or use a prespecified index lesion.')
        subjects.append((v[0][0],np.mean([a[1] for a in v]),np.mean([a[2] for a in v])))
    a=np.array(subjects)
    g=a[:,0].astype(int)
    n=np.bincount(g,minlength=4)
    if n.min()<2:raise InputError('Each grade needs at least two independent subjects. No missing grade is interpolated.')
    out={'rows':len(raw),'subjects':len(g),'counts':n.tolist(),'multiple':int(sum(len(v)>1 for v in grouped.values()))}
    for j,name in ((1,'probe'),(2,'reference')):
        if j==2 and not multi:continue
        x=a[:,j]
        def profile(g,x):
            return np.bincount(g,weights=ranks(x),minlength=4)/np.bincount(g,minlength=4)
        u=profile(g,x)
        jack=np.stack([profile(np.delete(g,i),np.delete(x,i)) for i in range(len(g))])
        out[name]=dict(weights=u.tolist(),lo=jack.min(0).tolist(),hi=jack.max(0).tolist(),
            medians=[float(np.median(x[g==k])) for k in range(4)],
            flat=bool(np.ptp(u)<1e-10),
            contrast=float(ranks(x)[g>=2].mean()-ranks(x)[g<2].mean()),
            points=[dict(grade=int(h),value=float(v),rank=float(r)) for h,v,r in zip(g,x,ranks(x))],
            jack=jack.tolist())
    if multi:
        w=.5+(np.array(out['probe']['weights'])-out['reference']['weights'])/2
        jack=.5+(np.array(out['probe']['jack'])-out['reference']['jack'])/2
        out['contrast']=dict(weights=w.tolist(),lo=jack.min(0).tolist(),hi=jack.max(0).tolist(),
                             flat=bool(np.ptp(w)<1e-10),jack=jack.tolist())
    return out

def ligand(csv_text):
    rows=table(csv_text,['candidate','energy','kd_nm'],limit=200)
    if len(rows)<2:raise InputError('Compare at least two distinct candidates.')
    vals=[]
    for i,row in enumerate(rows,2):
        try:
            name=text_id(row['candidate'],'Candidate')
            e=number(row['energy'],-1e9,1e9)
            d=number(row['kd_nm'])
            vals.append(dict(name=name,energy=e,kd=d,pkd=9-math.log10(d)))
        except InputError as ex:raise InputError(f'Row {i}. {ex}') from None
    if len(set(e['name'] for e in vals))!=len(vals):raise InputError('Use one row per candidate in the same assay.')
    vals.sort(key=lambda v:(v['energy'],v['name']))
    concordant=discordant=ties=0
    conflicts=[]
    for i,a in enumerate(vals):
        for b in vals[:i]:
            product=(a['energy']-b['energy'])*(a['kd']-b['kd'])
            if not product:ties+=1
            elif product>0:concordant+=1
            else:
                discordant+=1
                if len(conflicts)<100:conflicts.append([b['name'],a['name']])
    return dict(rows=vals,concordant=concordant,discordant=discordant,ties=ties,conflicts=conflicts,
                concordance=concordant/(concordant+discordant) if concordant+discordant else None)

def canonical(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def vector(v):
    if not isinstance(v,(tuple,list)) or len(v)!=4:raise InputError('Invalid four-class vote vector.')
    out=np.array([number(p,0,1) for p in v])
    if abs(out.sum()-1)>1e-6:raise InputError('Grade votes must sum to one.')
    return out/out.sum()

def group(items):
    if not isinstance(items,list) or not 2<=len(items)<=LIMIT:
        raise InputError(f'Choose between 2 and {LIMIT} images.')
    cases=defaultdict(list)
    seen=set()
    for r in items:
        if not isinstance(r,dict):raise InputError('Invalid specimen.')
        u=text_id(r.get('unit'),'Specimen code')
        d=r.get('digest')
        if not isinstance(d,str) or not re.fullmatch('[a-f0-9]{64}',d) or d in seen:
            raise InputError('Duplicate or invalid image. Review the specimen list.')
        seen.add(d)
        cases[u].append((d,vector(r.get('prob')),number(r.get('tissue'),0,1),
                          number(r.get('brown'),0,1),vector(r.get('alternative'))))
    result=[]
    for u,r in cases.items():
        r.sort(key=lambda v:v[0])
        d,p,t,b,alt=zip(*r)
        q=np.mean(p,axis=0)
        result.append(dict(unit=u,key=canonical(list(d)),members=list(d),n=len(d),prob=q.tolist(),
            alternative=np.mean(alt,axis=0).tolist(),tissue=float(np.mean(t)),brown=float(np.mean(b)),
            expected=float(q@np.arange(4))))
    return sorted(result,key=lambda u:u['key'])

def design(items,profile,k,mode):
    cases=group(items)
    n=len(cases)
    if n<2:raise InputError('At least two different specimen codes are required.')
    if isinstance(k,bool) or not isinstance(k,int) or not 1<=k<=n//2:
        raise InputError(f'Set the number of pairs from 1 to {n//2} for these specimen codes.')
    if mode not in ('probe','reference','contrast','ordinal') or (mode!='ordinal' and mode not in profile):
        raise InputError('Choose an available scoring profile.')
    if mode!='ordinal' and profile[mode]['flat']:
        raise InputError('All grades have the same mean rank. Use ordinal scoring or change the assay.')
    x=np.round(np.array([r['prob'] for r in cases]),14)
    alt=np.array([r['alternative'] for r in cases])
    w=ORDINAL if mode=='ordinal' else np.array(profile[mode]['weights'])
    s=x@w
    def tails(values):
        order=np.argsort(np.round(values,12),kind='stable')
        return order[:k],order[-k:]
    low,high=tails(s)
    def comparison(values):
        a,b=tails(values)
        same=len(set(low)&set(a))+len(set(high)&set(b))
        switched=len(set(low)&set(b))+len(set(high)&set(a))
        return dict(same=same,flipped=switched,total=2*k,range=float(np.ptp(values)))
    compare={'ordinal':comparison(x@ORDINAL),'brown':comparison(np.array([r['brown'] for r in cases])),
             'other':comparison(alt@w)}
    for channel in ('probe','reference','contrast'):
        if channel in profile:compare[channel]=comparison(x@profile[channel]['weights'])
    influence=np.ones(n)
    if mode!='ordinal':
        influence=np.zeros(n)
        for weights in profile[mode]['jack']:
            a,b=tails(x@weights)
            influence[list(set(low)&set(a))]+=1
            influence[list(set(high)&set(b))]+=1
        influence/=len(profile[mode]['jack'])
    order=np.argsort(np.round(s,12),kind='stable')
    gaps=[float(s[order[k]]-s[order[k-1]]),float(s[order[n-k]]-s[order[n-k-1]])]
    for i,r in enumerate(cases):
        arm='lower' if i in low else 'upper' if i in high else 'reserve'
        r.update(score=float(s[i]),arm=arm,pair=None,stability=float(influence[i]) if arm!='reserve' and mode!='ordinal' else None)
    def sort_tissue(index):
        return sorted(index,key=lambda i:(cases[i]['tissue'],cases[i]['key']))
    mismatches=[]
    for pair,(a,b) in enumerate(zip(sort_tissue(low),sort_tissue(high)),1):
        cases[a]['pair']=cases[b]['pair']=pair
        mismatches.append(abs(cases[a]['tissue']-cases[b]['tissue']))
    return dict(k=k,n=n,mode=mode,weights=w.tolist(),num_images=len(items),cuts=gaps,
                gap=float(np.mean(s[high])-np.mean(s[low])),mismatch=float(np.mean(mismatches)),
                cases=[cases[i] for i in order],compare=compare,
                boundary_tie=bool(min(gaps)<=1e-12),flat=bool(np.ptp(s)<1e-12))

def blind(plan):
    if plan['flat']:raise InputError('No measurable contrast. Review the image set before assignment.')
    selected=[dict(unit=c['unit'],pair=c['pair'],arm=c['arm'],key=c['key'])
              for c in plan['cases'] if c['arm']!='reserve']
    secrets.SystemRandom().shuffle(selected)
    used=set()
    for i,r in enumerate(selected,1):
        while True:
            token='T'+secrets.token_hex(5).upper()
            if token not in used:break
        used.add(token)
        r.update(token=token,position=i)
    return selected

def validate_key(key):
    if not isinstance(key,list) or len(key)<2 or len(key)>LIMIT or len(key)%2:raise InputError('Invalid allocation key.')
    lookup={}
    arms=Counter()
    for c in key:
        if not isinstance(c,dict) or not re.fullmatch('T[0-9A-F]{10}',str(c.get('token',''))):raise InputError('Check the token format.')
        t=c['token']
        pair=c.get('pair')
        if t in lookup or type(pair) is not int or not 1<=pair<=len(key)//2 or c.get('arm') not in ('upper','lower'):
            raise InputError('Check the allocation key for duplicated tokens, pairs or arms.')
        lookup[t]=c
        arms[(pair,c['arm'])]+=1
    if len(arms)!=len(key):raise InputError('Both arms must occur once within each pair.')
    return lookup

def readback(key,csv_text):
    lookup=validate_key(key)
    table_rows=table(csv_text,['token','signal'],['position','reference'])
    paired='reference' in table_rows[0]
    seen=set()
    vals=defaultdict(dict)
    for row in table_rows:
        token=row['token'].upper()
        if token in seen:raise InputError('A token appears more than once. Supply one value per specimen.')
        if token not in lookup:raise InputError('An unknown token was found. Check the assignment key.')
        seen.add(token)
        c=lookup[token]
        if 'position' in row and row['position']!=str(c['position']):raise InputError('A position does not match the locked token.')
        if paired and bool(row['signal'])!=bool(row['reference']):
            raise InputError('Provide both channels for each measured token, or leave both blank.')
        if row['signal']=='':continue
        vals[c['pair']][c['arm']]=(number(row['signal']),number(row['reference']) if paired else None)
    pairs=[]
    for i in range(1,len(key)//2+1):
        g=vals[i]
        l,r=g.get('lower',(None,None)),g.get('upper',(None,None))
        value=(math.log2(r[0])-math.log2(l[0])) if len(g)==2 else None
        comparator=(math.log2(r[1])-math.log2(l[1])) if len(g)==2 and paired else None
        diff=(value-comparator) if comparator is not None else None
        pairs.append(dict(pair=i,lower=l[0],upper=r[0],delta=value,ref_lower=l[1],
                          ref_upper=r[1],reference=comparator,difference=diff))
    result=dict(pairs=pairs,signals=sum(len(g) for g in vals.values()),paired=paired)
    result.update(summarise(pairs,'delta'))
    if paired:
        result.update(comparator=summarise(pairs,'reference'),interaction=summarise(pairs,'difference'))
    return result

def summarise(pairs,metric):
    diffs=[v[metric] for v in pairs if v[metric] is not None]
    pos=sum(v>1e-12 for v in diffs)
    neg=sum(v< -1e-12 for v in diffs)
    n=pos+neg
    p=min(1.,2*sum(math.comb(n,i) for i in range(min(pos,neg)+1))/2**n) if n else None
    return dict(complete=len(diffs),up=pos,
        down=neg,ties=len(diffs)-n,median=float(np.median(diffs)) if diffs else None,
        mean=float(np.mean(diffs)) if diffs else None,sign_p=p)


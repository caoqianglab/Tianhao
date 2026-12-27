"""Exact, geometry-specific pixel fingerprint matching between private projects."""
import re
from .optics import InputError

def catalogue(text):
    if not isinstance(text,str) or len(text)>2_100_000:raise InputError('Use a single-column fingerprint file with up to 30,000 rows.')
    lines=[line.strip().lower() for line in text.lstrip('\ufeff').splitlines() if line.strip()]
    if not lines or lines[0] not in ('sha256','"sha256"'):raise InputError('Choose a fingerprint list with the header sha256.')
    seen=set()
    if not 2<=len(lines)<=30001:raise InputError('Supply 1 to 30,000 fingerprint rows.')
    for i,line in enumerate(lines[1:],2):
        match=re.fullmatch(r'("?)([a-f0-9]{64})\1',line)
        if not match:raise InputError(f'Check the fingerprint on line {i}.')
        seen.add(match[2])
    return seen,len(lines)-1

def audit(items,text):
    ids,total=catalogue(text)
    if not isinstance(items,list) or len(items)>600 or not items or any(not isinstance(d,str) or not re.fullmatch('[a-f0-9]{64}',d) for d in items):
        raise InputError('Supply up to 600 current image digests.')
    duplicates=sorted({d for d in items if d in ids})
    return dict(rows=total,unique=len(ids),duplicates=duplicates)


"""Extract only the published study groups and paired measurements."""
from pathlib import Path
import argparse, csv, math, re
import xml.etree.ElementTree as et

def extract(path, out, details=None):
    root=et.parse(path).getroot()
    if not any(x.text=='10.1186/s12967-022-03865-y' for x in root.iter('article-id')):
        raise ValueError('Expected Shi et al., J Transl Med (2023), Table 1.')
    table=root.find('.//table-wrap[@id="Tab1"]')
    group=None
    cases=[]
    checks=[]
    for tr in table.iter('tr'):
        fields=[''.join(td.itertext()).strip() for td in tr.findall('td')]
        if not fields:continue
        if len(fields)==15:
            group=int(fields[0])
        elif len(fields)==13 and group:
            fields=['','']+fields
        else:
            raise ValueError('Unexpected cell span')
        grade=int(re.fullmatch(r'([0123])\s*\+?',fields[3]).group(1))
        ratio=float(fields[9])
        ref=float(fields[14])
        identifier=f'A{group:02d}'
        cases.append(dict(subject=identifier,grade=grade,ratio=ratio,reference=ref))
        for column,readout,key in [(5,ratio,'Ark2'),(10,ref,'FDG')]:
            tumour,background=map(float,(fields[column],fields[column+2]))
            computed=tumour/background
            checks.append(dict(row=len(cases),subject=identifier,grade=grade,channel=key,
                numerator=tumour,denominator=background,printed=readout,recalculated=computed,
                absolute_difference=abs(computed-readout)))
    if len(cases)!=36 or len(set(r['subject'] for r in cases))!=34:raise ValueError('Unexpected study size')
    for file,records in ((out,cases),(details,checks)):
        if file:
            with Path(file).open('w',encoding='utf8',newline='') as fp:
                w=csv.DictWriter(fp,records[0].keys(),lineterminator='\n')
                w.writeheader()
                w.writerows(records)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('xml',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--audit',type=Path)
    a=ap.parse_args()
    extract(a.xml,a.output,a.audit)


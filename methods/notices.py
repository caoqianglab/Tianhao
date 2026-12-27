"""Collect installed redistributable licence notices next to a Windows build."""
from pathlib import Path
from importlib.metadata import distribution
import shutil,sys
out=Path(sys.argv[1])/'Licenses'
out.mkdir(parents=True,exist_ok=True)
prefix=Path(sys.base_prefix)
shutil.copyfile(prefix/'LICENSE.txt',out/'Python.txt')
for name in ('numpy','pillow','pyinstaller'):
    d=distribution(name)
    paths=[p for p in d.files if p.parts[0].endswith('.dist-info') and p.name.lower().startswith(('license','copying'))]
    if not paths:raise ValueError('Missing licence for '+name)
    for i,path in enumerate(paths):
        shutil.copyfile(d.locate_file(path),out/f'{name}-{d.version}-{i+1}.txt')
for sub in ('tcl8.6','tk8.6'):
    f=prefix/'tcl'/sub/'license.terms'
    if f.exists():shutil.copyfile(f,out/f'{sub}.txt')


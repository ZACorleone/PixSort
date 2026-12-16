"""Create a private build manifest; only the verified runtime goes into Setup."""
from pathlib import Path
import hashlib,sys,shutil
from importlib.metadata import distribution
from PyInstaller.archive.readers import CArchiveReader
base=Path(__file__).resolve().parent
root=base.parent
app=root/'dist'/'PixSort'
notes=base/'notices'
notes.mkdir(exist_ok=True)
expected=set()

def add_note(path,name):
    shutil.copyfile(path,notes/name)
    expected.add(name)

for pkg in ('pillow','pi_heif','rawpy','pyinstaller','pyyaml'):
    dist=distribution(pkg)
    files=[f for f in dist.files if '.dist-info/licenses/' in f.as_posix()]
    if not files:raise RuntimeError(f'License missing for {pkg}')
    for f in files:
        add_note(dist.locate_file(f),f'{pkg}-{dist.version}-{f.name}.txt')
for f in (root/'licenses').glob('*.txt'):
    add_note(f,f.name)
for document in (root/'docs').glob('*.txt'):
    add_note(document,document.name)
add_note(root/'LICENSE','MIT-PixSort.txt')
add_note(root/'COPYRIGHT.txt','COPYRIGHT.txt')
add_note(root/'THIRD_PARTY_NOTICES.md','Components.txt')
add_note(Path(sys.base_prefix)/'LICENSE.txt','Python.txt')
if expected!={p.name for p in notes.glob('*.txt')}:
    raise RuntimeError('Unexpected notice files. Use a clean build directory.')
exe=app/'PixSort.exe'
files=[exe]+sorted(p for p in (app/'_internal').rglob('*') if p.is_file())
assert all(not p.is_symlink() and p.name not in ('catalog.json','session.lock','checks.json','ratings.json') for p in files)
assert [p.name for p in files if p.suffix.lower() in ('.png','.jpeg','.jpg','.raw','.heic','.arw','.cr3','.nef','.tif','.dng')]==['landscape.png','pixsort.png','sample.heic']
if any('x265' in p.name.lower() or 'pillow_heif' in p.name.lower() for p in files):
    raise RuntimeError('Unexpected HEIC encoder in the runtime')
if not any(p.name.startswith('_pi_heif.') for p in files):
    raise RuntimeError('Missing HEIC decoder')
manifest={}
for p in files+list(notes.glob('*.txt')):
    label=str(p.relative_to(app)) if p in files else 'licenses\\'+p.name
    manifest[label]=hashlib.sha256(p.read_bytes()).hexdigest()
(base/'manifest.sha256').write_text(''.join(f'{v}  {p}\n' for p,v in manifest.items()),'utf8')
archive=CArchiveReader(str(exe))
print('Runtime / notices:',len(files),len(manifest)-len(files))
print('Main archive:',list(archive.toc.keys())[:24])
assert not any('选片数据' in s or 'catalog.json' in s or 'ratings.json' in s or 'checks.json' in s for s in archive.toc)
print('payload check PASS')


# The direct-run edition can add the same uninstall link without replacing
# the running executable. Register files only, never a recursive directory.
if '--local-entry' in sys.argv:
    staged=Path(sys.argv[sys.argv.index('--local-entry')+1]).resolve(strict=True)
    assert staged.is_relative_to(base.parent) and staged.name=='PixSort'
    targets=[]
    folders=set()
    for p in files:
        rel=p.relative_to(app)
        ref=staged/rel
        assert (ref.is_file() and p.resolve()==p and ref.resolve()==ref
                and hashlib.sha256(ref.read_bytes()).hexdigest()==manifest[str(rel)])
        assert not any(c in str(rel) for c in '*?{}";')
        targets.append('Type: files; Name: "{app}\\'+str(rel)+'"')
        folders.update(d for d in rel.parents if d!=Path('.'))
    for d in sorted(folders,key=lambda d:(-len(d.parts),str(d))):
        targets.append('Type: dirifempty; Name: "{app}\\'+str(d)+'"')
    (base/'local-runtime.inc').write_text('\n'.join(targets)+'\n',encoding='utf-8-sig')
    print('Local-only file list verified',len(files))

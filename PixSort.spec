# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_dynamic_libs

import sys, json
from pathlib import Path
from importlib.metadata import distribution
sys.path.insert(0, SPECPATH)
from version import VERSION, COPYRIGHT, AUTHOR
from PyInstaller.utils.win32 import versioninfo as vi

number=tuple(map(int, VERSION.split('.')))+(0,)
strings={'CompanyName':AUTHOR,'ProductName':'PixSort','FileDescription':'择影 PixSort',
         'OriginalFilename':'PixSort.exe','FileVersion':VERSION,'ProductVersion':VERSION,
         'LegalCopyright':COPYRIGHT}
resource=vi.VSVersionInfo(ffi=vi.FixedFileInfo(filevers=number,prodvers=number),
    kids=[vi.StringFileInfo([vi.StringTable('040904B0',[vi.StringStruct(k,v) for k,v in strings.items()])]),
          vi.VarFileInfo([vi.VarStruct('Translation',[1033,1200])])])
out=Path(SPECPATH)/'build'
out.mkdir(exist_ok=True)
(out/'version.inc').write_text(f'#define Ver "{VERSION}"\n#define Author "{AUTHOR}"\n#define CopyrightText "{COPYRIGHT}"\n','utf8')
heif=distribution('pi-heif')
binaries=[(str(heif.locate_file(f)),'.') for f in heif.files if f.suffix.lower()=='.dll']
models=list(json.loads(Path('ai/manifest.json').read_text('utf8')))+['tags.json','tags.npy']
binaries += collect_dynamic_libs('rawpy')


a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=binaries,
    datas=[('fonts/*.ttf','fonts'), ('fonts/OFL.txt','fonts'),
           ('tests/fixtures/sample.heic','tests/fixtures'), ('docs/*.txt','docs'), ('THIRD_PARTY_NOTICES.md','docs'), ('COPYRIGHT.txt','docs'), ('pixsort.png','.'), ('landscape.png', '.')] + [('ai/'+name,'ai') for name in models],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['pillow_heif','_pillow_heif'],
    noarchive=False,
    optimize=0,
)
# NumPy and rawpy already ship these DLLs in their load directories.
# Suppress only duplicate entries for the very same input file.
nested = {(Path(dst).name.lower(),Path(src).resolve()) for dst,src,typ in a.binaries
          if Path(dst).parent.name in ('numpy.libs','rawpy') and dst.lower().endswith('.dll')}
a.binaries = [(dst,src,typ) for dst,src,typ in a.binaries
              if Path(dst).parent != Path('.') or (dst.lower(),Path(src).resolve()) not in nested]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PixSort',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version=resource,
    icon=['pixsort.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='PixSort',
)

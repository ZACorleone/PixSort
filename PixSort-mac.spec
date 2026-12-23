import sys
import json
import hashlib
from pathlib import Path
from PIL import Image

sys.path.insert(0, SPECPATH)
from version import VERSION, COPYRIGHT

manifest = json.loads(Path('ai/manifest.json').read_text('utf8'))
models = []
for name, digest in manifest.items():
    if name.endswith('.onnx'):
        path = Path('ai') / name
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError(f'Model checksum mismatch: {name}')
        models.append((str(path), 'ai'))

icon = Path(SPECPATH) / 'build' / 'PixSort.icns'
icon.parent.mkdir(exist_ok=True)
Image.open('pixsort.ico').save(icon)
data = [('fonts', 'fonts'), ('docs/*.txt', 'docs'), ('licenses','licenses'),
        ('THIRD_PARTY_NOTICES.md','docs'), ('COPYRIGHT.txt','docs'), ('LICENSE','docs'),
        ('pixsort.png','.'), ('landscape.png','.'),
        ('tests/fixtures/sample.heic','tests/fixtures'),
        ('ai/*.txt','ai'), ('ai/tags.npy','ai'), ('ai/tags.json','ai')]
a = Analysis(['app.py'], datas=data + models, excludes=['pillow_heif', '_pillow_heif'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='PixSort', console=False)
coll = COLLECT(exe, a.binaries, a.datas, name='PixSort')
app = BUNDLE(coll, name='PixSort.app', icon=str(icon), version=VERSION,
             bundle_identifier='io.github.zacorleone.pixsort',
             info_plist={'NSHumanReadableCopyright': COPYRIGHT,
                         'CFBundleShortVersionString': VERSION})

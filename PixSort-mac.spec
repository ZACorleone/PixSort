import sys, os
import json
import hashlib
from pathlib import Path
from PIL import Image

sys.path.insert(0, SPECPATH)
from version import VERSION, COPYRIGHT

manifest = json.loads(Path('ai/manifest.json').read_text('utf8'))
lite = os.environ.get('PIXSORT_LITE') == '1'
models = []
for name, digest in manifest.items():
    if not lite and name.endswith('.onnx'):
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
excluded = ['pillow_heif', '_pillow_heif']
if lite:
    marker = icon.parent / 'lite.txt'
    marker.write_text('PixSort Lite', encoding='utf8')
    data.append((str(marker), 'ai'))
    excluded.append('onnxruntime')
a = Analysis(['app.py'], datas=data + models, excludes=excluded)
# The 1.22.1 Python extension embeds the runtime and does not link the C API dylib.
a.binaries = [b for b in a.binaries if not b[0].endswith('/libonnxruntime.1.22.1.dylib')]
a.datas = [d for d in a.datas if '/Qt/translations/' not in d[0]
           or d[0].endswith(('_zh_CN.qm', '_en.qm'))]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='PixSort', console=False)
coll = COLLECT(exe, a.binaries, a.datas, name='PixSort')
app = BUNDLE(coll, name='PixSort.app', icon=str(icon), version=VERSION,
             bundle_identifier='io.github.zacorleone.pixsort',
             info_plist={'NSHumanReadableCopyright': COPYRIGHT,
                         'CFBundleShortVersionString': VERSION})

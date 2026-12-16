"""Exercise a large, synthetic, mixed duplicate catalog without personal photos."""
from pathlib import Path
import os,sys,tempfile,time
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw
from bench_batch import app, run, footprint

with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    q=app.init(root/'library')
    src=root/'samples'
    src.mkdir()
    for n in range(128):
        im=Image.new('RGB',(512,384),(n*19%256,n*31%256,n*71%256))
        ImageDraw.Draw(im).ellipse((n,80,n+190,270),fill='ivory')
        im.save(src/f'{n:04}.jpg')
    for n in range(128,2000):
        (src/f'{n:04}.jpg').write_bytes((src/f'{n%128:04}.jpg').read_bytes())
    rows,elapsed=run(src,{})
    assert len(rows)==2000 and len({r['hash'] for r in rows.values()})==128
    assert all(r.get('ai') for r in rows.values())
    print('2000 photos / 128 unique, import s',round(elapsed,2),flush=True)
    repeat,elapsed=run(src,rows)
    assert repeat is None
    w=app.Main()
    assert len(w.data)==2000
    w.goto(1)
    assert w.grid.count()==2000
    w.close()
    print('PASS reopen, repeat s',round(elapsed,2),'peak MiB',footprint())

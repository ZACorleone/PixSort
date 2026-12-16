import os, tempfile, json, math, time
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
import app, engine as E, curation as C
from PIL import Image
import numpy as np

def winners(items):
    return sorted(i['score'] for i in items if i['best'])

# A continuous sequence split into five pairs by the previous first-frame test.
rng=np.random.default_rng(42)
a,b=np.linalg.qr(rng.normal(size=(256,2)))[0].T
frames=[]
for j in range(10):
    gray=a*math.cos(j*.39)+b*math.sin(j*.39)
    frames.append(dict(hash=str(j),score=86+j,feature=E.packed([*gray,*([.12]*48),.4])))
for order in (frames,frames[::-1],frames[::2]+frames[1::2]):
    assert len(E.group(order))==1
    assert winners(order)==[93,94,95]
    assert C.recommend(order,0,2)==2
    assert winners(order)==[94,95]
    assert C.recommend(order,95,3)==1
    assert C.recommend(order,96,3)==0
    for limit in range(1,9):
        assert C.recommend(order,0,limit)==limit
        assert winners(order)==list(range(96-limit,96))
    assert C.recommend(order,0,20)==8
    assert C.recommend(order,0,0)==1
dups=[frames[0].copy() for _ in range(10)]
assert len(E.group(dups))==1 and sum(i['dup'] for i in dups)==9 and winners(dups)==[86]
for limit in range(1,9):
    assert C.recommend(dups,0,limit,True)==limit
    assert C.recommend(dups,0,limit,False)==1
    assert C.recommend(dups,87,limit,True)==0
assert len(E.group(frames[:5]))==1 and winners(frames[:5])==[88,89,90]
assert C.recommend(frames[:5],0,8)==5
mixed=[*dups,frames[1].copy(),frames[2].copy()]
assert len(E.group(mixed,limit=4,include_copies=True))==1
assert winners(mixed)==[86,86,87,88]
assert C.recommend(mixed,0,3,True)==3 and not any(i['best'] and i['dup'] for i in mixed)
other=[dict(i,hash='another',feature=frames[8]['feature']) for i in dups]
assert len(E.group(mixed+other,limit=5,include_copies=True))==2
assert len(winners(mixed))==len(winners(other))==5
# Weak visual matches should require corroborating capture metadata.
x,y=frames[0].copy(),frames[2].copy()
for i in (x,y):i.update(camera='A',taken=123456)
assert len(E.group([x,y]))==1
y['camera']='B'
assert len(E.group([x,y]))==2
print('PASS overlapping bursts, reversed order, exact copies, gates and camera guard')
assert C.category('a.ARW')=='索尼 · ARW' and C.category('b.Cr3')=='佳能 · CR3'
assert C.category('n.nef')=='尼康 · NEF' and C.category('f.raf')=='富士 · RAF'
assert C.category('x.dng','SONY')=='索尼 · DNG' and C.category('x.raw','SONY')=='索尼 · RAW'
assert C.category('a.JPEG')=='JPG' and C.category('b.png')=='PNG'
assert all(C.matches({'path':'x.'+ext},'*') for ext in E.RAW)
assert not any(C.matches({'path':'x.'+ext},'*') for ext in E.EXT-E.RAW)
print('PASS file types',len(E.EXT),'RAW',len(E.RAW))
with tempfile.TemporaryDirectory(dir='.') as tmp:
    root=Path(tmp).resolve()
    q=app.init(root)
    app.QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
    app.QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyhbd.ttc')
    pics=[]
    with Image.open('samples/img100.jpg') as src:
        im=src.resize((600,400)).convert('RGB')
        for j in range(10):
            fname=root/(str(j)+('.png' if j%2 else '.jpg'))
            im.crop((15*j,0,450+15*j,360)).save(fname)
            pic=E.inspect(fname,app.CACHE)
            pic['review']=dict(status='合格',levels=[2+j//5,4,4,4,4,j%5])
            pics.append(pic)
    assert len(E.group(pics))==1,[(p['group'],p['count']) for p in pics]
    assert winners(pics)==[90,91.25,95]
    for i in pics:i['album']=''
    app.write_catalog({i['path']:i for i in pics},[])
    w=app.Main()
    try:
        w.resize(960,620)
        w.show()
        w.goto(1)
        q.processEvents()
        print('compact',w.size())
        assert w.width()==960
        w.grid.item(0).setSelected(True)
        w.filter.setCurrentIndex(1)
        assert w.grid.count()==3
        total=0
        for kind in ('PNG','JPG'):
            w.format_filter.setCurrentIndex(w.format_filter.findData(kind))
            total+=w.grid.count()
        assert total==3 and len(w.selected())==1
        w.format_filter.setCurrentIndex(0)
        w.points.setValue(95)
        assert w.strictness.value()==95 and w.grid.count()==1
        w.strictness.setSliderDown(True)
        w.strictness.setSliderPosition(65)
        w.strictness.setSliderDown(False)
        assert w.points.value()==65 and w.grid.count()==3
        for value in range(1,9):
            w.cap.setCurrentIndex(w.cap.findData(value))
            assert w.grid.count()==value
        w.include_copies.setChecked(True)
        w.goto(2)
        w.format_filter.setCurrentIndex(w.format_filter.findData('PNG'))
        assert w.grid.count()==5
        w.goto(1)
        w.grid.selectAll()
        assert len(w.selected())==10
    finally:w.close()
    w=app.Main()
    w.goto(1)
    assert w.points.value()==65 and w.cap.currentData()==8 and w.include_copies.isChecked() and len(w.selected())==10
    assert len(winners(w.data.values()))==8 and max(winners(w.data.values()))==95
    w.close()
    print('PASS mixed-format moving crop, slider, caps, library filter, manual multi-select, relaunch')
    # First startup after upgrading a larger catalog.
    old={}
    for j in range(50):
        p=str(root/f'gone-{j}.arw')
        item=pics[0].copy()
        for key in ('rank','kind','camera','taken'):item.pop(key)
        item.update(path=p,best=True,album='kept')
        old[p]=item
    app.STATE.write_text(json.dumps(dict(data=old,albums=['kept'])),'utf8')
    w=app.Main()
    while w.job:q.processEvents();time.sleep(.01)
    assert w.page==0 and len(w.data)==50 and len(winners(w.data.values()))==8
    w.include_copies.setChecked(False)
    assert len(winners(w.data.values()))==1
    assert all(i['kind']=='索尼 · ARW' and i['album']=='kept' for i in w.data.values())
    w.close()
    print('PASS old catalog upgrade with offline files')

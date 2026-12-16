import os,time,tempfile,shutil
os.environ['QT_QPA_PLATFORM']='offscreen'
from app import *
from PySide6.QtTest import QTest
def pump():
    a.processEvents()
    time.sleep(.003)
def settle():
    t=time.perf_counter()
    for _ in range(5):pump()
    idle=0
    while idle<6:
        idle=0 if w.job or g.pending or g.active else idle+1
        pump()
        assert time.perf_counter()-t<12
    for _ in range(3):pump()
def start():
    global w,g
    w=Main();g=w.grid
    w.show();pump()
def select(k):
    it=g.item(k)
    it.setSelected(True)
    return it.data(Qt.UserRole)
def visible():
    return [it.data(Qt.UserRole) for it in g.selectedItems()]
with tempfile.TemporaryDirectory(dir='.') as folder:
    root=Path(folder).absolute()
    a=init(root)
    for name in ('msyh','msyhbd'):QFontDatabase.addApplicationFont(f'C:/Windows/Fonts/{name}.ttc')
    src=root/'input';src.mkdir()
    for f in Path('samples').glob('*.jpg'):shutil.copy(f,src/f.name)
    start()
    w.start([src]);settle()
    assert len(w.data)==6
    assert all(QPixmapCache.find(i['hash']) is not None for i in w.data.values())
    p,q=select(0),select(1)
    w.rate(p,9);w.rate(q,8)
    w.stars_filter.setCurrentIndex(w.stars_filter.findData(9));settle()
    assert g.count()==1 and visible()==[p] and len(w.selected())==2 and '隐藏 1' in w.count.text()
    w.stars_filter.setCurrentIndex(0)
    w.search.setText(Path(q).name);assert visible()==[q]
    w.search.clear();settle()
    assert len(visible())==2
    w.grab().scaledToWidth(1050,Qt.SmoothTransformation).save('speed-grid.png')
    w.goto(2);assert not w.selected()
    w.goto(1);assert len(visible())==2
    w.close();start();w.goto(1);settle()
    assert set(visible())=={p,q}
    w.filter.setCurrentIndex(5);assert g.count()==2
    w.clear_checks();assert not w.selected() and not g.count()
    w.filter.setCurrentIndex(0)
    QTest.mouseClick(g.viewport(),Qt.LeftButton,pos=g.visualItemRect(g.item(0)).center())
    QTest.mouseClick(g.viewport(),Qt.LeftButton,Qt.ShiftModifier,pos=g.visualItemRect(g.item(2)).center())
    assert len(w.selected())==3
    w.clear_checks()
    p=select(0);q=select(1)
    w.search.setText(Path(p).name)
    w.collect()
    assert len([i for i in w.data.values() if 'album' in i])==2 and not w.marked and not w.selected()
    w.stars_filter.setCurrentIndex(w.stars_filter.findData(9))
    assert g.count()==1
    w.goto(1)
    first=select(0)
    original=w.data[first]['hash']
    new=src/'副本.jpg'
    shutil.copy(first,new)
    old_analyse=E.analyse
    decoded=[]
    def track(im):
        decoded.append(True)
        return old_analyse(im)
    E.analyse=track
    w.start([src]);settle()
    assert len(decoded)==0 and not 'album' in w.data[str(new)] and w.ratings.get(w.data[str(new)])==0
    assert visible()==[first]
    with open(first,'ab') as f:f.write(b'changed')
    w.start([src]);settle()
    assert len(decoded)==1 and original!=w.data[first]['hash'] and not w.marked
    for i in range(30):
        w.search.setText('img' if i%2 else '')
        pump()
    w.goto(0)
    settle()
    assert not any(QPixmapCache.find(i['hash']) for i in w.data.values())
    assert not list((root/'thumbs').iterdir())
    w.close()
    print('PASS star thresholds; search/tab/restart; range; hidden picks; hash invalidation; duplicate albums; thumbnail cancellation')

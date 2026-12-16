import os,tempfile,shutil
os.environ['QT_QPA_PLATFORM']='offscreen'
from app import *
from PySide6.QtTest import QTest
def wait():
    for _ in range(2000):
        a.processEvents()
        if not w.job:return
        __import__('time').sleep(.01)
    raise TimeoutError()
with tempfile.TemporaryDirectory(dir='.') as tmp:
    t=Path(tmp).absolute()
    a=init(t);QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc');QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyhbd.ttc');QFontDatabase.addApplicationFont('C:/Windows/Fonts/consola.ttf')
    w=Main();w.show();a.processEvents();w.grab().scaledToWidth(910,Qt.SmoothTransformation).save('home.png')
    a.windowIcon().pixmap(64,64).save('pixsort-test.ico')
    src=t/'source';sub=src/'sub';sub.mkdir(parents=True)
    for n in range(100,106):
        f=Path(f'samples/img{n}.jpg')
        if f.exists():shutil.copy(f,src/f.name)
    f=next(src.glob('*.jpg'));shutil.copy(f,sub/f.name)
    w.start([src]);wait();QTest.qWait(200)
    print('groups',[(i['group'],Path(i['path']).name,i['score'],i['best']) for i in w.data.values()])
    assert len(w.data)==len(list(src.rglob('*.jpg')))
    assert sum(i['dup'] for i in w.data.values())==1
    g=w.grid
    for k in [0,1]:
        print(g.visualItemRect(g.item(k)))
        QTest.mouseClick(g.viewport(),Qt.LeftButton,pos=g.visualItemRect(g.item(k)).center())
    assert len(w.selected())==2
    w.grab().scaledToWidth(910,Qt.SmoothTransformation).save('grid.png')
    d=Preview(w,0);d.show();QTest.qWait(100);d.step(1);d.pick();d.pick();d.close()
    w.collect();assert g.count()==2
    w.albums.append('客片');w.selected()
    for i in w.data.values():
        if 'album' in i:i['album']='客片'
    w.save();w.close();w=Main();w.goto(2);assert w.grid.count()==2
    w.grid.selectAll()
    for i in w.selected():
        out=E.export(i,t/'export');out2=E.export(i,t/'export')
        assert out!=out2 and E.digest(out)==E.digest(out2)==i['hash']
        assert out.parent.name=='客片'
    Path(i['path']).write_bytes(b'changed')
    try:E.export(i,t/'other');raise AssertionError()
    except ValueError:pass
    assert not list((t/'other').rglob('*.jpg'))
    w.close()
    import rawpy
    print('PASS',rawpy.__version__)

import os,tempfile,shutil,time
os.environ['QT_QPA_PLATFORM']='offscreen'
from app import *
from PySide6.QtTest import QTest
with tempfile.TemporaryDirectory(dir='.') as tmp:
    root=Path(tmp).absolute()
    a=init(root)
    for font in ('msyh','msyhbd'):QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font+'.ttc')
    w=Main();w.show();a.processEvents()
    src=root/'样片';src.mkdir()
    for n in range(100,106):
        f=Path(f'samples/img{n}.jpg')
        shutil.copy(f,src/f.name)
    shutil.copy(src/'img100.jpg',src/'重复.jpg')
    def load():
        w.start([src])
        while w.job:a.processEvents();time.sleep(.01)
        a.processEvents()
    load()
    g=w.grid
    it=g.item(0);key=it.data(Qt.UserRole)
    item=w.data[key]
    other=w.data[g.item(1).data(Qt.UserRole)]
    assert item['hash']==other['hash']
    snapshot=item.copy()
    def click(k,val):
        r=ratings.card_area(g.visualItemRect(g.item(k)))
        pos=QPoint(r.left()+12*val-6 if val else r.right()-11,r.center().y())
        QTest.mouseClick(g.viewport(),Qt.LeftButton,pos=pos);a.processEvents()
    for v in list(range(1,11))+[0,7]:
        click(0,v)
        assert w.ratings.get(item)==v and not g.selectedItems() and not w.ratings.get(other)
    assert item==snapshot
    it.setSelected(True)
    for k,v in [(1,3),(2,10),(3,8)]:click(k,v)
    assert g.selectedItems()==[it]
    w.grab().scaledToWidth(1000,Qt.SmoothTransformation).save('stars-grid.png')
    d=Preview(w,0);d.show();a.processEvents()
    assert d.stars.value==7
    for v in range(1,11):
        QTest.mouseClick(d.stars,Qt.LeftButton,pos=QPoint(16*v-8,17))
        assert d.stars.value==v and w.ratings.get(item)==v
    QTest.mouseClick(d.stars,Qt.LeftButton,pos=QPoint(d.stars.width()-10,17))
    assert d.stars.value==0
    QTest.keyClick(d,Qt.Key_5);assert d.stars.value==10
    QTest.keyClick(d,Qt.Key_0);assert d.stars.value==0
    QTest.mouseClick(d.stars,Qt.LeftButton,pos=QPoint(136,17))
    d.step(1);assert d.stars.value==3
    d.step(-1);assert d.stars.value==9
    d.grab().scaledToWidth(1000,Qt.SmoothTransformation).save('stars-preview.png')
    d.close();w.collect();assert g.count()==1
    click(0,5);assert w.ratings.get(item)==5 and not g.selectedItems()
    w.close();w=Main();w.show();w.goto(2);a.processEvents()
    assert w.ratings.get(w.data[key])==5
    assert w.ratings.get(dict(item,hash='different'))==0
    load()
    assert w.ratings.get(w.data[key])==5 and w.ratings.get(other)==3
    assert E.digest(key)==item['hash']==E.digest(E.export(w.data[key],root/'out'))
    w.close()
    print('PASS 10 levels, clear, keyboard, switching, multi-select, library, reload, reimport, copies and original export')

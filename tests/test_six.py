import os,shutil,tempfile,time,json
os.environ['QT_QPA_PLATFORM']='offscreen'
from pathlib import Path
import app,engine as E,library as L,assessment as R,judging as J
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication,QMessageBox
from PIL import Image,ImageFilter

def wait():
    until=time.monotonic()+12
    while w.job:
        q.processEvents();time.sleep(.005)
        assert time.monotonic()<until
    q.processEvents()
def names():
    return [Path(w.grid.item(j).data(Qt.UserRole)).name for j in range(w.grid.count())]
def pick(k):
    w.grid.item(k).setSelected(True)
def choose():
    d=q.activeModalWidget()
    assert isinstance(d,L.Destinations)
    for name in ('旅行','人像','交付'):
        d.entry.setText(name);d.create()
    QTest.mouseClick(d.list.viewport(),Qt.LeftButton,pos=d.list.visualItemRect(d.list.item(2)).center())
    assert d.chosen()==['旅行','人像'],d.chosen()
    d.grab().save('build/destinations.png')
    d.ok.click()
def move():
    d=q.activeModalWidget()
    for k in [0,2]:d.list.item(k).setCheckState(Qt.Checked)
    assert d.chosen()==['旅行','交付']
    d.ok.click()
def review():
    d=q.activeModalWidget()
    assert isinstance(d,J.Review)
    assert all(f.maximum()==4 and f.minimum()==-1 for f in d.fields)
    d.grab().save('build/scores.png')
    for field in d.fields:field.setValue(field.maximum())
    assert R.grade(d.values())==(400,400)
    for reason in d.reasons:reason.setText('测试证据')
    d.note.setText('测试调整')
    d.accept()
def open_review():
    d=w.desk
    assert isinstance(d,app.Preview) and d.window() is w
    assert q.activeModalWidget() is None
    assert [x for x in q.topLevelWidgets() if x.isVisible()]==[w]
    assert len(d.parts)==6
    QTimer.singleShot(0,review)
    d.details.click()
    assert '100.00' in d.info.text()
    d.accept()
def delete(confirm):
    def click():
        box=q.activeModalWidget()
        box.button(QMessageBox.Yes if confirm else QMessageBox.No).click()
    QTimer.singleShot(0,click)
    w.delete.click()

with tempfile.TemporaryDirectory(dir='.') as td:
    root=Path(td).resolve()
    q=app.init(root)
    for name in ('msyh','msyhbd'):app.QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+name+'.ttc')
    src=root/'photos';src.mkdir()
    files=['IMG_2.JPG','IMG_10.JPG','IMG_1.JPG']
    for name,k in zip(files,[101,102,103]):shutil.copy(f'samples/img{k}.jpg',src/name)
    orig={p:E.digest(p) for p in src.iterdir()}
    frame=E.read(src/files[1],1080)
    assert R.observe(frame)['sharp']>R.observe(frame.filter(ImageFilter.GaussianBlur(10)))['sharp']
    assert R.observe(Image.new('RGB',(240,400),'black'))['span']==0
    w=app.Main();w.resize(960,620);w.show();w.start([src]);wait()
    assert w.width()==960
    for i in w.data.values():
        assert sum(i['parts'])==i['score'] and len(i['parts'])==6
        assert all(0<=v<=m for v,m in zip(i['parts'],R.WEIGHTS))
    unchanged=names()
    w.sort_by.setCurrentIndex(1)
    assert names()==[files[2],files[0],files[1]]
    pick(1);pick(2)
    w.sort_by.setCurrentIndex(2)
    assert names()==[files[1],files[0],files[2]] and len(w.grid.selectedItems())==2
    w.sort_by.setCurrentIndex(0);assert names()==unchanged
    path=w.grid.item(0).data(Qt.UserRole)
    w.rate(path,7)
    w.preview(w.grid.item(0))
    open_review()
    assert w.desk is None and w.stack.currentIndex()==1
    assert w.data[path]['score']==100 and w.ratings.get(w.data[path])==7
    assert len(w.selected())==2
    QTimer.singleShot(0,choose)
    w.add.click()
    assert w.page==2 and w.grid.count()==2
    assert w.sidebar.item(0).text().startswith('全部精选图片') and w.sidebar.item(0).text().endswith('2')
    assert not w.delete.isEnabled()
    QTest.qWait(230);w.grab().save('build/library.png')
    w.sidebar.setCurrentRow(2);assert w.grid.count()==2
    pick(0);chosen=w.selected()[0]['path']
    w.sort_by.setCurrentIndex(2);assert w.selected()[0]['path']==chosen
    QTimer.singleShot(0,move);w.move.click()
    assert L.members(w.data[chosen])==['旅行','交付']
    w.sidebar.setCurrentRow(3);assert w.grid.count()==1
    w.grid.selectAll()
    w.apply_folders(w.selected(),['交付'],w.albums,True)
    assert w.grid.count()==2
    w.sidebar.setCurrentRow(0);w.grid.selectAll()
    allfiles=L.export_plan(w.selected(),None)
    assert len(allfiles)==5
    for i in allfiles:
        target=E.export(i,root/'out');assert E.digest(target)==orig[Path(i['path'])]
    w.sidebar.setCurrentRow(2);w.grid.selectAll()
    assert [i['album'] for i in L.export_plan(w.selected(),'旅行')]==['旅行','旅行']
    w.close();w=app.Main();w.show();w.goto(2)
    assert w.data[path]['score']==100 and len(L.members(w.data[chosen]))==2
    w.set_score(w.data[path],dict(levels=w.data[path]['auto_levels'],status='合格'))
    assert w.data[path]['auto_levels']==w.data[path]['levels']
    w.sidebar.setCurrentRow(2);delete(False);assert '旅行' in w.albums
    for _ in range(3):w.sidebar.setCurrentRow(2);delete(True)
    assert not w.albums and w.grid.count()==2
    w.sidebar.setCurrentRow(1)
    assert w.grid.count()==2 and not w.delete.isEnabled()
    w.close()
    assert all(E.digest(p)==h for p,h in orig.items())
    print('PASS rubric, corrections, natural order, name reversal, multi-membership, move/append, scoped export, cancel/delete, unfiled, persistence, originals')
    # Migrate an isolated catalog from the single-album format.
    prior=json.loads((root/'catalog.json').read_text('utf8'))
    prior['albums']=['旧分类']
    prior.pop('group_version',None)
    for item in prior['data'].values():
        item['album']='旧分类'
        item.pop('also',None)
    (root/'catalog.json').write_text(json.dumps(prior),'utf8')
    prior=json.loads((root/'catalog.json').read_text('utf8'))
    w=app.Main();wait()
    assert w.albums==prior['albums'] and w.data.keys()==prior['data'].keys()
    for p,i in w.data.items():
        assert i['hash']==prior['data'][p]['hash'] and L.members(i)==L.members(prior['data'][p])
        assert i.get('score') is None or sum(i['parts'])==i['score'] and len(i['parts'])==6
    print('Migration',len(w.data),'files',len(w.marked),'marked',sum(bool(i.get('pending')) for i in w.data.values()),'pending')
    w.close()

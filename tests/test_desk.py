"""Exercise actual modal transitions and persistent state against a disposable library."""
import os, tempfile, time, traceback
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
from PIL import Image
from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtWidgets import QApplication
import app, desk, engine as E

with tempfile.TemporaryDirectory(dir='.') as tmp:
    root=Path(tmp).absolute()
    q=app.init(root)
    w=app.Main()
    pics=[]
    for j,shape in enumerate([(800,1200),(1200,800),(1100,600),(800,1000)]):
        path=root/f'frame_{j}.jpg'
        Image.new('RGB',shape,(20+j*50,120,105)).save(path)
        pics.append(E.inspect(path,app.CACHE))
    E.group(pics)
    w.data={i['path']:i for i in pics}
    w.save()
    w.show()
    w.goto(1)
    w.grid.item(3).setSelected(True)
    w.grid.item(0).setSelected(True)
    assert not w.dark and w.compare.isEnabled()
    errors=[]
    sequence=[]
    def advance():
        d=QApplication.activeModalWidget()
        try:
            sequence.append(1)
            stage=len(sequence)
            if stage==1:
                assert d.compare and not d.dark and d.pair==[3,0]
                d.panes[0].rate(9)
                d.switch('theme')
            elif stage==2:
                assert d.compare and d.dark and d.pair==[3,0] and d.k==3
                d.step(1)
                assert d.pair==[3,1]
                d.panes[1].toggle()
                d.swap()
                assert d.pair==[1,3]
                d.switch('single')
            elif stage==3:
                assert not d.compare and d.k==3
                d.mirrors[w.sort_by].setCurrentIndex(2)
                assert d.k==0 and d.current().path==pics[3]['path']
                d.switch('compare')
            elif stage==4:
                assert d.pair==[2,0]
                d.switch('single')
            elif stage==5:
                d.switch('theme')
            elif stage==6:
                assert isinstance(d,app.Preview) and d.k==0
                d.switch('compare')
            else:
                assert not d.dark and d.pair==[2,0]
                d.accept()
                return
            QTimer.singleShot(65,advance)
        except Exception:
            errors.append(traceback.format_exc())
            if d:d.reject()
    QTimer.singleShot(65,advance)
    w.compare.click()
    assert not errors,errors
    assert len(sequence)==7 and len(w.marked)==3
    w.toggle_theme()
    w.goto(2)
    assert w.grid.dark and not w.views.isHidden()
    assert w.theme_button.toolTip()=='切换浅色'
    w.goto(0)
    assert w.grid.dark and w.views.isHidden()
    assert q.property('night')
    w.goto(1)
    assert w.grid.dark
    d=desk.Desk(w,0,'compare',[0,1])
    d.show()
    a,b=(p.photo for p in d.panes)
    for _ in range(300):
        q.processEvents()
        if a.frame and b.frame:break
        time.sleep(.01)
    assert a.frame and b.frame
    a.zoom_to(1.75)
    assert b.native and b.ratio==1.75
    b.center=QPointF(.58,.6)
    b.moved.emit()
    assert a.center==b.center
    d.linked.click()
    b.zoom_to(1.66)
    assert a.ratio==1.75
    d.linked.click()
    assert a.ratio==b.ratio
    d.fit.click()
    assert not a.native and not b.native
    d.close()
    assert not a.busy and not b.busy and not d.strip.worker.isRunning()
    w.close()
    w=app.Main()
    w.goto(1)
    assert w.dark and len(w.marked)==3 and w.ratings.get(pics[3])==9
    w.search.setText('frame_3')
    assert not w.compare.isEnabled() and w.single.isEnabled()
    w.close()
    print('Desk tests passed')

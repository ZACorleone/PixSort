"""Visual consistency and library navigation on the compact desktop."""
import os,tempfile
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
import app,desk,engine as E
from PIL import Image
from PySide6.QtGui import QFontDatabase,QTextLayout
from typography import text_font
from PySide6.QtCore import QSize,Qt
from PySide6.QtWidgets import QLabel,QPushButton,QComboBox,QLineEdit

with tempfile.TemporaryDirectory(dir='.') as td:
    t=Path(td).absolute()
    q=app.init(t)
    for font in ('segoeui.ttf','seguisym.ttf','msyh.ttc','msyhbd.ttc','NotoSansSC-VF.ttf'):
        QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font)
    w=app.Main()
    w.resize(960,620)
    w.show()
    items=[]
    for n in range(5):
        file=t/f'多语言文件名_IMG_00{n}.jpg'
        Image.new('RGB',(400,250),(48,50*n,86)).save(file)
        items.append(E.inspect(file,app.CACHE))
    E.group(items)
    for item in items:item.update(album='成片')
    w.albums=['成片']
    w.data={item['path']:item for item in items}
    def faces(text,font):
        layout=QTextLayout(text,font)
        layout.beginLayout()
        layout.createLine().setLineWidth(1800)
        layout.endLayout()
        runs=layout.glyphRuns()
        assert runs and all(0 not in run.glyphIndexes() for run in runs),text
        return {run.rawFont().familyName() for run in runs}
    def audit(root):
        q.processEvents()
        assert root.size()==QSize(960,620),root.size()
        family=w.heading.fontInfo().family()
        for font in (text_font(14),w.nav[1].font(),w.add.font(),w.heading.font()):
            assert faces('照片评分与精选库',font)=={'Microsoft YaHei UI'},faces('照片评分与精选库',font)
            assert faces('RAW 1/250 85.00',font)=={'Segoe UI'},faces('RAW 1/250 85.00',font)
        for control in root.findChildren(app.QWidget):
            if not isinstance(control,(QLabel,QPushButton,QComboBox,QLineEdit)) or not control.isVisible():continue
            info=control.fontInfo()
            assert info.weight()==400,(control.objectName(),info.weight())
            assert info.family()==family,(control.objectName(),family,info.family())
    for dark in (False,True):
        if w.dark!=dark:w.theme_button.click()
        for page in (0,1,2):
            w.goto(page)
            audit(w)
            assert w.grid.dark==dark and w.views.isVisible()==bool(page)
        w.grid.item(1).setSelected(True)
        w.grid.item(3).setSelected(True)
        assert desk.initial_pair(w,0)==[1,3]
        for d in (app.Preview(w,1),desk.Desk(w,1,'compare')):
            d.show()
            audit(d)
            assert d.add.text()=='返回精选库'
            d.pick()
            d.pick()
            assert len(w.selected())==2 and not w.marked
            d.close()
    w.close()
    print('Studio typography, two themes, six workspace states and library selection passed')

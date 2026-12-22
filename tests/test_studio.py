"""Visual consistency and library navigation on the compact desktop."""
import os,tempfile
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import app,desk,engine as E
from PIL import Image
from PySide6.QtGui import QTextLayout
from typography import title_serif_font,text_font,serif_font,mono_font,register_windows_fonts,CHAT_FONTS,TITLE_SERIF_FONTS,SERIF_FONTS,SCORE_SERIF_FONTS,MONO_FONTS
from PySide6.QtCore import QSize,Qt
from PySide6.QtWidgets import QLabel,QAbstractButton,QComboBox,QLineEdit,QSpinBox

with tempfile.TemporaryDirectory(dir='.') as td:
    t=Path(td).absolute()
    q=app.init(t)
    register_windows_fonts()
    w=app.Main()
    w.setAttribute(Qt.WA_ShowWithoutActivating)
    w.show()
    w.resize(960,620)  # Resize after Windows has installed the custom caption.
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
        allowed=set(CHAT_FONTS+TITLE_SERIF_FONTS+SERIF_FONTS+SCORE_SERIF_FONTS+MONO_FONTS)
        for font,stack in ((text_font(13),CHAT_FONTS),(title_serif_font(14),TITLE_SERIF_FONTS),(serif_font(25),SERIF_FONTS),(serif_font(26,italic=True),SCORE_SERIF_FONTS),(mono_font(12),MONO_FONTS)):
            assert font.weight()==400 and tuple(font.families())==stack
            assert font.italic()==(stack==SCORE_SERIF_FONTS)
            assert faces('照片评分与精选库 RAW 1/250 85.00',font)<=allowed
        forbidden={'MiSans','Noto Sans SC','Noto Serif SC'}
        assert not allowed & forbidden
        assert root.bar.mark.compact
        assert not faces(root.bar.mark.title,root.bar.mark.title_font) & forbidden
        assert faces('择影',root.bar.mark.title_font)=={'STZhongsong'}
        assert faces('80',mono_font(13))=={'IBM Plex Mono'}
        assert faces('分',mono_font(13))=={'STZhongsong'}
        assert faces('94.5',serif_font(34,True))=={'Cormorant Garamond'}
        assert faces('PixSort',serif_font(19))=={'Instrument Serif'}
        assert faces('选片精选库筛选推荐条件全部照片',text_font(13))=={'STZhongsong'}
        assert faces('筛选推荐条件直方图拍摄参数作品评分',title_serif_font(14))=={'STZhongsong'}
        if w.points.isVisible() and root is w:
            assert w.points.font().pixelSize()==13
            assert faces('分',w.points.font())=={'STZhongsong'}
        for control in root.findChildren(app.QWidget):
            if not isinstance(control,(QLabel,QAbstractButton,QComboBox,QLineEdit,QSpinBox)) or not control.isVisible():continue
            info=control.fontInfo()
            assert info.weight()==400,(control.objectName(),info.weight())
            if control.objectName() in ('captionButton','closeButton'):continue
            text=control.currentText() if isinstance(control,QComboBox) else control.text()
            if text.strip():assert not faces(text,control.font()) & forbidden,text
            cjk=''.join(ch for ch in text if '\u4e00'<=ch<='\u9fff')
            if cjk:assert faces(cjk,control.font())=={'STZhongsong'},(control.objectName(),cjk,faces(cjk,control.font()))
            assert info.family() in allowed,(control.objectName(),info.family())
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
            d.setAttribute(Qt.WA_ShowWithoutActivating)
            d.show()
            audit(d)
            assert d.add.text()=='返回精选库'
            d.pick()
            d.pick()
            assert len(w.selected())==2 and not w.marked
            d.close()
    w.close()
    print('Studio typography, two themes, six workspace states and library selection passed')

"""Bilingual workflow regression on isolated sample photos."""
import os, tempfile, shutil, csv, re, json
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import app, languages as lang, reports, judging, desk, commentary_en, engine
from PySide6.QtTest import QTest
from PySide6.QtGui import QFontDatabase
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog, QComboBox

def visible_text(widget):
    for obj in widget.findChildren(app.QWidget):
        if not obj.isVisible():continue
        if isinstance(obj,(app.QLabel,app.QAbstractButton,app.QLineEdit)):yield obj.text()
        if isinstance(obj,QComboBox):yield from [obj.itemText(n) for n in range(obj.count())]
        if isinstance(obj,app.QPlainTextEdit):yield obj.toPlainText()
        yield obj.toolTip()

def check(widget,filename):
    QTest.qWait(100)
    assert widget.grab().save(str(out/(filename+'.png')))
    if lang.UI=='en':
        bad=[v for v in visible_text(widget) if re.search('[一-龥]',v.replace(str(root),'').replace('中 / EN','').replace('旅行',''))]
        assert not bad,bad[:5]
    print(filename,widget.size())

out=Path('build')
with tempfile.TemporaryDirectory(dir='.') as td:
    root=Path(td).resolve()
    q=app.init(root)
    for font in ('segoeui.ttf','seguisym.ttf','msyh.ttc','msyhbd.ttc','NotoSansSC-VF.ttf'):
        QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font)
    w=app.Main()
    w.resize(960,620)
    w.show()
    try:
        photos=[]
        for k in range(3):
            p=root/f'IMG_{k}.jpg'
            shutil.copyfile('samples/img100.jpg',p)
            photos.append(engine.inspect(p,app.CACHE))
        engine.group(photos)
        for i in photos:i['album']='旅行'
        w.data={i['path']:i for i in photos}
        w.albums=['旅行']
        w.save()
        original=app.STATE.read_bytes()
        w.goto(0)
        check(w,'zh-home')
        def change():
            dialog=q.activeModalWidget()
            for k in dialog.findChildren(QComboBox):k.setCurrentIndex(1)
            dialog.grab().save('build/languages.png')
            dialog.accept()
        QTimer.singleShot(50,change)
        w.language_button.click()
        assert lang.UI==lang.FILES=='en'
        check(w,'en-home')
        w.toggle_theme()
        check(w,'en-dark')
        w.goto(1)
        w.grid.item(0).setSelected(True)
        w.search.setText('IMG_1')
        w.sort_by.setCurrentIndex(2)
        assert len(w.selected())==1
        w.change_language('zh','en')
        assert w.search.text()=='IMG_1' and w.sort_by.currentIndex()==2 and w.grid.count()==1
        assert w.selected()==photos[:1]
        w.change_language('en','zh')
        w.search.clear()
        check(w,'en-grid')
        w.goto(2,2)
        w.grid.item(0).setSelected(True)
        selected=w.selected()
        w.change_language('zh','en')
        w.change_language('en','zh')
        assert w.sidebar.currentRow()==2 and w.selected()==selected
        check(w,'en-library')
        w.goto(1)
        w.toggle_theme()
        for mode in ('single','compare'):
            d=desk.Desk(w,0,mode)
            d.show()
            try:
                check(d,'en-'+mode)
                if mode=='single':
                    d.hist.buttons['亮度'].click()
                    assert d.hist.plot.mode=='亮度'
                    rev=judging.Review(d,photos[0])
                    rev.show()
                    for tab in range(5):
                        rev.tabs.setCurrentIndex(tab)
                        check(rev,'en-rev'+str(tab))
                    rev.accept()
                    assert rev.record['status']==photos[0]['status']
                    assert rev.record['reasons']==photos[0]['auto_reasons']
                    rev.close()
            finally:d.close();d.shutdown()
        assert app.STATE.read_bytes()==original
        for code in ('en','zh'):
            report=reports.export(root,code,photos,w.ratings)
            with report.open(encoding='utf-8-sig') as f:rows=list(csv.reader(f))
            assert len(rows)==4 and rows[1][:2]==['IMG_0.jpg','旅行']
            assert rows[0][0]==lang.tr('文件名',code)
            assert reports.export(root,code,photos,w.ratings)!=report
            guide=reports.export(root,code)
            assert lang.guide(code) in guide.read_text('utf-8-sig')
        w.close()
        app.init(root)
        assert lang.UI=='en' and lang.FILES=='zh'
        w=app.Main()
        assert w.nav[1].text()=='Review' and w.marked
        w.show()
        w.goto(1)
        w.resize(1280,800)
        check(w,'en-review')
        w.change_language('zh','zh')
        w.goto(0)
        check(w,'zh-start')
    finally:w.close()
print('PASS')

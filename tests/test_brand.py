"""Measure and render the actual compact toolbar, with no user catalog."""
import os, tempfile
from pathlib import Path
import app, desk
from PySide6.QtGui import QFontDatabase
from PySide6.QtCore import Qt,QRect
from PySide6.QtWidgets import QPushButton
from PySide6.QtTest import QTest

out=Path('build/brand')
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir='.') as tmp:
    root=Path(tmp).resolve()
    q=app.init(root)
    if q.platformName()=='offscreen':
        for f in ('segoeui.ttf','seguisb.ttf','msyh.ttc','msyhbd.ttc'):
            QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+f)
    w=app.Main()
    w.setAttribute(Qt.WA_ShowWithoutActivating)
    w.resize(960,620)
    w.show()
    try:
        w.goto(1)
        for code in ('zh','en'):
            w.change_language(code,'zh')
            for dark in (True,False):
                if w.dark!=dark:w.toggle_theme()
                QTest.qWait(65)
                h=w.bar
                ratio=h.devicePixelRatioF()
                mode='dark' if dark else 'light'
                name=f'{q.platformName()}-{round(ratio*100)}-{code}-{mode}'
                assert h.mark.isVisible() and h.mark.accessibleName()=='择影 PixSort'
                assert h.mark.geometry().right()<min(b.x() for b in w.nav)
                assert max(b.geometry().right() for b in w.nav)<h.views.x()
                assert h.views.geometry().right()<w.language_button.x()
                assert w.width()==960,w.size()
                assert h.grab(QRect(0,0,360,52)).save(str(out/(name+'.png')))
                assert h.grab().save(str(out/(name+'-full.png')))
                print(name,'PASS')
    finally:w.close()

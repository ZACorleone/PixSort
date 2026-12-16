"""Exercise the real import controls in a temporary, offscreen workspace."""
import os,sys,tempfile
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
import app
from studio import current,theme
from PySide6.QtGui import QFontDatabase
from PySide6.QtCore import Qt,QPoint,QRectF
from PySide6.QtTest import QTest

calls=[]
class Host:
    def files(self):calls.append('photo')
    def folder(self):calls.append('folder')
    def goto(self,page):calls.append(('history',page))

with tempfile.TemporaryDirectory(dir='.') as t:
    q=app.init(Path(t))
    for font in ('segoeui.ttf','seguisym.ttf','msyh.ttc','msyhbd.ttc'):
        QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font)
    w=app.Landing(Host())
    w.history.setText('4')
    w.resize(1280,730)
    w.show()
    q.processEvents()
    def snap(name):
        if '--preview' in sys.argv:
            region=w.files.geometry().united(w.history.geometry()).adjusted(-20,-14,20,16)
            assert w.grab(region).save('build/check-'+name+'.png')
    def check_edges(b):
        im=w.grab(b.geometry()).toImage()
        W,H=im.width(),im.height()
        color=current().ink if b is w.files else current().bg
        for x in range(5,W-5):
            for y in (0,H-1):
                assert im.pixelColor(x,y).name()==color,(b.key,x,y,im.pixelColor(x,y).name(),color)
        for y in range(5,H-5):
            for x in (0,W-1):
                assert im.pixelColor(x,y).name()==color
    for dark in (True,False):
        theme(q,dark)
        w.files.clearFocus()
        QTest.mouseMove(w,QPoint(20,20))
        QTest.qWait(260)
        name='night' if dark else 'paper'
        snap(name)
        for b in (w.files,w.folder,w.history):
            pos=QPoint(70,b.height()//2)
            check_edges(b)
            calls.clear()
            QTest.mouseMove(b,pos)
            QTest.qWait(180)
            assert b._hover.currentValue()==1.,b.key
            before=b.grab().toImage()
            QTest.mousePress(b,Qt.LeftButton,pos=pos)
            QTest.qWait(55)
            assert b._origin==pos and b._opacity.currentValue()>0
            if b is w.folder:snap(name+'-wave')
            after=b.grab().toImage()
            assert before!=after and calls==[]
            assert before.pixelColor(70,5)!=after.pixelColor(70,5)
            QTest.mouseRelease(b,Qt.LeftButton,pos=pos)
            expected=('history',1) if b is w.history else b.key
            assert calls==[expected]
            QTest.qWait(270)
            assert b.grab().toImage()==before
            QTest.mousePress(b,Qt.LeftButton,pos=pos)
            QTest.mouseMove(b,QPoint(-15,-15))
            QTest.mouseRelease(b,Qt.LeftButton,pos=QPoint(-15,-15))
            assert calls==[expected]
            QTest.mouseMove(w,QPoint(20,20))
            QTest.qWait(270)
            check_edges(b)
            b.clearFocus()
            b.setFocus(Qt.TabFocusReason)
            assert b._keyboard
            QTest.keyClick(b,Qt.Key_Space)
            assert b._origin==QRectF(b.rect()).center() and calls==[expected,expected]
            b.clearFocus()
            QTest.mouseClick(b,Qt.LeftButton,pos=pos)
            assert calls==[expected]*3
            b.clearFocus()
            b.hide()
            b.show()
            q.processEvents()
            assert b._opacity.currentValue()==0.
        print(name,'PASS')
    w.close()

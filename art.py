from languages import tr
from pathlib import Path
from brand import Mark
from typography import text_font
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt,QPointF,QRectF,Signal
from PySide6.QtGui import QPainter,QColor,QPen,QPixmap,QFont,QPolygonF

def landscape():
    return QPixmap(str(Path(__file__).with_name('landscape.png')))

class Vista(QWidget):
    clicked=Signal()
    def __init__(self):
        super().__init__();self.pic=landscape();self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(tr('选择照片'))
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton and self.rect().contains(e.pos()):self.clicked.emit()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        w,h=self.width(),self.height()
        s=max(.6,min(w/940,h/788,1.5))
        panel=QRectF(self.rect())
        if not self.pic.isNull():
            scale=max(panel.width()/self.pic.width(),panel.height()/self.pic.height())
            a,b=panel.width()/scale,panel.height()/scale
            p.drawPixmap(panel,self.pic,QRectF((self.pic.width()-a)*.65,(self.pic.height()-b)*.50,a,b))
        p.setPen(QPen(QColor('#f9f2e3'),max(1.25,1.7*s)))
        for u in (-1,1):
            for v in (-1,1):
                x=40*s if u>0 else w-40*s;y=40*s if v>0 else h-40*s
                p.drawPolyline(QPolygonF([QPointF(x+u*22*s,y),QPointF(x,y),QPointF(x,y+v*22*s)]))
        p.end()

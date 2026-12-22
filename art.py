from languages import tr
from pathlib import Path
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt,QPointF,QRectF,Signal
from PySide6.QtGui import QPainter,QColor,QPen,QPixmap,QPolygonF,QPainterPath,QLinearGradient

def landscape():
    return QPixmap(str(Path(__file__).with_name('landscape.png')))

class Vista(QWidget):
    clicked=Signal()
    def __init__(self):
        super().__init__();self.pic=landscape();self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(tr('选择照片'))
        self._hover=False
    def enterEvent(self,e):
        self._hover=True
        self.update()
    def leaveEvent(self,e):
        self._hover=False
        self.update()
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton and self.rect().contains(e.pos()):self.clicked.emit()
    def hideEvent(self,e):
        self.pic=QPixmap()
        super().hideEvent(e)
    def paintEvent(self,e):
        if self.pic.isNull():self.pic=landscape()
        p=QPainter(self);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        w,h=self.width(),self.height()
        s=max(.6,min(w/940,h/788,1.5))
        panel=QRectF(self.rect())
        frame=QPainterPath()
        frame.addRoundedRect(panel,2,2)
        p.setClipPath(frame)
        if not self.pic.isNull():
            scale=max(panel.width()/self.pic.width(),panel.height()/self.pic.height())
            a,b=panel.width()/scale,panel.height()/scale
            p.drawPixmap(panel,self.pic,QRectF((self.pic.width()-a)*.65,(self.pic.height()-b)*.50,a,b))
        from studio import current
        c=current()
        for start,end,top,bottom in ((0,h*.18,42,0),(h*.72,h,0,76)):
            shade=QLinearGradient(0,start,0,end)
            shade.setColorAt(0,QColor(12,11,9,top))
            shade.setColorAt(1,QColor(12,11,9,bottom))
            p.fillRect(panel,shade)
        edge=panel.adjusted(.5,.5,-.5,-.5)
        p.setPen(QPen(QColor(255,255,255,28) if c.dark else QColor(25,24,22,34),1))
        p.drawRoundedRect(edge,2,2)
        if self._hover:
            glow=QColor(c.brass)
            glow.setAlpha(185)
            p.setPen(QPen(glow,1.5))
            p.drawRoundedRect(edge,2,2)
        margin=(44 if self._hover else 38)*s
        reticle=QColor('#f5f2ea')
        reticle.setAlpha(250 if self._hover else 195)
        p.setPen(QPen(reticle,max(1.2,1.55*s)))
        for x,u in ((margin,1),(w-margin,-1)):
            for y,v in ((margin,1),(h-margin,-1)):
                p.drawPolyline(QPolygonF([QPointF(x+u*20*s,y),QPointF(x,y),QPointF(x,y+v*20*s)]))
        p.translate(w/2,h/2)
        for length in (w,h,w,h):
            reticle.setAlpha(185 if self._hover else 105)
            p.setPen(QPen(reticle,1))
            p.drawLine(QPointF(length/2-14*s,0),QPointF(length/2-22*s,0))
            reticle.setAlpha(165 if self._hover else 75)
            p.setPen(QPen(reticle,1))
            p.drawLine(QPointF(2.5*s,0),QPointF(7*s,0))
            p.rotate(90)
        p.end()

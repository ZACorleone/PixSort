"""Warm paper workspace, with a responsive viewfinder and native keyboard controls."""
from languages import tr
from PySide6.QtCore import Qt,QPointF,QRectF,QVariantAnimation,QEasingCurve
from PySide6.QtGui import QPainter,QPen,QColor,QFont,QFontMetricsF,QPolygonF,QPalette,QPainterPath
from PySide6.QtWidgets import QWidget,QFrame,QLabel,QHBoxLayout,QPushButton
from art import Mark,Vista
from typography import text_font
from studio import theme,Header,current

def glyph(p,key,x,y,size,color):
    p.save();p.translate(x,y);p.scale(size/24,size/24)
    p.setRenderHint(QPainter.Antialiasing);p.setPen(QPen(QColor(color),1.55,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    def poly(*points):p.drawPolyline(QPolygonF([QPointF(*pt) for pt in points]))
    if key=='photo':
        p.drawRoundedRect(QRectF(7,2,15,15),2,2);poly((3,8),(3,21),(16,21),(16,20))
        p.drawEllipse(QPointF(12,7),1.5,1.5);poly((10,17),(18,9),(22,13))
    elif key=='folder':
        poly((2,19),(2,5),(3,4),(9,4),(12,7),(20,7),(21,10));poly((2,19),(6,10),(23,10),(20,20),(3,20),(2,19))
    elif key=='arrow':poly((6,18),(18,6));poly((6,6),(18,6),(18,18))
    elif key=='shield':
        poly((3,6),(12,2),(21,6),(20,15),(17,19),(12,22),(7,19),(4,15),(3,6));poly((8,12),(11,15),(16,10))
    elif key=='history':
        p.drawArc(QRectF(3,3,18,18),-165*16,310*16);poly((3,3),(3,9),(9,9));poly((12,7),(12,12),(16,14))
    p.restore()

class Action(QPushButton):
    def __init__(self,parent,key,text,run):
        super().__init__(text,parent);self.key=key;self.clicked.connect(lambda:run())
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet('QPushButton { border:none; background:transparent; padding:0 }')
        self._keyboard=False
        self._origin=QPointF()
        self._hover=self._animation()
        self._spread=self._animation()
        self._opacity=self._animation()
        self.pressed.connect(self._press)
        self.released.connect(lambda:self._animate(self._opacity,0.,220))

    def _animation(self):
        a=QVariantAnimation(self)
        a.setStartValue(0.)
        a.setEndValue(0.)
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.valueChanged.connect(self.update)
        return a

    @staticmethod
    def _animate(a,end,ms,start=None):
        if start is None:start=a.currentValue()
        a.stop()
        a.setDuration(ms)
        a.setStartValue(start)
        a.setEndValue(end)
        a.start()

    def enterEvent(self,event):
        super().enterEvent(event)
        self._animate(self._hover,1.,140)

    def leaveEvent(self,event):
        super().leaveEvent(event)
        self._animate(self._hover,0.,170)

    def focusInEvent(self,event):
        self._keyboard=event.reason() in (Qt.TabFocusReason,Qt.BacktabFocusReason,Qt.ShortcutFocusReason)
        super().focusInEvent(event)

    def focusOutEvent(self,event):
        self._keyboard=False
        super().focusOutEvent(event)

    def mousePressEvent(self,event):
        self._keyboard=False
        self._origin=event.position()
        super().mousePressEvent(event)

    def keyPressEvent(self,event):
        self._origin=QRectF(self.rect()).center()
        super().keyPressEvent(event)

    def _press(self):
        self._animate(self._spread,1.,320,.08)
        self._animate(self._opacity,1.,85,.65)
        # Native file pickers can suspend Qt timers on the first click.
        self.repaint()

    def hideEvent(self,event):
        for a in (self._hover,self._spread,self._opacity):
            a.stop()
            a.setStartValue(0.)
            a.setEndValue(0.)
        super().hideEvent(event)

    def paintEvent(self,event):
        p=QPainter(self);r=self.rect();w,h=r.width(),r.height()
        primary=self.key=='photo';history=self.key=='history'
        c=current()
        fg=c.bg if primary else c.ink
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        shape=QPainterPath()
        shape.addRoundedRect(QRectF(r),3,3)
        p.setClipPath(shape)
        if primary:p.fillRect(r,QColor(c.ink))
        tint=QColor(c.hover if primary else c.soft)
        tint.setAlphaF(1. if self._keyboard else self._hover.currentValue())
        p.fillRect(r,tint)
        opacity=self._opacity.currentValue()
        if opacity:
            x,y=self._origin.toTuple()
            radius=(max(x,w-x)**2+max(y,h-y)**2)**.5*self._spread.currentValue()
            wave=QColor(fg)
            wave.setAlphaF(.135*opacity)
            p.setPen(Qt.NoPen)
            p.setBrush(wave)
            p.drawEllipse(self._origin,radius,radius)
        p.restore()
        p.setPen(QColor(fg))
        f=text_font(16);f.setLetterSpacing(QFont.AbsoluteSpacing,0 if tr('择影')=='PixSort' else 1)
        p.setFont(f);size=round(f.pixelSize()*1.24);gap=18
        glyph(p,self.key,1 if history else gap,(h-size)/2,size,fg)
        mid=Qt.AlignVCenter
        if history:
            p.drawText(r.adjusted(size+14,0,0,0),mid|Qt.AlignLeft,tr('继续上次选片'))
            p.drawText(r.adjusted(0,0,-3,0),mid|Qt.AlignRight,self.text()+tr(' 张    →'))
        else:
            p.drawText(r.adjusted(gap*2+size-4,0,0,0),mid|Qt.AlignLeft,self.text())
            glyph(p,'arrow',w-gap-size,(h-size)/2,size,fg)
        p.end()

class Landing(QWidget):
    def __init__(self,main):
        super().__init__()
        self.art=Vista();self.art.setParent(self);self.art.clicked.connect(main.files)
        self.files=Action(self,'photo',tr('选择照片'),main.files)
        self.folder=Action(self,'folder',tr('选择文件夹'),main.folder)
        self.history=Action(self,'history','',lambda:main.goto(1))
        self.history.setAccessibleName(tr('继续上次选片'))
    def resizeEvent(self,e):
        w,h=self.width(),self.height()
        gutter=min(88,max(32,round(w*.051)))
        right=max(294,min(428,round(w*.266)))
        x=w-right-gutter
        inset=min(56,max(24,round(h*.05)))
        self.art.setGeometry(gutter,inset,x-2*gutter,h-2*inset)
        size=min(54,max(44,round(h*.065)))
        y=h//2-24
        self.files.setGeometry(x,y,right,size)
        self.folder.setGeometry(x,y+size+12,right,size)
        self.history.setGeometry(x,y+size*2+76,right,54)
    def paintEvent(self,event):
        c=current()
        x,y=self.files.x(),self.files.y()
        w=self.files.width()
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            def line(t,top,px,color):
                p.setFont(text_font(px))
                p.setPen(QColor(color))
                p.drawText(QRectF(x,top,w,px*1.65),Qt.AlignLeft|Qt.AlignVCenter,t)
            line(tr('导入照片'),y-127,min(43,round(w*.117)),c.ink)
            line(tr('拖入照片或文件夹，开始选片'),y-60,16,c.mute)
            line('RAW   /   JPEG   /   HEIC   /   TIFF   /   PNG',self.folder.geometry().bottom()+15,13,c.mute)
            note=tr('本机处理，保留原片与拍摄信息')
            credit=tr('制作 · ZA.Corleone')
            credit_font=text_font(12)
            p.setFont(text_font(13))
            credit_y=self.art.geometry().bottom()-12
            required=26+p.fontMetrics().horizontalAdvance(note)+18+QFontMetricsF(credit_font).horizontalAdvance(credit)
            y=credit_y-(21 if required>w else 0)
            glyph(p,'shield',x,y-9,17,c.mute)
            p.setPen(QColor(c.mute))
            p.drawText(QRectF(x+26,y-12,w-26,24),Qt.AlignVCenter|Qt.AlignLeft,note)
            p.setFont(credit_font)
            p.setOpacity(.82)
            p.drawText(QRectF(x,credit_y-12,w,24),Qt.AlignVCenter|Qt.AlignRight,credit)

from PySide6.QtWidgets import QComboBox,QSpinBox
class Choice(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(current().mute),1.3,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        p.translate(self.width()-13,self.height()/2)
        p.drawPolyline(QPolygonF([QPointF(-4,-2),QPointF(0,2),QPointF(4,-2)]));p.end()

class Number(QSpinBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(current().mute),1.2))
        p.translate(self.width()-10,self.height()/4)
        p.drawLine(-3,0,3,0);p.drawLine(0,-3,0,3)
        p.translate(0,self.height()/2);p.drawLine(-3,0,3,0);p.end()

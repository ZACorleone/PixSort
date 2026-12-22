"""Optical lightbox, with a responsive viewfinder and native keyboard controls."""
import math
from languages import tr
from PySide6.QtCore import Qt,QSize,QPointF,QRectF,QVariantAnimation,QEasingCurve
from PySide6.QtGui import QPainter,QPen,QColor,QFont,QFontMetricsF,QPolygonF,QCursor,QRegion,QPainterPath
from PySide6.QtWidgets import QPushButton,QWidget,QComboBox,QSpinBox,QCheckBox,QListView,QStyledItemDelegate
from art import Vista
from typography import text_font,serif_font,mono_font
from studio import current

def glyph(p,key,x,y,size,color):
    p.save();p.translate(x,y);p.scale(size/24,size/24)
    p.setRenderHint(QPainter.Antialiasing);p.setPen(QPen(QColor(color),1.45,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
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
        shape.addRect(QRectF(r))
        p.setClipPath(shape)
        if primary:p.fillRect(r,QColor(c.ink))
        h_val=1. if self._keyboard else self._hover.currentValue()
        if h_val > 0.001:
            tint=QColor(c.hover if primary else c.soft)
            tint.setAlphaF(h_val)
            p.fillRect(r,tint)
            if not primary:
                edge=QColor(c.line_strong)
                edge.setAlphaF(h_val)
                p.setPen(QPen(edge,1))
                p.drawRect(QRectF(r).adjusted(.5,.5,-.5,-.5))
            bar=QColor(c.brass)
            bar.setAlphaF(h_val)
            p.fillRect(QRectF(0,10,2.5,h-20),bar)
        if primary:p.fillRect(QRectF(3,10,2,h-20),QColor(c.brass))
        opacity=self._opacity.currentValue()
        if opacity:
            x,y=self._origin.toTuple()
            radius=(math.hypot(max(x,w-x),max(y,h-y))+6)*self._spread.currentValue()
            wave=QColor(c.bg if primary else c.accent)
            wave.setAlphaF((.16 if primary else .14)*opacity)
            p.setPen(Qt.NoPen)
            p.setBrush(wave)
            p.drawEllipse(self._origin,radius,radius)
        p.restore()
        p.setRenderHint(QPainter.TextAntialiasing)
        p.setPen(QColor(fg))
        f=text_font(15);f.setLetterSpacing(QFont.AbsoluteSpacing,0 if tr('择影')=='PixSort' else .5)
        p.setFont(f);size=round(f.pixelSize()*1.24);gap=18
        glyph(p,self.key,1 if history else gap,(h-size)/2,size,fg)
        mid=Qt.AlignVCenter
        if history:
            p.drawText(r.adjusted(size+14,0,0,0),mid|Qt.AlignLeft,tr('继续上次选片'))
            p.setPen(QColor(c.accent))
            p.drawText(r.adjusted(0,0,-3,0),mid|Qt.AlignRight,self.text()+tr(' 张    →'))
        else:
            p.drawText(r.adjusted(gap*2+size-4,0,0,0),mid|Qt.AlignLeft,self.text())
            glyph(p,'arrow',w-gap-size+1.5*h_val,(h-size)/2-1.5*h_val,size,fg)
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
            p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            def line(t,top,px,color):
                p.setFont(serif_font(px) if px>20 else text_font(px))
                p.setPen(QColor(color))
                p.drawText(QRectF(x,top,w,px*1.65),Qt.AlignLeft|Qt.AlignVCenter,t)
            p.fillRect(QRectF(x,y-140,24,1.5),QColor(c.brass))
            line(tr('导入照片'),y-127,min(43,round(w*.117)),c.ink)
            line(tr('拖入照片或文件夹，开始选片'),y-60,15,c.mute)
            p.setFont(mono_font(12))
            top=self.folder.geometry().bottom()+14
            width=(w-24)/5
            for n,label in enumerate(('RAW','JPEG','HEIC','TIFF','PNG')):
                chip=QRectF(x+n*(width+6)+.5,top+.5,width-1,22)
                edge=QColor(c.line if n else c.accent)
                if not n:edge.setAlpha(75)
                p.setBrush(QColor(c.card if n else c.accent_soft))
                p.setPen(edge)
                p.drawRect(chip)
                p.setPen(QColor(c.mute if n else c.accent))
                p.drawText(chip,Qt.AlignCenter,label)
            if self.history.isVisible():
                p.setPen(QColor(c.line))
                p.drawLine(x,top+38,x+w-1,top+38)
            note=tr('本机处理，保留原片与拍摄信息')
            credit=tr('制作 · ZA.Corleone')
            credit_font=text_font(12)
            p.setFont(text_font(13))
            credit_y=self.art.geometry().bottom()-12
            required=26+p.fontMetrics().horizontalAdvance(note)+18+QFontMetricsF(credit_font).horizontalAdvance(credit)
            y=credit_y-(21 if required>w else 0)
            glyph(p,'shield',x,y-9,17,c.brass)
            p.setPen(QColor(c.mute))
            p.drawText(QRectF(x+26,y-12,w-26,24),Qt.AlignVCenter|Qt.AlignLeft,note)
            p.setFont(credit_font)
            p.setPen(QColor(c.faint))
            p.drawText(QRectF(x,credit_y-12,w,24),Qt.AlignVCenter|Qt.AlignRight,credit)

def motion(widget,ms,curve=QEasingCurve.OutCubic):
    a=QVariantAnimation(widget)
    a.setDuration(ms)
    a.setEasingCurve(curve)
    a.setStartValue(0.)
    a.setEndValue(0.)
    a.valueChanged.connect(widget.update)
    return a

def glide(a,end,start=None):
    if start is None:start=a.currentValue()
    a.stop()
    a.setStartValue(start)
    a.setEndValue(end)
    a.start()

def blend(a,b,t):
    a,b=QColor(a),QColor(b)
    return QColor.fromRgbF(*(x+(y-x)*t for x,y in zip(a.getRgbF(),b.getRgbF())))

def diamond(p,center,size,color):
    p.save()
    p.translate(center)
    p.rotate(45)
    p.fillRect(QRectF(-size/2,-size/2,size,size),QColor(color))
    p.restore()

class InkButton(QPushButton):
    def __init__(self,*args):
        super().__init__(*args)
        self.setCursor(Qt.PointingHandCursor)
        self.wave=motion(self,460)
        self.origin=QPointF()
        self.radius=0.

    def ripple(self,pos,end):
        self.origin=QPointF(pos)
        x,y=self.origin.toTuple()
        self.radius=math.hypot(max(x,self.width()-x),max(y,self.height()-y))+6
        glide(self.wave,end)

    def enterEvent(self,e):
        super().enterEvent(e)
        self.ripple(e.position(),1.)

    def leaveEvent(self,e):
        super().leaveEvent(e)
        self.ripple(self.mapFromGlobal(QCursor.pos()),0.)

    def paintEvent(self,e):
        c=current()
        t=self.wave.currentValue() if self.isEnabled() else 0.
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            p.setFont(self.font())
            r=QRectF(self.rect()).adjusted(.5,.5,-.5,-.5)
            p.setPen(QColor(c.brass if self.hasFocus() else c.line_strong))
            p.drawRect(r)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c.hover if self.isDown() else c.ink))
            if t==1.:p.fillRect(self.rect(),p.brush())
            else:p.drawEllipse(self.origin,self.radius*t,self.radius*t)
            p.setPen(blend(c.ink_soft,c.bg,t) if self.isEnabled() else QColor(c.faint))
            p.drawText(self.rect(),Qt.AlignCenter,self.text())

class DiamondCheckBox(QCheckBox):
    def __init__(self,*args):
        super().__init__(*args)
        self.turn=motion(self,340)
        self.bloom=motion(self,260,QEasingCurve.OutBack)
        self.toggled.connect(lambda checked:glide(self.bloom,float(checked)))
        self.setCursor(Qt.PointingHandCursor)

    def enterEvent(self,e):
        super().enterEvent(e)
        glide(self.turn,1.)

    def leaveEvent(self,e):
        super().leaveEvent(e)
        glide(self.turn,0.)

    def sizeHint(self):
        s=super().sizeHint()
        return QSize(s.width()+5,max(22,s.height()))

    def paintEvent(self,e):
        c=current()
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            p.setFont(self.font())
            fg=c.ink if self.isChecked() or self.underMouse() else c.ink_soft
            p.setPen(QColor(fg if self.isEnabled() else c.faint))
            p.drawText(self.rect().adjusted(26,0,0,0),Qt.AlignLeft|Qt.AlignVCenter,self.text())
            p.translate(11,self.height()/2)
            p.rotate(45+90*self.turn.currentValue())
            p.setPen(QPen(QColor(c.brass if self.isChecked() or self.hasFocus() or self.underMouse() else c.line_strong),1.2))
            p.drawRect(QRectF(-6.5,-6.5,13,13))
            side=max(0.,5.5*self.bloom.currentValue())
            p.fillRect(QRectF(-side/2,-side/2,side,side),QColor(c.brass))

class WashiItemDelegate(QStyledItemDelegate):
    def sizeHint(self,o,index):
        s=super().sizeHint(o,index)
        return QSize(s.width()+40,max(32,s.height()+8))

    def paint(self,p,o,index):
        view=self.parent()
        c=current()
        r=QRectF(o.rect)
        pillow=view.pillow.currentValue()
        p.save()
        p.setClipRect(r,Qt.IntersectClip)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        hit=r.intersected(pillow)
        t=hit.height()/r.height()
        if t:
            p.fillRect(hit,QColor(c.soft))
            p.fillRect(QRectF(hit.x(),hit.y(),2,hit.height()),QColor(c.brass))
        p.setFont(text_font(13))
        p.setPen(blend(c.ink_soft,c.ink,t))
        text=p.fontMetrics().elidedText(str(index.data()),Qt.ElideRight,max(0,o.rect.width()-38))
        p.drawText(r.adjusted(10+4*t,0,-20,0),Qt.AlignLeft|Qt.AlignVCenter,text)
        if index.row()==view.combo.currentIndex():
            diamond(p,QPointF(r.right()-12,r.center().y()),5.5,c.brass)
        p.restore()

class WashiComboView(QListView):
    def __init__(self,combo):
        super().__init__(combo)
        self.combo=combo
        self.pillow=motion(self.viewport(),200)
        self.pillow.setStartValue(QRectF())
        self.pillow.setEndValue(QRectF())
        self.setMouseTracking(True)
        self.entered.connect(self.follow)

    def follow(self,index,snap=False):
        if not index.isValid():return
        r=QRectF(self.visualRect(index))
        if snap or r!=self.pillow.endValue():
            glide(self.pillow,r,r if snap else None)

    def currentChanged(self,index,old):
        super().currentChanged(index,old)
        if self.isVisible():self.follow(index)

    def scrollContentsBy(self,dx,dy):
        super().scrollContentsBy(dx,dy)
        self.follow(self.currentIndex(),True)

class Choice(QComboBox):
    def __init__(self,*args):
        super().__init__(*args)
        self.trace=motion(self,460)
        self.fold=motion(self,200)
        self.opened=False
        view=WashiComboView(self)
        self.setView(view)
        self.setItemDelegate(WashiItemDelegate(view))
        self.setMaxVisibleItems(12)
        self.setCursor(Qt.PointingHandCursor)
        self.fold.valueChanged.connect(self.reveal)

    def reveal(self,t):
        if not self.opened:return
        popup=self.view().window()
        if popup is self.window():return
        if t>=1:popup.clearMask()
        else:popup.setMask(QRegion(0,0,popup.width(),max(1,round(popup.height()*(.72+.28*t)))))

    def showPopup(self):
        if not self.count():return
        width=max(self.fontMetrics().horizontalAdvance(self.itemText(i)) for i in range(self.count()))
        self.view().setMinimumWidth(min(width+62,480))
        self.opened=True
        super().showPopup()
        popup=self.view().window()
        below=self.mapToGlobal(self.rect().bottomLeft())
        screen=self.screen().availableGeometry()
        if below.y()+popup.height()+5<=screen.bottom():
            below.setX(min(below.x(),screen.right()-popup.width()+1))
            below.setY(below.y()+5)
            popup.move(below)
        self.view().follow(self.view().currentIndex(),True)
        glide(self.trace,1.)
        glide(self.fold,1.,0.)
        self.reveal(0.)

    def hidePopup(self):
        self.opened=False
        if self.view().window() is not self.window():self.view().window().clearMask()
        super().hidePopup()
        glide(self.fold,0.)
        if not self.underMouse():glide(self.trace,0.)

    def enterEvent(self,e):
        super().enterEvent(e)
        glide(self.trace,1.)

    def leaveEvent(self,e):
        super().leaveEvent(e)
        if not self.opened:glide(self.trace,0.)

    def paintEvent(self,event):
        c=current()
        t=self.trace.currentValue()
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            p.setFont(self.font())
            r=QRectF(self.rect()).adjusted(.75,.75,-.75,-.75)
            if self.objectName()!='inline' or t or self.hasFocus():
                p.fillRect(r,QColor(c.card))
                p.setPen(QColor(c.brass if self.hasFocus() else c.line))
                p.drawRect(r)
                p.setPen(blend(c.line,c.brass,t*.5))
                p.drawRect(r.adjusted(3,3,-3,-3))
                path=QPainterPath()
                path.addRect(r)
                if t:
                    p.setPen(QPen(QColor(c.brass),1.25))
                    p.drawPath(path.trimmed(0.,t))
            p.setPen(blend(c.ink_soft,c.ink,t) if self.isEnabled() else QColor(c.faint))
            text=p.fontMetrics().elidedText(self.currentText(),Qt.ElideRight,max(0,self.width()-33))
            p.drawText(r.adjusted(9,0,-21,0),Qt.AlignLeft|Qt.AlignVCenter,text)
            p.translate(self.width()-13,self.height()/2)
            p.rotate(45+180*self.fold.currentValue())
            p.setPen(QPen(QColor(c.brass),1.2))
            p.drawRect(QRectF(-3,-3,6,6))

class Number(QSpinBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(current().mute if self.isEnabled() else current().faint),1.35))
        p.translate(self.width()-10,self.height()/4)
        p.drawLine(-3,0,3,0);p.drawLine(0,-3,0,3)
        p.translate(0,self.height()/2);p.drawLine(-3,0,3,0);p.end()

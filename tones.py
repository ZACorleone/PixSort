"""Histogram statistics of the current decoded image; never kept in the catalog."""
from languages import tr
from studio import current
from typography import mono_font
from PySide6.QtCore import Qt,Signal,QRectF,QPointF
from PySide6.QtGui import (QImage,QPainter,QColor,QPen,QPolygonF,QPainterPath,
                           QLinearGradient)
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QDialog,QLabel,
                                QPushButton,QButtonGroup,QToolTip)

def measure(img):
    import numpy as np
    w,h=img.width(),img.height()
    counts=np.zeros((4,256),dtype=np.int64)
    ends=[0,0]
    n=0
    # Small strips keep peak memory independent of the megapixel count.
    formats={QImage.Format_RGB888:(3,(0,1,2)),QImage.Format_RGB32:(4,(2,1,0)),
             QImage.Format_RGBA8888:(4,(0,1,2)),QImage.Format_RGBX8888:(4,(0,1,2)),
             QImage.Format_ARGB32:(4,(2,1,0))}
    step=max(1,131072//w)
    for top in range(0,h,step):
        rows=min(step,h-top)
        if img.format() in formats:
            src=img
            offset=top*img.bytesPerLine()
        else:
            src=img.copy(0,top,w,rows).convertToFormat(QImage.Format_RGBA8888)
            offset=0
        channels,order=formats[src.format()]
        pixels=np.ndarray((rows,w,channels),dtype=np.uint8,buffer=src.constBits(),
                          offset=offset,strides=(src.bytesPerLine(),channels,1))
        if src.hasAlphaChannel():pixels=pixels[pixels[...,3]!=0]
        r,g,b=(pixels[...,k] for k in order)
        n+=r.size
        # Integer approximation to the same 0.299 / 0.587 / 0.114 luma used in scoring.
        y=np.multiply(r,77,dtype=np.uint16)
        y+=np.multiply(g,150,dtype=np.uint16)
        y+=np.multiply(b,29,dtype=np.uint16)
        y+=128
        y>>=8
        for k,v in enumerate((r,g,b,y)):
            counts[k]+=np.bincount(v.ravel(),minlength=256)
        ends[0]+=int(np.count_nonzero(np.minimum(np.minimum(r,g),b)==0))
        ends[1]+=int(np.count_nonzero(np.maximum(np.maximum(r,g),b)==255))
    return dict(bins=counts.tolist(),ends=ends,n=n,size=(w,h))

def percent(count,total):
    if not count:return '0%'
    if count*10000<total:return '<0.01%'
    return f'{100*count/total:.2f}%'

COLORS_SCOPE=('#d58074','#93ae80','#8598bf','#eeece6')
COLORS_TEXT_LIGHT=('#c43232','#485f36','#48446a','#443f36')
COLORS_TEXT_DARK=('#ff6e6e','#aaca96','#bfb7e0','#eeece6')

def triangle_color(mask):
    return ('#55575c','#df7564','#91b87e','#dec99e','#8b99bc','#c88eb6','#87abaf','#eeeeee')[mask]

class Plot(QWidget):
    enlarged=Signal()
    def __init__(self):
        super().__init__()
        self.stats=None
        self.dark=current().dark
        self.mode='RGB'
        self.level=None
        self.pixel=None
        self.setMouseTracking(True)
        self.setMinimumHeight(162)
        self.setAccessibleName(tr('RGB 和亮度直方图，0 至 255 级'))

    def area(self):return QRectF(1,1,self.width()-2,self.height()-67)
    def active(self):return (0,1,2) if self.mode=='RGB' else (('R','G','B','亮度').index(self.mode),)
    def edge(self,k):
        idx=255*k
        bins=self.stats['bins']
        ids=self.active()
        count=self.stats['ends'][k] if len(ids)==3 else bins[ids[0]][idx]
        mask=sum((7 if c==3 else 1<<c) for c in ids if bins[c][idx])
        return count,mask

    def paintEvent(self,event):
        p=QPainter(self)
        try:self.render_chart(p)
        finally:p.end()

    def render_chart(self,p):
        a=self.area()
        w=self.width()
        p.setRenderHint(QPainter.Antialiasing)
        c=current()
        frame=QPainterPath()
        frame.addRect(QRectF(a))
        p.setPen(QPen(QColor(255,255,255,26) if c.dark else QColor(25,24,22,50),1))
        p.save()
        p.setClipPath(frame)
        p.fillRect(a,QColor(c.scope))
        p.setPen(QPen(QColor(235,226,205,28),1,Qt.DashLine))
        for frac in (.25,.5,.75):
            x=a.x()+frac*a.width()
            p.drawLine(QPointF(x,a.top()),QPointF(x,a.bottom()))
        p.setPen(QPen(QColor(235,226,205,18),1,Qt.DashLine))
        y=a.center().y()
        p.drawLine(QPointF(a.left(),y),QPointF(a.right(),y))
        p.setPen(QPen(QColor(235,226,205,52),1))
        for val in (0,64,128,192,255):
            x=a.left()+val/255*a.width()
            p.drawLine(QPointF(x,a.bottom()-4),QPointF(x,a.bottom()))
        if not self.stats or not self.stats['n']:
            p.setPen(QColor('#c6c8ca'))
            p.drawText(a,Qt.AlignCenter,tr('暂无影调数据') if self.stats else tr('正在读取影调…'))
            p.restore()
            p.drawPath(frame)
            return
        bins=self.stats['bins']
        total=self.stats['n']
        ids=self.active()
        # Keep all channels on a shared square-root scale; preserve exact counts.
        mx=max(max(bins[c]) for c in ids)
        def path(values):
            line=QPainterPath()
            for x,v in enumerate(values):
                yy=a.bottom()-(v/mx)**.5*(a.height()-8)
                if x==0:line.moveTo(a.left(),yy)
                line.lineTo(a.left()+(x+.5)*a.width()/256,yy)
            line.lineTo(a.right(),yy)
            return line
        def fill(curve,color):
            region=QPainterPath(curve)
            region.lineTo(a.bottomRight())
            region.lineTo(a.bottomLeft())
            region.closeSubpath()
            p.fillPath(region,color)
        mono=QLinearGradient(a.left(),0,a.right(),0)
        mono.setColorAt(0,QColor('#807a6e'))
        mono.setColorAt(1,QColor('#f5f2ea'))
        if len(ids)==3:
            p.save()
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            for k,color in enumerate(('#aa433c','#397c47','#384b97')):
                fill(path(bins[k]),QColor(color))
            p.restore()
            fill(path(map(min,zip(*bins[:3]))),mono)
        else:
            k=ids[0]
            curve=path(bins[k])
            color=QColor(COLORS_SCOPE[k])
            color.setAlpha(195)
            fill(curve,color)
            p.strokePath(curve,QPen(QColor(COLORS_SCOPE[k]),1.25))
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.drawPath(frame)
        p.setFont(mono_font(12))
        for val in (0,64,128,192,255):
            x=max(0,min(w-32,round(val/255*a.width())-16))
            p.setPen(QColor(c.faint))
            align=Qt.AlignLeft if val==0 else Qt.AlignRight if val==255 else Qt.AlignCenter
            p.drawText(QRectF(x,a.bottom()+1,32,17),align|Qt.AlignVCenter,str(val))
        for k,title in enumerate((tr('暗部'),tr('高光'))):
            cnt,mask=self.edge(k)
            x=w-22 if k else 2
            p.setPen(QPen(QColor(255,255,255,28),1))
            p.setBrush(QColor('#141412'))
            p.drawRoundedRect(QRectF(x,2,20,18),3,3)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(triangle_color(mask)))
            p.drawPolygon(QPolygonF([QPointF(x+3,17),QPointF(x+10,5),QPointF(x+17,17)]))
            p.setPen(QColor(c.mute))
            p.drawText(QRectF(0,a.bottom()+19,w,20),(Qt.AlignRight if k else Qt.AlignLeft)|Qt.AlignVCenter,
                       title+'  '+percent(cnt,total))
        if self.level is not None:
            x=a.x()+(self.level+.5)*a.width()/256
            p.setPen(QPen(QColor(c.brass),1,Qt.DashLine))
            p.drawLine(QPointF(x,a.top()),QPointF(x,a.bottom()))
            y=getattr(self,"cursor_y",a.center().y())
            p.drawLine(QPointF(a.left(),y),QPointF(a.right(),y))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c.accent))
            p.drawEllipse(QPointF(x,a.top()+1),2.2,2.2)
            p.setPen(QColor(c.accent))
            p.drawText(QRectF(0,a.bottom()+19,w,20),Qt.AlignCenter,f'{self.level}')
        if self.pixel is not None:
            p.setPen(QPen(QColor(c.line_strong),1))
            p.setBrush(QColor(*self.pixel[:3]))
            p.drawRoundedRect(QRectF(0,self.height()-20,15,15),3,3)
        if self.pixel is None and self.level is None:
            p.setPen(QColor(c.mute))
            p.drawText(QRectF(0,self.height()-24,w,22),Qt.AlignLeft|Qt.AlignVCenter,tr('悬停照片取色  ·  悬停图表查看占比'))
        else:
            margin=20 if self.pixel is not None else 0
            width=(w-margin)/4
            for k,title in enumerate('RGBY'):
                val=str(self.pixel[k]) if self.pixel is not None else percent(bins[k][self.level],total)
                p.setPen(QColor((COLORS_TEXT_DARK if c.dark else COLORS_TEXT_LIGHT)[k]))
                p.drawText(QRectF(margin+k*width,self.height()-24,width,22),Qt.AlignCenter,title+' '+val)

    def mouseMoveEvent(self,e):
        pos=e.position()
        a=self.area()
        self.pixel=None
        self.level=None
        if a.contains(pos) and self.stats and self.stats['n']:
            self.cursor_y=pos.y()
            self.level=max(0,min(255,int((pos.x()-a.x())*256/a.width())))
            if pos.y()<21 and (pos.x()<23 or pos.x()>self.width()-23):
                k=int(pos.x()>self.width()/2)
                self.level=k*255
                text=(tr('暗部') if not k else tr('高光'))+tr(' · 色阶 {0}\n').format(self.level)
                text+='\n'.join(f"{title}   {percent(self.stats['bins'][j][self.level],self.stats['n'])}" for j,title in enumerate('RGBY'))
                QToolTip.showText(e.globalPosition().toPoint(),text,self)
            else:QToolTip.hideText()
        self.update()
    def leaveEvent(self,e):
        self.level=None
        self.update()
    def mouseDoubleClickEvent(self,e):self.enlarged.emit()

class Histogram(QWidget):
    def __init__(self,large=False):
        super().__init__()
        self.large=large
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(6)
        top=QHBoxLayout()
        top.setSpacing(3)
        name=QLabel(tr('直方图'),objectName='headline')
        top.addWidget(name)
        top.addStretch()
        self.group=QButtonGroup(self)
        self.plot=Plot()
        self.buttons={}
        for i,mode in enumerate(('RGB','亮度','R','G','B')):
            b=QPushButton(tr(mode));b.setProperty('channel',mode)
            b.setCursor(Qt.PointingHandCursor)
            b.setCheckable(True)
            b.setFixedSize((41,44,25,25,25)[i],24)
            b.setStyleSheet('QPushButton{padding:0;border:1px solid transparent;border-radius:1px;font-size:12px} QPushButton:checked{background:palette(highlight);color:palette(highlighted-text)}')
            self.group.addButton(b)
            self.buttons[mode]=b
            top.addWidget(b)
        self.buttons['RGB'].setChecked(True)
        self.group.buttonClicked.connect(lambda b:self.select(b.property('channel')))
        if not large:
            more=QPushButton('↗')
            more.setFixedSize(24,24)
            more.setStyleSheet('padding:0;border-radius:1px')
            more.setCursor(Qt.PointingHandCursor)
            more.setToolTip(tr('放大直方图'))
            more.clicked.connect(self.expand)
            self.plot.enlarged.connect(self.expand)
            top.addWidget(more)
        layout.addLayout(top)
        layout.addWidget(self.plot,1)
        if not large:self.setMaximumHeight(225)

    def select(self,mode):
        self.buttons[mode].setChecked(True)
        self.plot.mode=mode
        self.plot.update()
    def set_stats(self,stats):
        self.plot.stats=stats
        self.plot.level=self.plot.pixel=None
        self.plot.update()
    def sample(self,color):
        self.plot.pixel=color
        self.plot.update()
    def expand(self):
        if not self.plot.stats:return
        dlg=QDialog(self)
        dlg.setWindowTitle(tr('影调分析'))
        dlg.resize(886,464)
        layout=QVBoxLayout(dlg)
        layout.setContentsMargins(20,18,20,16)
        graph=Histogram(True)
        graph.set_stats(self.plot.stats)
        graph.select(self.plot.mode)
        layout.addWidget(graph,1)
        sw,sh=self.plot.stats['size']
        tip=QLabel(tr('解码预览 {0} × {1}   ·   纵轴为像素数的平方根   ·   暗部和高光分别统计色阶 0 和 255，RGB 模式下任一通道触及即计入。').format(sw, sh))
        tip.setWordWrap(True)
        tip.setObjectName('muted')
        layout.addWidget(tip)
        dlg.exec()
        self.select(graph.plot.mode)
        dlg.deleteLater()

"""Histogram statistics of the current decoded image; never kept in the catalog."""
from languages import tr
from typography import text_font
from PySide6.QtCore import Qt,Signal,QRectF,QPointF,QEvent
from PySide6.QtGui import (QImage,QPainter,QColor,QPen,QPolygonF,QPainterPath,
                           QLinearGradient,QFont)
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
        y=(r.astype(np.uint16)*77+g.astype(np.uint16)*150+b.astype(np.uint16)*29+128)>>8
        for k,v in enumerate((r,g,b,y)):
            counts[k]+=np.bincount(v.ravel(),minlength=256)
        for k,end in enumerate((0,255)):
            ends[k]+=int(np.count_nonzero((r==end)|(g==end)|(b==end)))
    return dict(bins=counts.tolist(),ends=ends,n=n,size=(w,h))

def percent(count,total):
    if not count:return '0%'
    if count*10000<total:return '<0.01%'
    return f'{100*count/total:.2f}%'

COLORS=('#ff6865','#62d990','#699efe','#dddddf')
def triangle_color(mask):
    return ('#55575c','#ff493e','#4bd574','#ffdc4e','#538fff','#e16deb','#45d5d5','#eeeeee')[mask]

class Plot(QWidget):
    enlarged=Signal()
    def __init__(self):
        super().__init__()
        self.stats=None
        from studio import current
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
        p.fillRect(a,QColor('#333539'))
        p.setPen(QPen(QColor('#484a4e'),.8))
        for frac in (.25,.5,.75):
            x=a.x()+frac*a.width()
            p.drawLine(QPointF(x,a.top()),QPointF(x,a.bottom()))
        if not self.stats or not self.stats['n']:
            p.setPen(QColor('#c6c8ca'))
            p.drawText(a,Qt.AlignCenter,tr('暂无影调数据') if self.stats else tr('正在读取影调…'))
            return
        bins=self.stats['bins']
        total=self.stats['n']
        ids=self.active()
        # Keep all channels on a shared square-root scale; preserve exact counts.
        mx=max(max(bins[c]) for c in ids)
        def path(values):
            line=QPainterPath()
            line.moveTo(a.left(),a.bottom())
            for x,v in enumerate(values):
                yy=a.bottom()-(v/mx)**.5*(a.height()-8)
                if x==0:line.lineTo(a.left(),yy)
                line.lineTo(a.left()+(x+.5)*a.width()/256,yy)
            line.lineTo(a.right(),yy)
            line.lineTo(a.right(),a.bottom())
            line.closeSubpath()
            return line
        mono=QLinearGradient(a.left(),0,a.right(),0)
        mono.setColorAt(0,QColor('#85878a'))
        mono.setColorAt(1,QColor('#f2f2f3'))
        if len(ids)==3:
            p.save()
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            for k,color in enumerate(('#cc1010','#0fb01a','#0730c6')):
                p.fillPath(path(bins[k]),QColor(color))
            p.restore()
            p.fillPath(path(map(min,zip(*bins[:3]))),mono)
        else:
            k=ids[0]
            p.fillPath(path(bins[k]),mono if k==3 else QColor(COLORS[k]))
        p.setPen(QPen(QColor('#090a0b'),1.2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(a)
        p.setFont(text_font(12))
        for val in (0,64,128,192,255):
            x=max(0,min(w-32,round(val/255*a.width())-16))
            p.setPen(QColor('#babfc6' if getattr(self,'dark',False) else '#62655d'))
            align=Qt.AlignLeft if val==0 else Qt.AlignRight if val==255 else Qt.AlignCenter
            p.drawText(QRectF(x,a.bottom()+1,32,17),align|Qt.AlignVCenter,str(val))
        for k,title in enumerate((tr('暗部'),tr('高光'))):
            cnt,mask=self.edge(k)
            x=w-22 if k else 2
            p.setPen(QPen(QColor('#070809'),1))
            p.setBrush(QColor('#181a1d'))
            p.drawRect(QRectF(x,2,20,18))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(triangle_color(mask)))
            p.drawPolygon(QPolygonF([QPointF(x+3,17),QPointF(x+10,5),QPointF(x+17,17)]))
            p.setPen(QColor('#babfc6' if getattr(self,'dark',False) else '#55574f'))
            p.drawText(QRectF(0,a.bottom()+19,w,20),(Qt.AlignRight if k else Qt.AlignLeft)|Qt.AlignVCenter,
                       title+'  '+percent(cnt,total))
        if self.level is not None:
            x=a.x()+(self.level+.5)*a.width()/256
            p.setPen(QPen(QColor('#fafafa'),1,Qt.DashLine))
            p.drawLine(QPointF(x,a.top()),QPointF(x,a.bottom()))
            p.setPen(QColor('#babfc6' if getattr(self,'dark',False) else '#ab4028'))
            p.drawText(QRectF(0,a.bottom()+19,w,20),Qt.AlignCenter,f'{self.level}')
        if self.pixel is not None:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(*self.pixel[:3]))
            p.drawRoundedRect(QRectF(0,self.height()-20,15,15),3,3)
        if self.pixel is None and self.level is None:
            p.setPen(QColor('#babfc6' if getattr(self,'dark',False) else '#55574f'))
            p.drawText(QRectF(0,self.height()-24,w,22),Qt.AlignLeft|Qt.AlignVCenter,tr('悬停照片取色  ·  悬停图表查看占比'))
        else:
            margin=20 if self.pixel is not None else 0
            width=(w-margin)/4
            for k,title in enumerate('RGBY'):
                val=str(self.pixel[k]) if self.pixel is not None else percent(bins[k][self.level],total)
                p.setPen(QColor(COLORS[k]))
                p.drawText(QRectF(margin+k*width,self.height()-24,width,22),Qt.AlignCenter,title+' '+val)

    def mouseMoveEvent(self,e):
        pos=e.position()
        a=self.area()
        self.pixel=None
        self.level=None
        if a.contains(pos) and self.stats and self.stats['n']:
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
        name=QLabel(tr('直方图'))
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
            b.setStyleSheet('QPushButton{padding:0;border:none;border-radius:3px;font-size:13px}')
            self.group.addButton(b)
            self.buttons[mode]=b
            top.addWidget(b)
        self.buttons['RGB'].setChecked(True)
        self.group.buttonClicked.connect(lambda b:self.select(b.property('channel')))
        if not large:
            more=QPushButton('↗')
            more.setFixedSize(24,24)
            more.setStyleSheet('padding:0;border-radius:4px')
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

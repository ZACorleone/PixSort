"""Personal ratings in half-star units, independent of analysis and selection."""
from languages import tr
from typography import mono_font
from functools import lru_cache
import hashlib, math, os, json
from PySide6.QtCore import Qt,QPointF,QRectF,QRect,Signal
from PySide6.QtGui import QPainter,QPainterPath,QPen,QColor
from PySide6.QtWidgets import QWidget

TIP='我的评分  ·  左半颗加半星，右半颗给整星，× 清除评分'

@lru_cache(maxsize=8192)
def _hash_key(path,file_hash):
    ident=os.path.normcase(path)+'\0'+file_hash
    return hashlib.sha256(ident.encode('utf8')).hexdigest()

class Ratings:
    def __init__(self, folder):
        self.file=folder/'ratings.json'
        self.values={}
        self.damaged=False
        try:
            values=json.loads(self.file.read_text(encoding='utf8'))
            if not isinstance(values,dict) or any(type(v) is not int or not 0<=v<=10 for v in values.values()):
                raise ValueError('Invalid ratings')
            self.values=values
        except FileNotFoundError:
            pass
        except (OSError,ValueError):
            self.damaged=True

    @staticmethod
    def key(item):
        # Different copies can be rated separately. Replaced files start unrated.
        return _hash_key(item['path'],item['hash'])

    def get(self,item):
        if not self.values:return 0
        return self.values.get(self.key(item),0)

    def set(self,item,value):
        if self.damaged:
            raise OSError(tr('星级暂时只读，请从备份恢复评分文件后重新启动。'))
        if type(value) is not int or not 0<=value<=10:
            raise ValueError(tr('星级超出范围'))
        key=self.key(item)
        old=self.values.get(key,0)
        if value==old:return
        if value:self.values[key]=value
        else:self.values.pop(key,None)
        tmp=self.file.with_suffix('.tmp')
        try:
            with tmp.open('w',encoding='utf8') as f:
                json.dump(self.values,f,separators=(',',':'))
            tmp.replace(self.file)
        except OSError:
            if old:self.values[key]=old
            else:self.values.pop(key,None)
            raise

def card_area(rect):
    return QRect(rect.left()+15,rect.bottom()-37,rect.width()-30,28)

def hit(rect,pos,cell):
    if not rect.contains(pos):return None
    dx=pos.x()-rect.left()
    if dx<5*cell:return 1+2*dx//cell
    if dx>=rect.width()-24:return 0
    return None

def star_path():
    path=QPainterPath()
    for j in range(10):
        angle=math.pi*j/5-math.pi/2
        radius=1 if j%2==0 else .415
        point=QPointF(radius*math.cos(angle),radius*math.sin(angle))
        if j:path.lineTo(point)
        else:path.moveTo(point)
    path.closeSubpath()
    return path

STAR=star_path()

def draw(p,rect,cell,value,hover=None,accent=None):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    from studio import current
    c=current()
    star_color=QColor(c.accent if hover is not None and hover>0 else c.star)
    shown=value if hover is None or hover==0 else hover
    for j in range(5):
        p.save()
        p.translate(rect.left()+(j+.5)*cell,rect.top()+rect.height()/2+.5)
        p.scale(min(cell*.37,10),min(cell*.37,10))
        p.fillPath(STAR,QColor(c.star_empty))
        if shown>2*j:
            if shown==2*j+1:p.setClipRect(QRectF(-1.1,-1.1,1.1,2.2),Qt.IntersectClip)
            p.fillPath(STAR,star_color)
        p.restore()
    p.setFont(mono_font(12))
    p.setPen(star_color if shown else QColor(c.faint))
    p.drawText(rect.adjusted(cell*5+6,0,-22,0),Qt.AlignLeft|Qt.AlignVCenter,
               f'{shown/2:.1f}' if shown else tr('未评'))
    if value:
        x,y=rect.right()-11,rect.center().y()
        if hover==0:
            halo=QColor(c.danger)
            halo.setAlpha(38)
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(x,y),8.5,8.5)
        p.setPen(QPen(QColor(c.danger if hover==0 else c.faint),1.5,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(QPointF(x-3.5,y-3.5),QPointF(x+3.5,y+3.5))
        p.drawLine(QPointF(x-3.5,y+3.5),QPointF(x+3.5,y-3.5))
    p.restore()

class StarBar(QWidget):
    changed=Signal(int)
    def __init__(self,cell=32,accent=None):
        super().__init__()
        self.cell=cell;self.accent=accent
        self.setFixedHeight(36)
        self.setMouseTracking(True)
        self.setToolTip(tr(TIP))
        self.setAccessibleName(tr('我的评分，满分五星'))
        self.value=0
        self.hover=None
    def setValue(self,value):
        self.value=value
        self.hover=None
        self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        draw(p,self.rect(),self.cell,self.value,self.hover,self.accent)
        p.end()
    def mouseMoveEvent(self,e):
        self.hover=hit(self.rect(),e.position().toPoint(),self.cell)
        self.setCursor(Qt.PointingHandCursor if self.hover is not None else Qt.ArrowCursor)
        self.update()
    def leaveEvent(self,e):
        self.hover=None
        self.update()
    def mousePressEvent(self,e):
        value=hit(self.rect(),e.position().toPoint(),self.cell)
        if e.button()==Qt.LeftButton and value is not None:
            self.changed.emit(value)
        else:super().mousePressEvent(e)

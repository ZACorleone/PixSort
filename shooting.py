"""Read-only capture data for the current photo."""
from languages import tr
import io,math
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame,QLabel,QGridLayout,QSizePolicy

def text(v):
    if isinstance(v,bytes):v=v.decode('utf-8','replace')
    return ' '.join(v.replace('\0',' ').split())[:256] if isinstance(v,str) else ''

def number(v):
    try:
        if isinstance(v,(tuple,list)):
            v=float(v[0])/float(v[1]) if len(v)==2 else v[0]
        v=float(v)
        return v if math.isfinite(v) and v>0 else 0
    except (TypeError,ValueError,IndexError,ZeroDivisionError,OverflowError):return 0

def model(make,name):
    make,name=text(make),text(name)
    if make and not name.casefold().startswith(make.casefold()):return (make+' '+name).strip()
    return name

def shutter(t):
    if not t:return ''
    if t<1 and abs(round(1/t)*t-1)<.005:return f'1/{round(1/t)} s'
    return f'{t:.5g} s'

def describe(tags):
    lens=model(tags.get(42035),tags.get(42036)) if text(tags.get(42036)) else ''
    spec=tags.get(42034)
    if not lens and isinstance(spec,(list,tuple)) and len(spec)==4:
        lo,hi,a,b=map(number,spec)
        if lo and hi:
            lens=(f'{lo:g}' if lo==hi else f'{lo:g}–{hi:g}')+' mm'
            if a and b:lens+=f' f/{a:g}'+(f'–{b:g}' if a!=b else '')
    focal=number(tags.get(37386))
    iso=next((number(tags.get(x)) for x in (34855,34867,34866,34865)
              if number(tags.get(x)) not in (0,65535)),0)
    f=number(tags.get(33437))
    t=number(tags.get(33434))
    try:
        if not f and 37378 in tags:f=round(2**(float(tags[37378])/2),1)
        if not t and 37377 in tags:t=2**(-float(tags[37377]))
    except (OverflowError,TypeError,ValueError,ZeroDivisionError):pass
    return (model(tags.get(271),tags.get(272)),lens,
            f'{focal:g} mm' if focal else '',f'{iso:g}' if iso else '',
            f'f/{f:g}' if f else '',shutter(number(t)))

def read_tags(path,brief=False):
    from PIL import Image
    from engine import RAW,enable_heif
    ext=Path(path).suffix.lower()[1:]
    tags={}
    def merge(ex):
        for section in (ex,ex.get_ifd(34665)):
            for k in (271,272,36867,36868,42035,42036,42034,37386,34855,34867,34866,34865,33437,33434,37378,37377):
                if k in section and not tags.get(k):tags[k]=section[k]
    try:
        if ext in ('heif','heic'):enable_heif()
        with open(path,'rb') as f:
            magic=f.read(4)
            f.seek(0)
            if magic in (b'II*\0',b'MM\0*'):
                ex=Image.Exif()
                ex.load_from_fp(f)
                merge(ex)
            else:
                with Image.open(f) as img:merge(img.getexif())
    except Exception:pass
    if brief and tags.get(271) and tags.get(36867):return tags
    if ext in RAW and (brief or not all(describe(tags))):
        import rawpy
        try:
            with rawpy.RawPy() as r:
                r.open_file(str(path))
                lens=r.lens
                if not text(tags.get(42036)) and lens.model:
                    tags[42036]=lens.model
                    tags[42035]=lens.make
                other=r.other
                for key,val in ((33434,other.shutter_speed),(33437,other.aperture),
                                (34855,other.iso_speed),(37386,other.focal_length)):
                    if not number(tags.get(key)) and number(val):tags[key]=val
                if brief or not all(describe(tags)):
                    thumb=r.extract_thumb()
                    if isinstance(thumb.data,bytes):
                        with Image.open(io.BytesIO(thumb.data)) as img:merge(img.getexif())
        except Exception:pass
    return tags

def extract(path):
    return describe(read_tags(path))

def capture(path):
    from datetime import datetime
    tags=read_tags(path,brief=True)
    make=text(tags.get(271))
    camera=text(tags.get(272))
    stamp=text(tags.get(36867)) or text(tags.get(36868))
    try:
        dt=datetime.strptime(stamp[:19],'%Y:%m:%d %H:%M:%S')
        taken=int((dt-datetime(1970,1,1)).total_seconds())
    except ValueError:taken=0
    return make,model(make,camera).casefold() if camera else '',taken

class CaptureInfo(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName('capture')
        layout=QGridLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setHorizontalSpacing(10)
        layout.setVerticalSpacing(4)
        layout.setColumnStretch(1,1)
        layout.setColumnStretch(3,1)
        title=QLabel(tr('拍摄参数'));title.setObjectName('caption')
        layout.addWidget(title,0,0,1,2)
        self.state=QLabel('EXIF')
        self.state.setProperty('mono',True)
        self.state.setObjectName('field')
        layout.addWidget(self.state,0,2,1,2,Qt.AlignRight)
        self.fields=[]
        for k,name in enumerate((tr('相机'),tr('镜头'),tr('焦距'),'ISO',tr('光圈'),tr('快门'))):
            row,col=[(1,0),(2,0),(3,0),(3,2),(4,0),(4,2)][k]
            key=QLabel(name);key.setObjectName('field')
            layout.addWidget(key,row,col)
            val=QLabel()
            val.setProperty('mono',True)
            val.setTextFormat(Qt.PlainText)
            val.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
            layout.addWidget(val,row,col+1,1,3 if k<2 else 1)
            self.fields.append(val)
        self.display(None)

    def display(self,values):
        self.values=values or ('',)*6
        self.state.setText(tr('读取中…') if values is None else 'EXIF' if any(values) else tr('未记录'))
        self.refresh()

    def refresh(self):
        for val,label in zip(self.values,self.fields):
            label.setText(label.fontMetrics().elidedText(val or '—',Qt.ElideRight,max(1,label.width())))
            label.setToolTip(val.replace('<','＜'))
    def resizeEvent(self,e):
        super().resizeEvent(e)
        self.refresh()
    def showEvent(self,e):
        super().showEvent(e)
        self.refresh()

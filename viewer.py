"""One image at a time. Decode off the GUI thread; no preview files."""
from languages import tr
from pathlib import Path
from PySide6.QtCore import QBuffer,QIODevice,Qt, QThread, Signal, QSize, QPointF, QTimer, QRectF, QEvent
from PySide6.QtGui import QTransform,QImage, QImageReader, QColorSpace, QPainter, QColor, QPixmapCache
from PySide6.QtWidgets import QWidget, QSizePolicy
import engine as E
from tones import measure

def fit_size(size, bounds):
    if size.width()<=bounds.width() and size.height()<=bounds.height():return size
    return size.scaled(bounds,Qt.KeepAspectRatio)

def pil_image(im):
    w,h=im.size
    try:raw=im.tobytes()
    finally:im.close()
    img=QImage(raw,w,h,w*3,QImage.Format_RGB888).copy()
    del raw
    return img

def embedded_preview(path,bounds,native):
    # A failed unpack leaves LibRaw unusable. Reopen for the camera's JPEG.
    import rawpy
    with rawpy.RawPy() as raw:
        raw.open_file(path)
        flip=raw.sizes.flip
        data=raw.extract_thumb().data
    if not isinstance(data,bytes):raise ValueError(tr('内嵌预览不是 JPEG'))
    buffer=QBuffer()
    buffer.setData(data)
    del data
    if not buffer.open(QIODevice.ReadOnly):raise ValueError(tr('内嵌预览读取失败'))
    reader=QImageReader(buffer)
    reader.setAutoTransform(True)
    source=reader.size()
    if not source.isValid():raise ValueError(tr('内嵌预览没有有效尺寸'))
    transform=reader.transformation().value
    # Use camera rotation only for images without an EXIF orientation tag.
    angle=0
    if not transform and flip in (3,5,6):
        import io
        from PIL import Image
        with io.BytesIO(memoryview(buffer.data())) as stream, Image.open(stream) as probe:
            if not probe.getexif().get(274):angle={3:180,5:-90,6:90}[flip]
    rotated=bool(transform&4) or abs(angle)==90
    if rotated:source.transpose()
    if not native:
        size=fit_size(source,bounds*1.5)
        if rotated:size.transpose()
        reader.setScaledSize(size)
    try:img=reader.read()
    finally:
        buffer.close()
        buffer.setData(b'')
    if img.isNull():raise ValueError(reader.errorString())
    if angle:img=img.transformed(QTransform().rotate(angle))
    if img.colorSpace().isValid() and img.colorSpace()!=QColorSpace(QColorSpace.SRgb):
        img.convertToColorSpace(QColorSpace(QColorSpace.SRgb))
    return img,source

def decode(path,bounds,native,notify=None):
    ext=Path(path).suffix.lower()[1:]
    backing=None
    mode=tr('原片')
    if ext in E.RAW:
        import rawpy
        try:
            with rawpy.RawPy() as raw:
                raw.open_file(path)
                s=raw.sizes
                source=QSize(s.width,s.height)
                if s.flip in (5,6):source.transpose()
                target=fit_size(source,bounds)
                half=(not native and target.width()*2<=source.width() and target.height()*2<=source.height())
                raw.unpack()
                backing=raw.postprocess(use_camera_wb=True,half_size=half,output_bps=8)
            h,w,_=backing.shape
            img=QImage(backing.data,w,h,backing.strides[0],QImage.Format_RGB888)
            mode=tr('RAW 解码')
            if not half:source=img.size()
        except Exception:
            backing=None
            try:
                img,source=embedded_preview(path,bounds,native)
                mode=tr('RAW 内嵌预览')
            except Exception:
                with E.read(path,4096) as im:img=pil_image(im)
                source=img.size()
                mode=tr('RAW 备用预览')
    else:
        reader=QImageReader(path)
        reader.setAutoTransform(True)
        source=reader.size()
        rotated=bool(reader.transformation().value & 4)
        if rotated:source.transpose()
        if not native and source.isValid() and ext in ('jpg','jpeg','jpe','jfif'):
            target=fit_size(source,bounds*1.5)
            if rotated:target.transpose()
            reader.setScaledSize(target)
        img=reader.read()
        if img.isNull():
            with E.read(path,10**6 if native else max(bounds.width(),bounds.height())*2) as im:
                img=pil_image(im)
            if not source.isValid():source=img.size()
        if img.colorSpace().isValid() and img.colorSpace()!=QColorSpace(QColorSpace.SRgb):
            img.convertToColorSpace(QColorSpace(QColorSpace.SRgb))
        if native or not source.isValid():source=img.size()
    if img.isNull():raise ValueError(tr('无法解码'))
    if notify is not None:
        try:notify(measure(img))
        except (MemoryError,ValueError,BufferError):notify({'n':0})
    if not native:
        out=fit_size(img.size(),bounds)
        if out!=img.size():
            img=img.scaled(out,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
            backing=None
    return img,backing,source,mode

import threading

class Decode(QThread):
    gate=threading.Lock()  # Bound temporary decoder buffers in two-photo view.
    metadata=Signal(str,object)
    def run(self):
        self.result=None
        self.stats=None
        if self.fetch_info:
            try:
                from shooting import extract
                info=extract(self.request[0])
            except Exception:
                info=('',)*6
            self.metadata.emit(self.request[0],info)
        try:
            with self.gate:self.result=decode(*self.request,notify=self.got_stats)
        except Exception as exc:self.error=str(exc)

    def got_stats(self,stats):
        self.stats=stats

class Viewer(QWidget):
    histogram=Signal(object)
    capture=Signal(object)
    probe=Signal(object)
    status=Signal(str)
    scaleChanged=Signal(float)
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        self.setMinimumSize(160,160)
        self.setMouseTracking(True)
        self.native=False  # Manual zoom uses a single full resolution frame.
        self.ratio=1.0
        self.source=QSize()
        self.center=QPointF(.5,.5)
        self.drag=None
        self.path=None
        self.frame=None
        self.preview=QImage()
        self.decoder=Decode(self)
        self.decoder.finished.connect(self.ready)
        self.decoder.metadata.connect(self.got_info)
        self.have_info=False
        self.busy=False
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.load)
        self.setToolTip(tr('滚轮以指针为中心缩放 · Ctrl + 滚轮微调 · 双击切换适屏与 100%'))
        self.setCursor(Qt.PointingHandCursor)
    def bounds(self):
        d=self.devicePixelRatioF()
        return QSize(round(self.width()*d),round(self.height()*d))
    def request(self):
        return (self.path,QSize() if self.native else self.bounds(),self.native)
    def got_info(self,path,info):
        if path==self.path:
            self.have_info=True
            self.capture.emit(info)
    def open(self,item):
        self.have_info=False
        self.capture.emit(None)
        self.histogram.emit(None)
        self.path=item['path']
        self.source=QSize()
        self.scaleChanged.emit(self.ratio if self.native else 0.)
        self.frame=None
        self.drag=None
        thumb=QPixmapCache.find(item['hash'])
        self.preview=thumb.toImage() if thumb is not None else QImage()
        self.status.emit(tr('正在读取原片…'))
        self.timer.start(35)
        self.update()
    def load(self):
        if self.busy or not self.path:return
        self.frame=None
        self.busy=True
        self.decoder.request=self.request()
        self.decoder.fetch_info=not self.have_info
        self.decoder.start()
    def ready(self):
        if not self.busy:return
        self.decoder.wait()
        self.busy=False
        result,self.decoder.result=self.decoder.result,None
        if not self.path:return
        if self.decoder.request!=self.request():
            self.timer.start(0)
            return
        if result is None:
            self.histogram.emit({'n':0})
            self.status.emit(tr('原片无法读取 · ')+(tr('仅显示缩略图') if not self.preview.isNull() else tr('请检查源文件')))
            self.setToolTip(self.decoder.error)
        else:
            self.histogram.emit(self.decoder.stats)
            self.frame=result
            self.preview=QImage()
            _,_,size,mode=result
            self.source=size
            self.scaleChanged.emit(self.scale())
            self.status.emit(f'{mode}  ·  {size.width()} × {size.height()}')
        self.update()
    def clear(self):
        self.timer.stop()
        self.path=None
        self.source=QSize()
        self.frame=None
        self.preview=QImage()
        if self.busy:
            self.decoder.wait()
            self.decoder.result=None
            self.busy=False
    def scale(self):
        if self.native:return self.ratio
        if not self.source.isValid():return 0.
        b=self.bounds()
        return min(1.,b.width()/self.source.width(),b.height()/self.source.height())
    def change(self,native,pos=None):
        if native:
            self.zoom_to(1.,pos)
            return
        if not self.native:return
        self.native=False
        self.center=QPointF(.5,.5)
        self.drag=None
        if self.frame:
            img=self.frame[0]
            self.preview=img.scaled(fit_size(img.size(),self.bounds()),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
            if img.size()==self.preview.size() and self.frame[1] is not None:
                self.preview=self.preview.copy()
            self.frame=None
        self.setCursor(Qt.PointingHandCursor)
        self.scaleChanged.emit(self.scale())
        self.status.emit(tr('正在适配窗口…'))
        self.timer.start(0)
        self.update()
    def zoom_to(self,ratio,pos=None):
        ratio=max(.01,min(8.,ratio))
        if self.native and abs(ratio-self.ratio)<1e-9:return
        b=self.bounds()
        mid=QPointF(b.width()/2,b.height()/2)
        anchor=mid if pos is None else pos*self.devicePixelRatioF()
        img=self.frame[0] if self.frame else self.preview
        if self.source.isValid() and not img.isNull():
            r=self.target(img)
            def axis(a,m,start,span,pixels):
                if not start<=a<=start+span:a=m
                rel=(a-start)/max(1,span)
                size=max(1,round(pixels*ratio))
                if size<=2*m:return .5
                edge=m/size
                return max(edge,min(1-edge,rel+(m-a)/size))
            self.center=QPointF(axis(anchor.x(),mid.x(),r.x(),r.width(),self.source.width()),
                                axis(anchor.y(),mid.y(),r.y(),r.height(),self.source.height()))
        self.probe.emit(None)
        self.drag=None
        self.ratio=ratio
        if not self.native:
            # Keep a small proxy during the first full decode. Further zoom
            # adjustments only change the viewport, even while decoding.
            if self.frame:
                self.preview=self.frame[0]
                self.frame=None
            self.native=True
            self.status.emit(tr('正在解码原始像素…'))
            self.timer.start(0)
        self.setCursor(Qt.OpenHandCursor)
        self.scaleChanged.emit(ratio)
        self.update()
    def adjust(self,points,pos=None):
        if self.scale():self.zoom_to(round(self.scale()*1000+points*10)/1000,pos)
    def target(self,img):
        b=self.bounds()
        if self.native and self.source.isValid():
            def offset(v,n,c):
                if v>=n:return round((v-n)/2)
                return round(max(v-n,min(0,v/2-c*n)))
            w=max(1,round(self.source.width()*self.ratio))
            h=max(1,round(self.source.height()*self.ratio))
            return QRectF(offset(b.width(),w,self.center.x()),offset(b.height(),h,self.center.y()),w,h)
        sz=fit_size(img.size(),b)
        return QRectF(round((b.width()-sz.width())/2),round((b.height()-sz.height())/2),sz.width(),sz.height())
    def paintEvent(self,e):
        p=QPainter(self)
        p.fillRect(self.rect(),QColor(getattr(self,'backdrop','#ecebe4')))
        img=self.frame[0] if self.frame else self.preview
        if not img.isNull():
            d=self.devicePixelRatioF()
            p.scale(1/d,1/d)
            target=self.target(img)
            view=target.intersected(QRectF(0,0,self.bounds().width(),self.bounds().height()))
            if not view.isEmpty():
                sx=img.width()/target.width()
                sy=img.height()/target.height()
                crop=QRectF((view.x()-target.x())*sx,(view.y()-target.y())*sy,view.width()*sx,view.height()*sy)
                p.setRenderHint(QPainter.SmoothPixmapTransform,sx!=1 or sy!=1)
                # Only resample the visible region. Never allocate an 800% bitmap.
                p.drawImage(view,img,crop)
        else:
            p.setPen(QColor('#c1c2c3' if getattr(self,'dark',False) else '#64665e'))
            p.drawText(self.rect(),Qt.AlignCenter,tr('正在读取…') if self.busy or self.timer.isActive() else tr('暂无预览'))
        p.end()
    def resizeEvent(self,e):
        super().resizeEvent(e)
        if self.path and not self.native:self.timer.start(100 if self.frame else 25)
    def event(self,e):
        if e.type()==QEvent.DevicePixelRatioChange and getattr(self,'path',None) and not self.native:
            self.timer.start(60)
        return super().event(e)
    def mouseDoubleClickEvent(self,e):
        if e.button()==Qt.LeftButton:self.change(not self.native,e.position())
    def wheelEvent(self,e):
        delta=e.angleDelta().y() or e.pixelDelta().y()*3
        if delta and self.scale():
            steps=max(-40,min(40,delta/120))
            if e.modifiers() & Qt.ControlModifier:
                self.zoom_to(self.scale()+steps*.01,e.position())
            else:
                self.zoom_to(self.scale()*1.1**steps,e.position())
        e.accept()
    def mousePressEvent(self,e):
        if self.native and self.source.isValid() and e.button()==Qt.LeftButton:
            self.drag=(e.position(),self.target(self.frame[0] if self.frame else self.preview).topLeft())
            self.setCursor(Qt.ClosedHandCursor)
    def leaveEvent(self,e):
        self.probe.emit(None)
        super().leaveEvent(e)
    def mouseMoveEvent(self,e):
        if self.drag and self.source.isValid():
            pt,origin=self.drag
            offset=origin+(e.position()-pt)*self.devicePixelRatioF()
            img=self.target(self.frame[0] if self.frame else self.preview);b=self.bounds()
            self.center=QPointF((b.width()/2-offset.x())/img.width(),(b.height()/2-offset.y())/img.height())
            self.update()
        color=None
        if self.frame:
            img=self.frame[0]
            r=self.target(img)
            pt=e.position()*self.devicePixelRatioF()
            if r.contains(pt):
                x=min(img.width()-1,int((pt.x()-r.x())*img.width()/r.width()))
                y=min(img.height()-1,int((pt.y()-r.y())*img.height()/r.height()))
                red,green,blue,alpha=img.pixelColor(x,y).getRgb()
                if alpha:color=(red,green,blue,(77*red+150*green+29*blue+128)>>8)
        self.probe.emit(color)
    def mouseReleaseEvent(self,e):
        self.drag=None
        if self.native:self.setCursor(Qt.OpenHandCursor)

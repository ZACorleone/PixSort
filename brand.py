"""PixSort desktop icon and resolution-independent window header."""
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QIcon, QPainter, QPixmap, QColor, QPainterPath, QFont, QFontMetricsF
from PySide6.QtWidgets import QWidget

SIZES=(16,20,24,32,40,48,64,96,128,256)
ART=Path(__file__).with_name('pixsort.png')
EMBLEM=QRectF(518,270,320,320)


def symbol(size):
    pm=QPixmap(size,size)
    pm.fill(Qt.transparent)
    with QPainter(pm) as p:
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        bounds=QRectF(pm.rect())
        clip=QPainterPath()
        clip.addRoundedRect(bounds,size*.21,size*.21)
        p.setClipPath(clip)
        p.fillRect(bounds,Qt.white)
        p.drawPixmap(pm.rect(),QPixmap(str(ART)).copy(EMBLEM.toRect()).scaled(size,size,Qt.IgnoreAspectRatio,Qt.SmoothTransformation))
    return pm


def window_icon():
    icon=QIcon()
    for size in SIZES:
        icon.addPixmap(symbol(size))
    return icon



def paint_emblem(p, dark):
    """The same two frames, peaks and six shutter blades in artwork coordinates."""
    p.save()
    p.setPen(Qt.NoPen)
    ink=QColor('#302d29')
    paper=QColor('#ffffff' if dark else '#f7f7f4')
    if dark:
        p.setBrush(paper)
        p.drawRoundedRect(QRectF(0,0,40,40),5.5,5.5)
    p.scale(40/320,40/320)
    p.translate(-518,-270)
    p.setBrush(ink)
    back=QPainterPath(QPointF(563,536))
    back.lineTo(527,353)
    back.quadTo(524,336,541,332)
    back.lineTo(734,281)
    back.quadTo(751,277,755,294)
    back.lineTo(765,337)
    back.lineTo(605,515)
    back.closeSubpath()
    p.drawPath(back)
    p.save()
    p.translate(600,309)
    p.rotate(8.6)
    p.drawRoundedRect(QRectF(0,0,234,240),16,16)
    p.setBrush(paper)
    p.drawRoundedRect(QRectF(10,10,214,219),9,9)
    p.restore()
    peaks=QPainterPath(QPointF(572,539))
    peaks.lineTo(629,493)
    peaks.quadTo(634,489,639,494)
    peaks.lineTo(670,526)
    peaks.lineTo(689,512)
    peaks.quadTo(693,509,698,513)
    peaks.lineTo(756,567)
    peaks.closeSubpath()
    p.fillPath(peaks,ink)
    p.translate(714,430)
    blade=QPainterPath(QPointF(1,-70))
    blade.cubicTo(25,-70,46,-58,58,-37)
    blade.lineTo(36,-3)
    blade.closeSubpath()
    for n in range(6):
        p.fillPath(blade,ink if n else QColor('#bb2c1b'))
        p.rotate(60)
    p.restore()


class Mark(QWidget):
    dark=False
    def __init__(self):
        super().__init__()
        self.setFixedSize(102,40)
        self.setAccessibleName('择影 PixSort')

    def paintEvent(self,event):
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            paint_emblem(p,self.dark)
            # Align to the device grid even when the window changes monitors.
            device=p.deviceTransform()
            scale=device.m11()
            def snap(x,y):
                return QPointF((round(device.dx()+x*scale)-device.dx())/scale,
                               (round(device.dy()+y*scale)-device.dy())/scale)
            p.fillRect(QRectF(snap(47,9),snap(48.3,31)),
                       QColor('#ee6047' if self.dark else '#aa2e1e'))
            p.setPen(QColor('#f7f7f4' if self.dark else '#302d29'))
            for text,family,size,weight,spacing,center in (
                ('择影','Microsoft YaHei UI',21,QFont.Normal,1,12.5),
                ('PixSort','Segoe UI',11,QFont.DemiBold,0.95,32)):
                font=QFont(family)
                font.setPixelSize(size)
                font.setWeight(weight)
                font.setLetterSpacing(QFont.AbsoluteSpacing,spacing)
                font.setHintingPreference(QFont.PreferFullHinting)
                p.setFont(font)
                ink=QFontMetricsF(font,p.device()).tightBoundingRect(text)
                p.drawText(snap(78-ink.center().x(),center-ink.center().y()),text)

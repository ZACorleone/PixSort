"""PixSort desktop icon and resolution-independent window header."""
from math import ceil
from pathlib import Path
from typography import mono_font, serif_font
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPen, QIcon, QPainter, QPixmap, QColor, QPainterPath, QFont, QFontMetricsF
from PySide6.QtWidgets import QWidget

SIZES=(16,20,24,32,40,48,64,96,128,256)
ART=Path(__file__).with_name('pixsort.png')
EMBLEM=QRectF(518,270,320,320)


def _emblem():
    return QPixmap(str(ART)).copy(EMBLEM.toRect())


def symbol(size):
    return _symbol(_emblem(),size)


def _symbol(emblem,size):
    pm=QPixmap(size,size)
    pm.fill(Qt.transparent)
    with QPainter(pm) as p:
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        bounds=QRectF(pm.rect())
        clip=QPainterPath()
        clip.addRoundedRect(bounds,size*.21,size*.21)
        p.setClipPath(clip)
        p.fillRect(bounds,Qt.white)
        p.drawPixmap(pm.rect(),emblem.scaled(size,size,Qt.IgnoreAspectRatio,Qt.SmoothTransformation))
    return pm


def window_icon():
    emblem=_emblem()
    icon=QIcon()
    for size in SIZES:
        icon.addPixmap(_symbol(emblem,size))
    return icon


class Mark(QWidget):
    title='PixSort · 择影'
    subtitle='CURATION ROOM'

    def __init__(self,colors):
        super().__init__()
        self.colors=colors
        self.setAccessibleName('择影 PixSort')
        self.title_font=serif_font(19)
        self.title_font.setLetterSpacing(QFont.AbsoluteSpacing,.4)
        self.sub_font=mono_font(9)
        self.sub_font.setLetterSpacing(QFont.AbsoluteSpacing,1.5)
        self.title_end=23+QFontMetricsF(self.title_font,self).horizontalAdvance(self.title)
        self.full_width=self.title_end+11+QFontMetricsF(self.sub_font,self).horizontalAdvance(self.subtitle)
        self.set_compact(True)

    def set_compact(self,compact):
        self.compact=compact
        self.setFixedSize(ceil(self.title_end if compact else self.full_width)+1,40)

    def paintEvent(self,event):
        c=self.colors
        mid=self.height()/2
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            p.save()
            p.translate(7,mid)
            p.rotate(45)
            p.setPen(QPen(QColor(c.brass),1.1))
            p.drawRect(QRectF(-4.25,-4.25,8.5,8.5))
            p.fillRect(QRectF(-1.8,-1.8,3.6,3.6),QColor(c.accent))
            p.restore()
            p.setFont(self.title_font)
            p.setPen(QColor(c.ink))
            baseline=mid-QFontMetricsF(self.title_font,self).tightBoundingRect(self.title).center().y()
            p.drawText(QPointF(23,baseline),self.title)
            if not self.compact:
                p.setFont(self.sub_font)
                p.setPen(QColor(c.mute))
                p.drawText(QPointF(self.title_end+11,baseline+1),self.subtitle)

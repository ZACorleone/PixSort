import os,sys,tempfile,time
os.environ['QT_QPA_PLATFORM']='offscreen'
from app import *
from PySide6.QtTest import QTest
from tones import measure,Histogram

def wait():
    end=time.monotonic()+8
    while time.monotonic()<end:
        a.processEvents()
        if d.photo.frame and d.hist.plot.stats:return
        time.sleep(.01)
    raise AssertionError('No histogram')
def inspect_dialog():
    m=a.activeModalWidget()
    if m:
        m.grab().save('histogram-large.png')
        m.close()
with tempfile.TemporaryDirectory(dir='.') as tmp:
    root=Path(tmp).absolute()
    a=init(root)
    for f in ['msyh','msyhbd']:QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+f+'.ttc')
    colors=[(0,0,0),(0,13,75),(1,255,255),(255,255,255),(35,120,170)]
    for fmt in (QImage.Format_RGB888,QImage.Format_RGB32,QImage.Format_ARGB32,QImage.Format_RGBA8888,QImage.Format_RGBA64):
        img=QImage(5,2,fmt)
        for j,col in enumerate(colors):
            for y in (0,1):img.setPixelColor(j,y,QColor(*col))
        h=measure(img)
        assert h['n']==10 and all(sum(x)==10 for x in h['bins'])
        assert h['ends']==[4,4] and h['bins'][0][0]==4 and h['bins'][2][75]==2
        if img.hasAlphaChannel():
            img.setPixelColor(0,0,QColor(0,0,0,0))
            assert measure(img)['n']==9
    w=Main()
    for n in (102,101):
        i=E.inspect(Path(f'samples/img{n}.jpg'),root/'thumbs')
        w.data[i['path']]=i
    w.regroup();w.show();w.goto(1);a.processEvents()
    d=Preview(w,0);d.show();wait()
    plot=d.hist.plot
    assert plot.stats['n']==plot.stats['size'][0]*plot.stats['size'][1]
    for name in ('R','G','B','亮度','RGB'):
        d.hist.buttons[name].click();a.processEvents()
        assert plot.mode==name
        assert not plot.grab().isNull()
    def move(widget,point):
        evt=QMouseEvent(QEvent.MouseMove,QPointF(point),QPointF(widget.mapToGlobal(point)),Qt.NoButton,Qt.NoButton,Qt.NoModifier)
        a.sendEvent(widget,evt)
        a.processEvents()
    move(d.photo,d.photo.rect().center())
    assert plot.pixel is not None and len(plot.pixel)==4
    d.grab().scaledToWidth(1050,Qt.SmoothTransformation).save('histogram-preview.png')
    move(plot,plot.area().center().toPoint())
    assert plot.level in (127,128)
    d.hist.grab().save('histogram-hover.png')
    QTimer.singleShot(100,inspect_dialog)
    d.hist.expand()
    d.step(1)
    assert plot.stats is None
    wait()
    d.photo.change(True);wait()
    assert plot.stats['n']==d.photo.frame[0].width()*d.photo.frame[0].height()
    d.resize(960,620);a.processEvents()
    print('Minimum layout',d.size(),d.hist.size())
    d.close();w.close()
    print('PASS')

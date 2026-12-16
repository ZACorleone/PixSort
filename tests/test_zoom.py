import os,time,sys,tempfile,ctypes as ct,gc
os.environ['QT_QPA_PLATFORM']='offscreen'
from app import *
from PySide6.QtTest import QTest

def stats(name):
    gc.collect()
    a.processEvents()
    s=(ct.c_size_t*10)()
    assert ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(s),ct.sizeof(s))
    print(name,'current / peak MiB',round(s[2]/1048576,1),round(s[1]/1048576,1),flush=True)

def ready():
    t=time.monotonic()
    while True:
        a.processEvents()
        if v.frame and not v.busy and not v.timer.isActive():break
        if time.monotonic()-t>12 or (not v.timer.isActive() and not v.busy):
            raise RuntimeError((d.detail.text(),getattr(v.decoder,'error','?')))
        time.sleep(.008)
    print('decoded',v.frame[0].size(),d.detail.text(),round(time.monotonic()-t,3),flush=True)

with tempfile.TemporaryDirectory(dir='.') as td:
    root=Path(td).absolute()
    a=init(root)
    for f in ['msyh','msyhbd']:QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+f+'.ttc')
    w=Main();w.show();a.processEvents()
    stats('idle')
    raw='--raw' in sys.argv
    if raw:
        for file in sys.argv[sys.argv.index('--raw')+1:]:
            item=E.inspect(Path(file).resolve(),None)
            w.data[item['path']]=item
        w.regroup()
    else:
        for n in [102,101,103]:
            i=E.inspect(Path(f'samples/img{n}.jpg'),root/'thumbs')
            w.data[i['path']]=i
        w.regroup()
    assert w.data
    w.goto(1);a.processEvents();stats('grid')
    d=Preview(w,0);v=d.photo;d.show()
    ready();stats('fit')
    assert v.frame[0].width()<=v.bounds().width()
    assert v.frame[0].width()>500 or v.frame[0].height()>500
    if not raw:d.grab().scaledToWidth(1050,Qt.SmoothTransformation).save('viewer-fit.png')
    def wheel(delta,mod=Qt.NoModifier):
        event=QWheelEvent(anchor,anchor,QPoint(),QPoint(0,delta),Qt.NoButton,mod,Qt.ScrollUpdate,False)
        QApplication.sendEvent(v,event)
        a.processEvents()
    def enter():
        win=QApplication.activeModalWidget()
        assert isinstance(win,QInputDialog)
        win.setDoubleValue(37.5)
        win.accept()
    anchor=QPointF(v.width()*.62,v.height()*.45)
    base=v.scale()
    wheel(120)
    assert abs(v.scale()-1.1*base)<1e-6
    for _ in range(5):wheel(120)
    ready()
    QTimer.singleShot(50,enter)
    d.zoom.click()
    assert v.scale()==.375 and d.zoom.text()=='37.5%'
    d.plus.click()
    assert abs(v.scale()-.385)<1e-7
    a.processEvents();QTest.qWait(50)
    QTest.keyClick(d,Qt.Key_Minus)
    print(v.scale(),a.activeWindow(),d.isActiveWindow())
    assert v.scale()==.375
    def relative():
        pos=anchor*v.devicePixelRatioF()
        rect=v.target(v.frame[0])
        return QPointF((pos.x()-rect.x())/rect.width(),(pos.y()-rect.y())/rect.height())
    before=relative()
    wheel(120,Qt.ControlModifier)
    assert abs(v.scale()-.385)<1e-7
    after=relative()
    assert (after-before).manhattanLength()<.001
    wheel(-120,Qt.ControlModifier)
    assert abs(v.scale()-.375)<1e-7
    if not raw:d.grab().scaledToWidth(1050,Qt.SmoothTransformation).save('viewer-adjust.png')
    arr=v.frame[0].cacheKey()
    stats('manual')
    for n in range(0,1601,20):
        d.slider.setValue(n)
        a.processEvents()
        assert v.frame[0].cacheKey()==arr and not v.busy
    assert v.scale()==8.
    stats('800 percent')
    v.change(True)
    assert v.scale()==1
    QTest.keyClick(d,Qt.Key_Z)
    ready()
    assert not v.native
    d.close()
    assert not v.frame and not v.decoder.isRunning()
    w.close();a.processEvents()
    stats('closed')
    print('PASS')

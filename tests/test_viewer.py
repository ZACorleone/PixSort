import os,time,sys,tempfile,ctypes as ct,gc
os.environ['QT_QPA_PLATFORM']='offscreen'
from app import *
from PySide6.QtTest import QTest

def stats(name):
    gc.collect()
    a.processEvents()
    if sys.platform=="darwin":
        import resource
        print(name,"peak MiB",round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1048576,1),flush=True)
        return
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
    QTest.mouseDClick(v,Qt.LeftButton,pos=v.rect().center())
    ready();stats('native')
    assert v.native and v.frame[2]==v.frame[0].size()
    assert v.frame[0].width()>2400
    if raw:
        assert v.frame[3] in ('RAW 解码','RAW 内嵌预览')
        if v.frame[3]=='RAW 内嵌预览':
            assert max(v.frame[0].width(),v.frame[0].height())==w.data[v.path]['render']['native']
    r=v.target(v.frame[0])
    assert r.size()==v.frame[0].size()
    QTest.mousePress(v,Qt.LeftButton,pos=v.rect().center())
    QTest.mouseMove(v,v.rect().center()+QPoint(51,33))
    QTest.mouseRelease(v,Qt.LeftButton,pos=v.rect().center()+QPoint(51,33))
    assert v.target(v.frame[0])!=r
    QTest.keyClick(d,Qt.Key_Z)
    ready()
    assert not v.native
    for k in range(len(w.data)):
        d.step(1);ready()
        if raw:assert v.frame[3] in ('RAW 解码','RAW 内嵌预览','RAW 备用预览')
    stats('fit after switching')
    v.change(True)
    a.processEvents()
    for _ in range(7):d.step(1)
    ready();stats('rapid switch')
    assert v.path==d.it.data(Qt.UserRole)
    d.close();a.processEvents()
    assert not v.frame and v.decoder.result is None and not v.decoder.isRunning()
    stats('closed')
    w.goto(0);a.processEvents()
    assert not list((root/'thumbs').iterdir())
    assert not QPixmapCache.find(next(iter(w.data.values()))['hash'])
    w.close();stats('cache clear')
    print('PASS')

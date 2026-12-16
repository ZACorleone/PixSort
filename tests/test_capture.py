import os,time,json,tempfile
os.environ['QT_QPA_PLATFORM']='offscreen'
from app import *
from shooting import extract,describe
from PIL import Image
def wait():
    until=time.monotonic()+10
    while time.monotonic()<until:
        a.processEvents()
        if d.photo.frame and d.photo.have_info:
            a.processEvents()
            return
        time.sleep(.01)
    raise TimeoutError()
with tempfile.TemporaryDirectory(dir='.') as tmp:
    folder=Path(tmp).absolute()
    a=init(folder)
    for f in ['msyh','msyhbd']:QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+f+'.ttc')
    w=Main()
    # Fixed EXIF fixtures keep the test independent of the photographer's library.
    from PIL.TiffImagePlugin import IFDRational
    data={};expected=[]
    for n,speed in enumerate((400,640)):
        sample=folder/f'capture-{n}.jpg'
        tags=Image.Exif()
        tags[271]='Example';tags[272]='Camera'
        tags[34665]={42036:'Prime',37386:IFDRational(50),34855:200,33437:IFDRational(28,10),33434:IFDRational(1,speed)}
        Image.new('RGB',(1200,800),(70+n,100,85)).save(sample,exif=tags)
        expected.append(('Example Camera','Prime','50 mm','200','f/2.8',f'1/{speed} s'))
        assert extract(sample)==expected[-1],extract(sample)
        data[str(sample)]=E.inspect(sample,None)
    original=Path('samples/img100.jpg')
    normal=E.inspect(original,folder/'thumbs')
    w.data={**data,str(original):normal}
    w.regroup()
    w.show();w.goto(1);a.processEvents()
    paths=[w.grid.item(k).data(Qt.UserRole) for k in range(w.grid.count())]
    def goto(path):
        d.step(paths.index(path)-d.k)
        assert d.capture.state.text()=='读取中…' and not any(d.capture.values)
    first,second=list(data)[:2]
    d=Preview(w,paths.index(first));d.show();wait()
    assert d.capture.values==expected[0]
    assert [v.text() for v in d.capture.fields]==list(expected[0])
    d.capture.grab().save('capture-info.png')
    goto(second);wait();assert d.capture.values==expected[1]
    d.resize(960,620);a.processEvents();a.processEvents()
    print('compact',d.size(),d.sidebar.verticalScrollBar().maximum())
    assert d.capture.isVisible() and d.size()==QSize(960,620)
    goto(first);a.processEvents();time.sleep(.045);a.processEvents();goto(str(original));wait()
    assert not any(d.capture.values) and d.capture.state.text()=='未记录'
    assert all(v.text()=='—' for v in d.capture.fields)
    goto(second);wait()
    assert d.capture.values==expected[1]
    d.photo.change(True);wait()
    assert d.capture.values==expected[1]
    d.close();w.close()
    print('PASS EXIF fixtures, rapid switching, missing EXIF, zoom, compact UI')

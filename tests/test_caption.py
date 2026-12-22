"""Windows integration test with a temporary library and real native frames."""
from pathlib import Path
import sys,tempfile,ctypes,math
import app,studio,desk
from PIL import Image
from unittest.mock import Mock,patch
from ctypes import wintypes
from PySide6.QtTest import QTest
from winframe import user32,WM_NCHITTEST,HTCLIENT,HTCAPTION,HTMAXBUTTON,HTTOP

def native_point(window,point):
    scale=window.devicePixelRatioF()
    pos=wintypes.POINT(math.ceil(point.x()*scale),math.ceil(point.y()*scale))
    user32.ClientToScreen(int(window.winId()),ctypes.byref(pos))
    return (pos.y<<16)|(pos.x&0xffff)

def check_header(window,header):
    hwnd=int(window.winId())
    def hit(point):
        return user32.SendMessageW(hwnd,WM_NCHITTEST,0,native_point(window,point))
    assert header.y()==0 and header.height()==52
    frame=wintypes.RECT()
    user32.GetWindowRect(hwnd,ctypes.byref(frame))
    if not window.isMaximized():
        assert native_point(window,app.QPoint())>>16==frame.top
        assert hit(app.QPoint(100,2))==HTTOP
    assert hit(header.mark.geometry().center())==HTCAPTION
    tools=[]
    for b in header.findChildren(app.QPushButton):
        if not b.isVisible():continue
        point=b.mapTo(window,b.rect().center())
        assert abs(point.y()-header.height()/2)<=2
        assert hit(point)==(HTMAXBUTTON if b is header.maximize else HTCLIENT),b.text()
        if b.objectName()=='tool':tools.append(b)
    assert max(b.geometry().right() for b in tools)<header.controls.x()
    assert header.controls.geometry().right()==header.width()-1
    if header.views.isVisible():
        assert header.views.geometry().right()<min(b.x() for b in tools)
        assert max(b.geometry().right() for b in header.findChildren(app.QPushButton,'nav'))<header.views.x()

def click_maximize(window):
    b=window.bar.maximize
    p=b.mapTo(window,b.rect().center())
    s=window.devicePixelRatioF()
    hwnd=int(window.winId())
    user32.SendMessageW(hwnd,0xa1,HTMAXBUTTON,native_point(window,p))
    user32.SendMessageW(hwnd,0x202,0,(round(p.y()*s)<<16)|round(p.x()*s))
    QTest.qWait(100)

def check_branding(window):
    # Forward the actual request and check that only the icon and text are hidden.
    call=Mock(side_effect=set_theme)
    with patch.object(ctypes,'WinDLL',return_value=Mock(SetWindowThemeAttribute=call)):
        hide_branding(window)
    hwnd,attr,options,size=call.call_args.args
    assert (hwnd,attr,size)==(int(window.winId()),1,8)
    assert tuple(options._obj)==(3,3)

def embedded_checks(w):
    hwnd=int(w.winId())
    user32.IsWindowEnabled.argtypes=(wintypes.HWND,)
    user32.GetCapture.restype=wintypes.HWND
    def check(mode):
        QTest.qWait(50)
        assert int(w.winId())==hwnd and user32.IsWindowEnabled(hwnd)==1
        assert q.activeModalWidget() is None
        assert [x for x in q.topLevelWidgets() if x.isVisible()]==[w]
        assert w.bar.views.findChild(app.QPushButton,'current').property('glyph')==mode
        if mode=='grid':
            assert w.desk is None and not w.isFullScreen()
            assert not user32.GetCapture() and app.QWidget.mouseGrabber() is None
        else:
            assert w.desk.mode==mode and w.desk.window() is w
            assert w.desk.windowHandle() is None
        if w.isFullScreen():
            assert not w.bar.controls.isVisible()
            return
        verify(w,w.dark)
        for y in (6,26,50):
            for x in range(w.width()):
                point=app.QPoint(x,y)
                child=w.childAt(point)
                if isinstance(child,app.QPushButton) or child is w.views:continue
                assert user32.SendMessageW(hwnd,WM_NCHITTEST,0,native_point(w,point))==HTCAPTION,(x,y)
    def key(code):
        QTest.keyClick(w.desk.body,code)
        QTest.qWait(50)
    w.activateWindow()
    QTest.qWait(100)
    check('grid')
    w.single.click()
    check('single')
    w.compare.click()
    check('compare')
    pos=w.geometry()
    w.theme_button.click()
    check('compare')
    assert pos==w.geometry() and not w.dark
    key(app.Qt.Key_F11)
    assert w.isFullScreen()
    check('compare')
    w.single.click()
    check('single')
    assert w.isFullScreen()
    key(app.Qt.Key_F11)
    assert not w.isFullScreen()
    check('single')
    key(app.Qt.Key_Escape)
    check('grid')
    target=w.pos()+app.QPoint(40,30)
    app.QWidget.move(w,target)
    QTest.qWait(100)
    assert w.pos()==target
    check('grid')
    w.compare.click()
    check('compare')
    w.bar._modes[0][1].click()
    check('grid')
    point=w.grid.visualItemRect(w.grid.item(0)).center()
    QTest.mouseDClick(w.grid.viewport(),app.Qt.LeftButton,pos=point)
    QTest.mouseRelease(w.grid.viewport(),app.Qt.LeftButton,pos=point)
    check('single')
    w.theme_button.click()
    check('single')
    assert w.dark
    w.nav[0].click()
    assert w.page==0
    check('grid')
    w.nav[1].click()
    for page in (1,2):
        w.compare.click()
        check('compare')
        w.nav[page].click()
        assert w.page==page
        check('grid')
        w.nav[1].click()
    click_maximize(w)
    assert w.isMaximized()
    w.single.click()
    check('single')
    key(app.Qt.Key_F11)
    assert w.isFullScreen()
    key(app.Qt.Key_Escape)
    assert w.isMaximized()
    check('grid')
    click_maximize(w)
    assert not w.isMaximized()
    check('grid')

# Caption attributes can be set but their getters return E_INVALIDARG on some builds.
applied={}
def trace(hwnd,key,data,size):
    status=native(hwnd,key,data,size)
    applied[hwnd,key]=(status,ctypes.cast(data,ctypes.POINTER(ctypes.c_uint32)).contents.value)
    return status

def record_caption(window,colors):
    with patch.object(ctypes,'WinDLL',return_value=driver):
        original(window,colors)

def verify(window,dark):
    q.processEvents()
    header=window.findChild(studio.Header)
    assert header.isVisible() and window.windowTitle().startswith('择影')
    assert header.mark.accessibleName()=='择影 PixSort'
    assert header.mark.isVisible() and not window.windowIcon().isNull()
    assert window.windowIcon().cacheKey()==q.windowIcon().cacheKey()
    assert not window.windowFlags() & app.Qt.FramelessWindowHint
    assert window.unified
    check_header(window,header)
    colors=studio.Colors(dark)
    def read(key):
        hr,value=applied[int(window.winId()),key]
        assert hr==0,(key,hr)
        return value
    def bgr(value):
        return int.from_bytes(bytes.fromhex(value[1:]),'little')
    actual=(read(35),read(36),read(34))
    assert actual==(bgr(colors.bg),bgr(colors.ink),0xfffffffe),actual
    assert header.grab().toImage().pixelColor(8,10).name()==colors.bg
    print(window.windowTitle(),dark,colors.bg,'OK')

if __name__=='__main__' and sys.platform=='win32' and sys.getwindowsversion().build>=22000:
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        root=Path(tmp).resolve()
        q=app.init(root)
        if q.platformName()!='windows':sys.exit('Requires native Windows')
        set_theme=ctypes.WinDLL('uxtheme').SetWindowThemeAttribute
        set_theme.argtypes=(ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_uint32)
        hide_branding=studio.hide_caption_branding
        studio.hide_caption_branding=check_branding
        native=ctypes.WinDLL('dwmapi').DwmSetWindowAttribute
        native.argtypes=(ctypes.c_void_p,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32)
        driver=Mock(DwmSetWindowAttribute=Mock(side_effect=trace))
        original=studio.match_caption
        studio.match_caption=record_caption
        (root/'appearance.json').write_text('{"dark":true}')
        w=app.Main()
        w.setAttribute(app.Qt.WA_ShowWithoutActivating)
        w.show()
        try:
            verify(w,True)
            w.resize(960,620)
            items=[]
            for n in range(2):
                f=root/f'test{n}.jpg'
                Image.new('RGB',(400,250),(48,90*n,86)).save(f)
                items.append(app.E.inspect(f,app.CACHE))
            app.E.group(items)
            w.data={v['path']:v for v in items}
            # Legacy standalone dialogs force native siblings when they call winId().
            w.goto(1)
            embedded_checks(w)
            w.resize(960,620)
            q.processEvents()
            for dark in (False,True):
                w.toggle_theme()
                for page in (0,2,1):
                    w.goto(page)
                    verify(w,dark)
                for dialog in (app.Preview(w,0),desk.Desk(w,0,'compare')):
                    dialog.setAttribute(app.Qt.WA_ShowWithoutActivating)
                    dialog.show()
                    try:
                        verify(dialog,dark)
                        assert dialog.size()==w.size(),(dialog.size(),w.size())
                        dialog.fullscreen()
                        q.processEvents()
                        assert not dialog.bar.controls.isVisible()
                        dialog.fullscreen()
                        verify(dialog,dark)
                    finally:dialog.close()
            click_maximize(w)
            assert w.isMaximized() and w.bar.maximize.accessibleName()=='还原'
            verify(w,True)
            click_maximize(w)
            assert not w.isMaximized() and w.bar.maximize.accessibleName()=='最大化'
            verify(w,True)
        finally:w.close()
        print('PASS')

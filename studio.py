"""One type scale, ink palette and set of line icons for every workspace."""
from languages import tr
from PySide6.QtCore import Qt,QRectF,QPointF,QSize
from PySide6.QtGui import QPen,QPainter,QColor,QPixmap,QIcon,QPalette,QPolygonF
from PySide6.QtWidgets import QApplication,QPushButton,QWidget,QFrame,QHBoxLayout,QLabel
from typography import text_font,css_families,CHAT_FONTS
from art import Mark

class Colors:
    def __init__(self,dark=False):
        self.dark=dark
        def tone(light,night):return night if dark else light
        self.bg=tone('#f7f7f4','#171819')
        self.panel=tone('#f0f0ec','#1d1f20')
        self.canvas=tone('#e9e9e5','#101112')
        self.ink=tone('#212321','#e9e9e6')
        self.mute=tone('#666962','#b3b5b2')
        self.faint=tone('#9c9f99','#757976')
        self.line=tone('#dadbd5','#353739')
        self.soft=tone('#e6e7e1','#2d3031')
        self.accent=tone('#a84125','#f0916f')
        self.select=tone('#ede3db','#422f28')
        self.hover=tone('#393c38','#d6d7d3')

def current():
    return Colors(bool(QApplication.instance().property('night')))

def theme(app,dark=False):
    c=Colors(dark)
    app.setProperty('night',dark)
    pal=app.style().standardPalette()
    for role,color in ((QPalette.Window,c.bg),(QPalette.Base,c.bg),(QPalette.Button,c.panel),
                       (QPalette.Text,c.ink),(QPalette.WindowText,c.ink),(QPalette.ButtonText,c.ink),
                       (QPalette.Highlight,c.ink),(QPalette.HighlightedText,c.bg),(QPalette.PlaceholderText,c.mute)):
        pal.setColor(role,QColor(color))
    app.setPalette(pal)
    app.setFont(text_font(14))
    app.setStyleSheet(f"""
    * {{font-family:{css_families(CHAT_FONTS)};font-size:14px;font-weight:normal;color:{c.ink};selection-color:{c.bg};selection-background-color:{c.ink}}}
    QWidget#root,QDialog,QMessageBox,QInputDialog,QWidget#sheet,QFrame#desk {{background:{c.bg}}}
    QLabel#brand {{font-size:17px;letter-spacing:1px}}
    QLabel#title {{font-size:26px}}
    QLabel#headline,QLabel#caption {{font-size:16px}}
    QLabel#total {{font-size:29px}}
    QLabel#muted,QLabel#field,QLabel#detail {{font-size:13px;color:{c.mute}}}
    QLabel#tag,QPushButton#link {{color:{c.accent}}}
    QLabel#filename,QLabel#position {{font-size:14px}}
    QLabel#letter {{font-size:21px;color:{c.accent}}}
    QFrame#top {{background:{c.bg};border-bottom:1px solid {c.line}}}
    QFrame#rail {{background:{c.panel};border-left:1px solid {c.line}}}
    QFrame#left {{background:{c.panel};border-right:1px solid {c.line}}}
    QFrame#group,QFrame#order,QFrame#film {{border-top:1px solid {c.line}}}
    QFrame#rule {{background:{c.line}}}
    QPushButton {{border:1px solid transparent;border-radius:4px;padding:7px 10px;color:{c.mute};background:transparent}}
    QPushButton:hover,QPushButton:pressed,QPushButton:checked {{background:{c.soft};color:{c.ink}}}
    QPushButton:focus {{border-color:{c.faint}}}
    QPushButton:disabled,QComboBox:disabled {{color:{c.faint}}}
    QPushButton#primary {{background:{c.ink};color:{c.bg};padding:9px 18px;border:none}}
    QPushButton#primary:hover {{background:{c.hover}}}
    QPushButton#primary:disabled {{background:{c.soft};color:{c.mute}}}
    QPushButton#nav {{border:0;border-bottom:2px solid transparent;border-radius:0;font-size:14px;padding:8px 4px 6px}}
    QPushButton#nav:hover {{background:transparent;color:{c.accent}}}
    QPushButton#nav:checked {{color:{c.ink};border-bottom:2px solid {c.accent};background:transparent}}
    QFrame#switch {{background:{c.panel};border-radius:6px;border:1px solid {c.line}}}
    QPushButton#mode,QPushButton#current {{padding:3px 10px;border:none}}
    QPushButton#current {{color:{c.ink};background:{c.bg}}}
    QPushButton#tool {{padding:6px;border:none}}
    QPushButton#captionButton,QPushButton#closeButton {{font-family:"Segoe MDL2 Assets";font-size:10px;color:{c.ink};border:none;border-radius:0;padding:0}}
    QPushButton#closeButton:hover {{background:#c42b1c;color:white}}
    QPushButton#closeButton:pressed {{background:#a82316;color:white}}
    QPushButton#step {{font-size:17px;padding:3px 5px}}
    QPushButton#prev {{border-radius:16px;font-size:21px;padding:0}}
    QPushButton#pick:checked,QPushButton#pane:checked,QPushButton#sync:checked {{background:transparent;color:{c.accent}}}
    QPushButton#pick:hover,QPushButton#pane:hover,QPushButton#sync:hover {{background:{c.soft}}}
    QComboBox,QLineEdit,QSpinBox,QPlainTextEdit {{padding:6px 8px;background:{c.bg};border:1px solid {c.line};border-radius:4px}}
    QComboBox:hover,QSpinBox:hover,QComboBox:focus,QSpinBox:focus,QLineEdit:focus {{border-color:{c.faint}}}
    QComboBox#inline {{padding:5px 3px;background:transparent;border-color:transparent}}
    QComboBox#inline:hover {{background:{c.soft}}}
    QComboBox::drop-down {{border:0;width:21px}}
    QSpinBox::up-button,QSpinBox::down-button {{border:0;width:18px;background:{c.soft}}}
    QComboBox QAbstractItemView,QMenu,QToolTip {{background:{c.bg};color:{c.ink};border:1px solid {c.line};selection-background-color:{c.soft};selection-color:{c.ink};padding:4px}}
    QMenu::item {{padding:7px 20px}}
    QMenu::item:selected {{background:{c.soft}}}
    QPushButton::menu-indicator {{width:0}}
    QScrollArea,QListWidget {{border:0;outline:0;background:transparent}}
    QListWidget::item {{padding:9px 7px}}
    QListWidget::item:selected {{background:{c.soft};color:{c.ink}}}
    QListWidget::indicator {{width:15px;height:15px;border:1px solid {c.faint};border-radius:3px}}
    QListWidget::indicator:checked {{background:{c.ink};border:3px solid {c.soft}}}
    QProgressBar {{background:{c.line};border:0;border-radius:2px;height:4px}}
    QProgressBar::chunk {{background:{c.ink};border-radius:2px}}
    QSlider::groove:horizontal {{height:3px;background:{c.line}}}
    QSlider::sub-page:horizontal {{background:{c.ink}}}
    QSlider::handle:horizontal {{width:12px;margin:-5px 0;border-radius:6px;background:{c.ink}}}
    QScrollBar:vertical {{width:7px;background:transparent}}
    QScrollBar::handle:vertical {{background:{c.faint};min-height:32px;border-radius:3px}}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0}}
    QTabWidget::pane {{border:1px solid {c.line}}}
    QTabBar::tab {{background:{c.bg};padding:8px 14px;color:{c.mute};border-bottom:2px solid transparent}}
    QTabBar::tab:selected {{color:{c.ink};border-color:{c.accent}}}
    """)

def icon(name,color):
    img=QPixmap(48,48)
    img.fill(Qt.transparent)
    img.setDevicePixelRatio(2)
    with QPainter(img) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(color),1.55,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        def path(*pts):p.drawPolyline(QPolygonF([QPointF(x,y) for x,y in pts]))
        def box(x,y,w,h,r=1.5):p.drawRoundedRect(QRectF(x,y,w,h),r,r)
        if name=='grid':
            for x in (3,13.5):
                for y in (3,13.5):box(x,y,7.5,7.5,1)
        elif name=='single':box(2.5,5,19,14)
        elif name=='compare':
            box(2.5,4,19,16);path((12,4),(12,20))
        elif name=='thirds':
            box(3,3,18,18)
            for n in (9,15):path((n,3),(n,21));path((3,n),(21,n))
        elif name=='theme':
            p.drawEllipse(QPointF(12,12),9,9)
            p.setBrush(QColor(color));p.drawPie(QRectF(3,3,18,18),90*16,180*16)
        elif name=='more':
            p.setBrush(QColor(color))
            for n in (4,12,20):p.drawEllipse(QPointF(n,12),.9,.9)
        elif name=='full':
            for x,dx in ((3,5),(21,-5)):
                for y,dy in ((3,5),(21,-5)):path((x+dx,y),(x,y),(x,y+dy))
        elif name=='keys':
            box(2,5,20,14)
            for x in (6,10,14,18):
                for y in (9,12):path((x,y),(x+.4,y))
            path((8,15),(16,15))
        elif name=='swap':
            path((3,8),(20,8),(16,4));path((21,16),(4,16),(8,20))
        elif name=='lock':
            box(5,10,14,11)
            p.drawArc(QRectF(8,3,8,12),0,180*16)
            path((16,9),(16,10));path((8,9),(8,10));path((12,14),(12,17))
        elif name=='down':path((6,9),(12,15),(18,9))
        elif name=='search':
            p.drawEllipse(QPointF(10,10),7,7);path((15,15),(21,21))
    return QIcon(img)

def tool(b,name,tip):
    b.setObjectName('tool')
    b.setProperty('glyph',name)
    b.setFixedSize(34,34)
    b.setToolTip(tip)
    b.setAccessibleName(tip)
    b.setText('')
    b.setIconSize(QSize(19,19))
    return b

def icons(root):
    c=current()
    for b in root.findChildren(QPushButton):
        name=b.property('glyph')
        if name:b.setIcon(icon(name,c.ink if b.objectName()=='current' else c.mute))

def hide_caption_branding(window):
    """Hide duplicate caption text and icon without clearing the task switcher title."""
    if QApplication.platformName()!='windows':return
    import ctypes
    try:
        set_theme=ctypes.WinDLL('uxtheme').SetWindowThemeAttribute
        set_theme.argtypes=(ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_uint32)
        WTA_NONCLIENT=1
        WTNCA_NODRAWCAPTION,WTNCA_NODRAWICON=1,2
        flags=WTNCA_NODRAWCAPTION | WTNCA_NODRAWICON
        options=(ctypes.c_uint32*2)(flags,flags)  # WTA_OPTIONS: dwFlags, dwMask
        set_theme(int(window.winId()),WTA_NONCLIENT,ctypes.byref(options),ctypes.sizeof(options))
    except (AttributeError,OSError):
        pass  # Older systems can keep their default caption.

def match_caption(window,colors):
    """Keep the native Windows caption, hit testing, shadow and snap controls."""
    if QApplication.platformName()!='windows':return
    import ctypes,sys
    build=sys.getwindowsversion().build
    if build<17763:return
    hints=QApplication.styleHints()
    if hints.accessibility().contrastPreference()==Qt.ContrastPreference.HighContrast:return
    try:
        set_attr=ctypes.WinDLL('dwmapi').DwmSetWindowAttribute
        set_attr.argtypes=(ctypes.c_void_p,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32)
        hwnd=int(window.winId())
        def apply(key,value):
            data=ctypes.c_uint32(value)
            return set_attr(hwnd,key,ctypes.byref(data),ctypes.sizeof(data))==0
        def colorref(hex_color):
            c=QColor(hex_color)
            return c.red() | (c.green()<<8) | (c.blue()<<16)
        # Windows 10 only supports the native light/dark caption.
        apply(20 if build>=18985 else 19,int(colors.dark))
        if build>=22000 and apply(35,colorref(colors.bg)):  # DWMWA_CAPTION_COLOR
            apply(36,colorref(colors.ink))  # DWMWA_TEXT_COLOR
            apply(34,0xfffffffe)  # DWMWA_BORDER_COLOR = DWMWA_COLOR_NONE
    except (AttributeError,OSError):
        pass  # Fall back to the system frame if DWM is unavailable.

class Header(QFrame):
    def __init__(self,window,nav,tools,modes=(),active='grid'):
        super().__init__(window)
        self.setObjectName('top')
        self.setFixedHeight(52)
        layout=QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        left=QHBoxLayout()
        left.setContentsMargins(18,0,12,0)
        left.setSpacing(8)
        self.mark=Mark()
        left.addWidget(self.mark)
        left.addSpacing(16)
        for b in nav:
            b.setObjectName('nav')
            b.setCheckable(True)
            b.setFixedHeight(43)
            left.addWidget(b)
            left.addSpacing(10)
        left.addStretch()
        layout.addLayout(left,1)
        self.views=QFrame()
        self.views.setObjectName('switch')
        self.views.setFixedHeight(36)
        tabs=QHBoxLayout(self.views)
        tabs.setContentsMargins(3,3,3,3)
        tabs.setSpacing(2)
        for key,b in zip(('grid','single','compare'),modes):
            b.setProperty('glyph',key)
            b.setIconSize(QSize(16,16))
            b.setObjectName('current' if key==active else 'mode')
            tabs.addWidget(b)
        layout.addWidget(self.views)
        self.right=right=QHBoxLayout()
        right.setSpacing(4)
        right.addStretch()
        for b in tools:right.addWidget(b)
        if window.unified:
            self.controls=QWidget()
            controls=QHBoxLayout(self.controls)
            controls.setContentsMargins(7,0,0,0)
            controls.setSpacing(0)
            divider=QFrame()
            divider.setObjectName('rule')
            divider.setFixedSize(1,18)
            controls.addWidget(divider)
            controls.addSpacing(5)
            def caption(glyph,title,action):
                b=QPushButton(glyph)
                b.setObjectName('captionButton')
                b.setFixedSize(46,self.height()-1)
                b.setFocusPolicy(Qt.NoFocus)
                b.setAccessibleName(title)
                b.setToolTip(title)
                b.clicked.connect(action)
                controls.addWidget(b)
                return b
            caption('\ue921',tr('最小化'),window.showMinimized)
            self.maximize=caption('\ue922',tr('最大化'),self.toggle_maximized)
            caption('\ue8bb',tr('关闭'),window.close).setObjectName('closeButton')
            right.addWidget(self.controls)
            self.sync_controls()
        else:right.setContentsMargins(12,0,14,0)
        layout.addLayout(right,1)
        self.refresh()
    def toggle_maximized(self):
        window=self.window()
        if window.isMaximized():window.showNormal()
        else:window.showMaximized()
    def sync_controls(self):
        window=self.window()
        self.controls.setVisible(not window.isFullScreen())
        self.right.setContentsMargins(12,0,14 if window.isFullScreen() else 0,0)
        maximized=window.isMaximized()
        self.maximize.setText('\ue923' if maximized else '\ue922')
        title=tr('还原') if maximized else tr('最大化')
        self.maximize.setAccessibleName(title)
        self.maximize.setToolTip(title)
    def showEvent(self,event):
        super().showEvent(event)
        if self.window().unified:self.sync_controls()
        hide_caption_branding(self.window())
        match_caption(self.window(),current())
    def refresh(self):
        colors=current()
        self.mark.dark=colors.dark
        self.mark.update()
        icons(self)
        if self.isVisible():match_caption(self.window(),colors)

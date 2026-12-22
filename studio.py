"""One type scale, ink palette and set of line icons for every workspace."""
from languages import tr
from PySide6.QtCore import Qt,QRectF,QPointF,QSize,QVariantAnimation,QEasingCurve,QEvent
from PySide6.QtGui import QPen,QPainter,QColor,QPixmap,QIcon,QPalette,QPolygonF
from PySide6.QtWidgets import QApplication,QPushButton,QWidget,QFrame,QHBoxLayout
from typography import text_font,css_families,CHAT_FONTS,TITLE_SERIF_FONTS,SERIF_FONTS,SCORE_SERIF_FONTS,MONO_FONTS
from brand import Mark

class Colors:
    def __init__(self,dark=False):
        self.dark=dark
        def tone(light,night):return night if dark else light
        self.bg=tone('#f5f2ea','#0e0e0d')
        self.panel=tone('#ece8de','#141412')
        self.canvas=tone('#e4dfd3','#090908')
        self.ink=tone('#23211e','#eeece6')
        self.ink_soft=tone('#4a4740','#bebbb2')
        self.mute=tone('#78746b','#8a877e')
        self.faint=tone('#b8b3a7','#4e4c46')
        self.line=tone('#dcd6c8','#242320')
        self.line_strong=tone('#c2b9a5','#3a3833')
        self.soft=tone('#e7e2d5','#1b1a18')
        self.card=tone('#faf8f2','#191917')
        self.elev=tone('#fdfbf7','#1f1f1c')
        self.seg_rail=tone('#e5e0d4','#111110')
        self.accent=tone('#8a6f3e','#dec99e')
        self.brass=tone('#8c7448','#c8b48a')
        self.accent_soft=tone('#ece4d4','#26231c')
        self.select=tone('#ede7da','#22201b')
        self.hover=tone('#2a2824','#dcd8ce')
        self.star=tone('#8c7448','#c8b48a')
        self.star_empty=tone('#d8d2c4','#312f2a')
        self.scope=tone('#131311','#090908')
        self.badge_bg=tone('#191816','#141412')
        self.danger=tone('#a63d33','#d4685c')
        self.compare_a=tone('#191816','#e6e3db')

_PALETTES=(Colors(False),Colors(True))

def current():
    return _PALETTES[bool(QApplication.instance().property('night'))]

def theme(app,dark=False):
    c=_PALETTES[bool(dark)]
    app.setProperty('night',dark)
    pal=app.style().standardPalette()
    for role,color in ((QPalette.Window,c.bg),(QPalette.Base,c.bg),(QPalette.Button,c.panel),
                       (QPalette.Text,c.ink_soft),(QPalette.WindowText,c.ink_soft),(QPalette.ButtonText,c.ink),
                       (QPalette.Highlight,c.accent),(QPalette.HighlightedText,'#0e0e0d' if dark else '#faf8f2'),(QPalette.PlaceholderText,c.mute)):
        pal.setColor(role,QColor(color))
    app.setPalette(pal)
    app.setFont(text_font(13))
    app.setStyleSheet(f"""
    * {{font-family: {css_families(CHAT_FONTS)}; font-size: 13px; font-weight: normal; color: {c.ink_soft}; selection-color: {'#faf8f2' if not dark else '#0e0e0d'}; selection-background-color: {c.accent}; }}
    QWidget#root, QDialog, QMessageBox, QInputDialog, QWidget#sheet, QFrame#desk {{background: {c.bg}; }}
    QLabel#brand {{font-family: {css_families(SERIF_FONTS)}; font-size: 18px; letter-spacing: 0.4px; color: {c.ink}; }}
    QLabel#title {{font-family: {css_families(SERIF_FONTS)}; font-size: 25px; color: {c.ink}; }}
    QLabel#headline, QLabel#caption {{font-family: {css_families(TITLE_SERIF_FONTS)}; font-size: 14px; color: {c.ink}; letter-spacing: 0.6px; }}
    QLabel#total {{font-family: {css_families(SCORE_SERIF_FONTS)}; font-size: 34px; font-style: italic; color: {c.accent}; }}
    QLabel#muted, QLabel#field, QLabel#detail {{font-size: 12px; color: {c.mute}; }}
    QLabel#tag, QPushButton#link {{color: {c.accent}; }}
    QLabel#danger {{font-size: 13px; color: {c.danger}; }}
    QLabel#pill, QLabel#badgePill {{font-size: 12px; color: {c.accent}; background: {c.accent_soft}; border: 1px solid {c.brass}; border-radius: 0; padding: 1px 7px; }}
    QLabel[mono="true"], QPushButton[mono="true"], QLabel#filename, QLabel#position {{font-family: {css_families(MONO_FONTS)}; font-size: 12px; color: {c.ink_soft}; }}
    QSpinBox, QSpinBox QLineEdit {{font-family: {css_families(MONO_FONTS)}; font-size: 13px; color: {c.ink_soft}; }}
    QLabel#filename, QLabel#position {{font-size: 13px; color: {c.ink}; }}
    QLabel#letterA {{font-size: 15px; color: {c.bg}; background: {c.compare_a}; border-radius: 3px; padding: 2px 8px; }}
    QLabel#letterB, QLabel#letter {{font-size: 15px; color: {'#faf8f2' if not dark else '#0e0e0d'}; background: {c.accent}; border-radius: 3px; padding: 2px 8px; }}
    QLabel#previewBox {{background: {c.canvas}; border: 1px solid {c.line}; border-radius: 2px; padding: 6px; }}
    QFrame#top {{background: {c.bg}; border-bottom: 1px solid {c.line}; }}
    QFrame#rail {{background: {c.panel}; border-left: 1px solid {c.line}; }}
    QFrame#left {{background: {c.panel}; border-right: 1px solid {c.line}; }}
    QFrame#group, QFrame#order, QFrame#film {{border-top: 1px solid {c.line}; }}
    QFrame#order, QFrame#film {{background: {c.bg}; }}
    QFrame#rule {{background: {c.line}; }}
    QPushButton {{border: 1px solid transparent; border-radius: 2px; padding: 6px 10px; color: {c.mute}; background: transparent; }}
    QPushButton:hover, QPushButton:pressed, QPushButton:checked {{background: {c.soft}; color: {c.ink}; }}
    QPushButton:focus {{border-color: {c.accent}; }}
    QPushButton:disabled, QComboBox:disabled {{color: {c.faint}; }}
    QPushButton#primary {{background: {c.ink}; color: {c.bg}; padding: 8px 18px; border: 1px solid {c.ink}; border-radius: 2px; }}
    QPushButton#primary:hover {{background: {c.hover}; border-color: {c.hover}; }}
    QPushButton#primary:disabled {{background: {c.soft}; border-color: {c.line}; color: {c.faint}; }}
    QPushButton#nav {{border: 0; border-bottom: 2px solid transparent; border-radius: 0; font-size: 13px; padding: 8px 4px 6px; color: {c.mute}; }}
    QPushButton#nav:hover {{background: transparent; color: {c.ink}; }}
    QPushButton#nav:checked {{color: {c.ink}; border-bottom: 1.5px solid {c.brass}; background: transparent; }}
    QPushButton#mode, QPushButton#current {{font-size: 13px; color: {c.mute}; padding: 3px 10px; border: 1px solid transparent; background: transparent; }}
    QPushButton#mode:hover, QPushButton#current {{color: {c.ink}; background: transparent; }}
    QPushButton#tool {{padding: 6px; border: 1px solid transparent; border-radius: 2px; }}
    QPushButton#tool:hover {{background: {c.soft}; border-color: {c.line}; }}
    QPushButton#tool:checked {{background: {c.select}; border-color: {c.accent}; color: {c.accent}; }}
    QPushButton#captionButton, QPushButton#closeButton {{font-family: "Segoe MDL2 Assets"; font-size: 10px; color: {c.ink}; border: none; border-radius: 0; padding: 0; }}
    QPushButton#closeButton:hover {{background: #c42b1c; color: white; }}
    QPushButton#closeButton:pressed {{background: #a82316; color: white; }}
    QPushButton#step {{font-size: 17px; padding: 3px 5px; }}
    QPushButton#prev {{border-radius: 2px; font-size: 19px; padding: 0; border: 1px solid {c.line}; background: {c.card}; color: {c.ink}; }}
    QPushButton#prev:hover {{background: {c.select}; border-color: {c.accent}; color: {c.accent}; }}
    QPushButton#pick:checked, QPushButton#pane:checked, QPushButton#sync:checked {{background: {c.accent_soft}; border-color: {c.accent}; color: {c.accent}; }}
    QPushButton#pick:hover, QPushButton#pane:hover, QPushButton#sync:hover {{background: {c.soft}; color: {c.ink}; }}
    QPushButton#link {{border: none; padding: 3px 6px; border-radius: 3px; }}
    QPushButton#link:hover {{background: {c.accent_soft}; color: {c.accent}; }}
    QComboBox, QLineEdit, QSpinBox, QPlainTextEdit {{padding: 6px 8px; background: {c.card}; border: 1px solid {c.line}; border-radius: 0; color: {c.ink_soft}; }}
    QComboBox:hover, QSpinBox:hover, QLineEdit:hover, QPlainTextEdit:hover {{color: {c.ink}; border-color: {c.line_strong}; }}
    QComboBox:focus, QSpinBox:focus, QLineEdit:focus, QPlainTextEdit:focus {{color: {c.ink}; border-color: {c.accent}; }}
    QSpinBox:hover QLineEdit, QSpinBox:focus QLineEdit {{color: {c.ink}; }}
    QComboBox#inline {{padding: 4px 4px; background: transparent; border-color: transparent; }}
    QComboBox#inline:hover {{background: {c.soft}; border-color: {c.line}; }}
    QComboBox {{combobox-popup: 0; }}
    QComboBox::drop-down {{border: 0; width: 21px; }}
    QSpinBox::up-button, QSpinBox::down-button {{border: 0; width: 18px; background: {c.soft}; }}
    QSpinBox::up-button:hover, QSpinBox::down-button:hover {{background: {c.line}; }}
    QComboBox QAbstractItemView, QMenu, QToolTip {{border-radius: 2px; background: {c.card}; color: {c.ink}; border: 1px solid {c.line_strong}; selection-background-color: {c.select}; selection-color: {c.ink}; padding: 4px; }}
    QComboBox QAbstractItemView {{background: {c.elev}; border-radius: 0; outline: 0; }}
    QMenu::item {{padding: 6px 16px; border-radius: 3px; }}
    QMenu::item:selected {{background: {c.select}; color: {c.ink}; }}
    QMenu::separator {{height: 1px; background: {c.line}; margin: 4px 8px; }}
    QPushButton::menu-indicator {{width: 0; }}
    QScrollArea, QListWidget {{border: 0; outline: 0; background: transparent; }}
    QListWidget::item {{padding: 7px 10px; border-radius: 2px; margin: 1px 0; color: {c.mute}; }}
    QListWidget::item:hover {{background: {c.soft}; color: {c.ink}; }}
    QListWidget::item:selected {{background: {c.select}; color: {c.ink}; }}
    QListWidget::indicator, QCheckBox::indicator {{width: 15px; height: 15px; border: 1px solid {c.line_strong}; border-radius: 3px; background: {c.card}; }}
    QListWidget::indicator:hover, QCheckBox::indicator:hover {{border-color: {c.accent}; }}
    QListWidget::indicator:checked, QCheckBox::indicator:checked {{background: {c.accent}; border: 3px solid {c.card}; }}
    QCheckBox {{spacing: 7px; color: {c.ink_soft}; }}
    QProgressBar {{background: {c.line}; border: 0; border-radius: 0; height: 2px; }}
    QProgressBar::chunk {{background: {c.brass}; border-radius: 0; }}
    QSlider::groove:horizontal {{height: 2px; border-radius: 1px; background: {c.line}; }}
    QSlider::sub-page:horizontal {{border-radius: 1.5px; background: {c.accent}; }}
    QSlider::handle:horizontal {{width: 12px; height: 12px; margin: -5px 0; border-radius: 6px; background: {c.card}; border: 1.5px solid {c.brass}; }}
    QSlider::handle:horizontal:hover {{background: {c.accent}; }}
    QScrollBar:vertical {{width: 6px; background: transparent; margin: 2px 0; }}
    QScrollBar::handle:vertical {{background: {c.line_strong}; min-height: 32px; border-radius: 3px; }}
    QScrollBar::handle:vertical:hover {{background: {c.mute}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{height: 0; }}
    QTabWidget::pane {{border: 1px solid {c.line}; border-radius: 2px; background: {c.bg}; }}
    QTabBar::tab {{background: transparent; padding: 8px 14px; color: {c.mute}; border-bottom: 2px solid transparent; }}
    QTabBar::tab:hover {{color: {c.ink}; }}
    QTabBar::tab:selected {{color: {c.ink}; border-bottom: 1.5px solid {c.brass}; }}
    """)

def icon(name,color):
    app=QApplication.instance()
    if app is not None:
        cache=getattr(app,'_studio_icons',None)
        if cache is None:cache=app._studio_icons={}
        key=(name,QColor(color).rgba())
        if key in cache:return QIcon(cache[key])
    img=QPixmap(48,48)
    img.fill(Qt.transparent)
    img.setDevicePixelRatio(2)
    with QPainter(img) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(color),1.45,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        def path(*pts):p.drawPolyline(QPolygonF([QPointF(x,y) for x,y in pts]))
        def box(x,y,w,h,r=1.5):p.drawRoundedRect(QRectF(x,y,w,h),r,r)
        if name=='grid':
            for x in (3,13.5):
                for y in (3,13.5):box(x,y,7.2,7.2,.9)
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
    result=QIcon(img)
    if app is not None:cache[key]=result
    return QIcon(result)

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
        if name:b.setIcon(icon(name,c.accent if b.objectName()=='current' else c.mute))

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

class SegmentedViews(QFrame):
    def __init__(self):
        super().__init__()
        self.slide=QVariantAnimation(self)
        self.slide.setDuration(340)
        curve=QEasingCurve(QEasingCurve.OutBack)
        curve.setOvershoot(.8)
        self.slide.setEasingCurve(curve)
        self.slide.valueChanged.connect(self.update)
        self.preview=None

    def target(self):
        button=self.preview or self.findChild(QPushButton,'current')
        return QRectF(button.geometry()) if button else QRectF()

    def eventFilter(self,button,event):
        if event.type()==QEvent.Enter and button.isEnabled():
            self.move_to(button)
        elif event.type()==QEvent.Leave and self.preview is button:
            self.move_to(None)
        return super().eventFilter(button,event)

    def move_to(self,button):
        start=self.slide.currentValue() if self.slide.state()==QVariantAnimation.Running else self.target()
        self.preview=button
        self.slide.stop()
        self.slide.setStartValue(start)
        self.slide.setEndValue(self.target())
        self.slide.start()

    def paintEvent(self,event):
        c=current()
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            rect=self.slide.currentValue() if self.slide.state()==QVariantAnimation.Running else self.target()
            for r,bg,edge,radius in ((QRectF(self.rect()),c.seg_rail,c.line,6),(rect,c.elev,c.line_strong,4)):
                if r.isEmpty():continue
                p.setBrush(QColor(bg))
                p.setPen(QPen(QColor(edge),1))
                p.drawRoundedRect(r.adjusted(.5,.5,-.5,-.5),radius,radius)

class Header(QFrame):
    def __init__(self,window,nav,tools,modes=(),active='grid'):
        super().__init__(window)
        self.setObjectName('top')
        self.setFixedHeight(52)
        layout=QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        self.left=left=QHBoxLayout()
        left.setContentsMargins(18,0,12,0)
        left.setSpacing(8)
        self.mark=Mark(current())
        left.addWidget(self.mark)
        left.addSpacing(4)
        for b in nav:
            b.setObjectName('nav')
            b.setCheckable(True)
            b.setFixedHeight(43)
            left.addWidget(b)
        left.addStretch()
        layout.addLayout(left,1)
        self.views=SegmentedViews()
        self.views.setObjectName('switch')
        self.views.setFixedHeight(36)
        tabs=QHBoxLayout(self.views)
        tabs.setContentsMargins(3,3,3,3)
        tabs.setSpacing(2)
        self._modes=tuple(zip(('grid','single','compare'),modes))
        for key,b in self._modes:
            b.setProperty('glyph',key)
            b.setIconSize(QSize(16,16))
            b.setObjectName('current' if key==active else 'mode')
            tabs.addWidget(b)
            b.installEventFilter(self.views)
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
    def resizeEvent(self,event):
        super().resizeEvent(event)
        compact=self.width()<1100
        if compact!=self.mark.compact:
            self.mark.set_compact(compact)
            self.left.setSpacing(8 if compact else 18)

    def set_mode(self,active):
        for key,b in self._modes:
            b.setObjectName('current' if key==active else 'mode')
            b.style().unpolish(b)
            b.style().polish(b)
            b.update()
        icons(self)
        self.views.preview=None
        self.views.slide.stop()
        self.views.update()

    def toggle_maximized(self):
        window=self.window()
        if window.isMaximized():window.showNormal()
        else:window.showMaximized()
    def sync_controls(self):
        if not hasattr(self,"controls"):return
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
        self.mark.colors=colors
        self.mark.update()
        icons(self)
        if self.isVisible():match_caption(self.window(),colors)

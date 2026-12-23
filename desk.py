"""Single-photo desk and A/B comparison share grid selections and ratings."""
from languages import tr, genre_title
import commentary_en as notes
import math
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
import assessment as A
import judging as J
import ratings
from paper import Choice,InkButton
from viewer import Viewer
from tones import Histogram
from thumbnails import ThumbReader
from typography import text_font

import studio
from winframe import WorkspaceWindow
from shooting import CaptureInfo

def initial_pair(main,k,pin=False):
    pos={main.grid.item(j).data(Qt.UserRole):j for j in range(main.grid.count())}
    paths=main.marked if main.page==1 else [item.data(Qt.UserRole) for item in main.grid.selectedItems()]
    picked=[pos[p] for p in paths if p in pos]
    a=k if pin or not picked else picked[0]
    return [a,next((j for j in picked if j!=a),(a+1)%len(pos))]

def line(*items,vertical=False,gap=8,pad=(0,0,0,0)):
    layout=(QVBoxLayout if vertical else QHBoxLayout)()
    layout.setContentsMargins(*pad)
    layout.setSpacing(gap)
    for item in items:
        if isinstance(item,int):layout.addStretch(item)
        elif isinstance(item,QLayout):layout.addLayout(item)
        else:layout.addWidget(item)
    return layout

def frame(layout,name=''):
    w=QFrame()
    w.setObjectName(name)
    w.setLayout(layout)
    return w

def label(text='',name='',shrink=False):
    w=QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(name)
    if shrink:w.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
    return w

def button(text,fn,name='',tip=''):
    w=(InkButton if name=='primary' else QPushButton)(text)
    w.setAutoDefault(False)
    w.setObjectName(name)
    w.setCursor(Qt.PointingHandCursor)
    w.clicked.connect(lambda:fn())
    if tip:w.setToolTip(tip)
    return w

def slider(lo,hi,value,tip):
    w=QSlider(Qt.Horizontal)
    w.setRange(lo,hi)
    w.setValue(value)
    w.setToolTip(tip)
    w.setAccessibleName(tip)
    return w

class Photo(Viewer):
    activated=Signal()
    moved=Signal()
    thirds=False
    def mousePressEvent(self,e):
        self.activated.emit()
        super().mousePressEvent(e)
    def wheelEvent(self,e):
        self.activated.emit()
        super().wheelEvent(e)
    def mouseMoveEvent(self,e):
        super().mouseMoveEvent(e)
        if self.drag:self.moved.emit()
    def change(self,native,pos=None):
        super().change(native,pos)
        if not native:self.moved.emit()
    def zoom_to(self,ratio,pos=None):
        super().zoom_to(ratio,pos)
        self.moved.emit()
    def match(self,source):
        if source.native:
            super().zoom_to(source.ratio)
            self.center=QPointF(source.center)
            self.update()
        else:super().change(False)
    def paintEvent(self,e):
        super().paintEvent(e)
        if self.thirds and self.frame:
            rect=self.target(self.frame[0])
            with QPainter(self) as p:
                p.scale(1/self.devicePixelRatioF(),1/self.devicePixelRatioF())
                p.setRenderHint(QPainter.Antialiasing)
                xs=[rect.x()+rect.width()*t for t in (1/3,2/3)]
                ys=[rect.y()+rect.height()*t for t in (1/3,2/3)]
                for pen in (QPen(QColor(0,0,0,80),2),QPen(QColor(245,242,234,175),1)):
                    p.setPen(pen)
                    for x in xs:
                        p.drawLine(QLineF(x,rect.top(),x,rect.bottom()))
                        for y in ys:p.drawEllipse(QPointF(x,y),3.5,3.5)
                    for y in ys:p.drawLine(QLineF(rect.left(),y,rect.right(),y))

class Strip(QWidget):
    """Load only visible thumbnails, with a single worker and a shared cache."""
    def __init__(self,desk):
        super().__init__()
        self.desk=desk
        self.offset=0
        self.worker=ThumbReader(self)
        self.worker.finished.connect(self.ready)
        self.busy=self.closed=False
        self.failed=set()
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tr('单击更换照片，滚轮浏览底片'))
        self.set_size(max(62,min(104,round(desk.height()*.10))))
    def stop(self):
        self.closed=True
        self.worker.requestInterruption()
        self.worker.wait()
        self.worker.image=None
    def set_size(self,n):
        self.pitch=round(n*1.5)+10
        self.setFixedHeight(n+10)
        self.reveal()
    def reveal(self):
        count=self.width()//self.pitch
        self.offset=max(0,min(self.desk.k-count//2,self.desk.main.grid.count()-count))
        self.update()
    def resizeEvent(self,e):
        self.reveal()
    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton:self.desk.choose(self.offset+int(e.position().x()//self.pitch))
    def wheelEvent(self,e):
        delta=e.angleDelta().y() or e.angleDelta().x() or e.pixelDelta().y()
        stop=max(0,self.desk.main.grid.count()-self.width()//self.pitch)
        self.offset=max(0,min(stop,self.offset+(-1 if delta>0 else 1)))
        self.update()
    def ready(self):
        self.worker.wait()
        self.busy=False
        if self.closed:return
        _,_,path,key,_=self.worker.task
        img,self.worker.image=self.worker.image,None
        if img is not None and not img.isNull():QPixmapCache.insert(key,QPixmap.fromImage(img))
        else:self.failed.add(path)
        self.update()
    def paintEvent(self,e):
        if self.closed:return
        d=self.desk
        g=d.main.grid
        c=studio.current()
        contrast=QColor(c.bg)
        with QPainter(self) as p:
            p.setRenderHints(QPainter.SmoothPixmapTransform|QPainter.Antialiasing|QPainter.TextAntialiasing)
            p.setFont(text_font(13))
            for j in range(self.offset,min(g.count(),self.offset+1+self.width()//self.pitch)):
                item=g.item(j)
                path=item.data(Qt.UserRole)
                rec=d.main.data[path]
                r=QRect((j-self.offset)*self.pitch+3,6,self.pitch-10,self.height()-10)
                pm=QPixmapCache.find(rec['hash'])
                frame=QPainterPath()
                frame.addRect(QRectF(r))
                p.save()
                p.setClipPath(frame)
                p.fillRect(r,QColor(c.canvas))
                if pm is not None:
                    src=QRect(QPoint(),r.size().scaled(pm.size(),Qt.KeepAspectRatio))
                    src.moveCenter(pm.rect().center())
                    p.drawPixmap(r,pm,src)
                elif not self.busy and path not in self.failed:
                    self.busy=True
                    self.worker.task=(0,j,path,rec['hash'],QSize(360,320))
                    self.worker.start()
                if j not in d.pair:
                    p.fillRect(r,QColor(9,9,8,95) if d.dark else QColor(245,242,234,72))
                p.restore()
                if j in d.pair:
                    side=d.pair.index(j)
                    color=QColor(c.accent if side or not d.compare else c.compare_a)
                    p.setPen(QPen(color,1.5))
                    p.setBrush(Qt.NoBrush)
                    p.drawRect(r.adjusted(-2,-2,2,2))
                    if d.compare:
                        badge=QRect(r.x()+4,r.y()+4,20,20)
                        p.setPen(Qt.NoPen)
                        p.setBrush(color)
                        p.drawRect(badge)
                        p.setPen(contrast if side else QColor(c.bg))
                        p.drawText(badge,Qt.AlignCenter,'AB'[side])
                else:
                    p.setPen(QColor(c.line))
                    p.setBrush(Qt.NoBrush)
                    p.drawPath(frame)
                if item.isSelected() or (rec.get('best') and not d.compare):
                    checked=item.isSelected()
                    badge=QRect(r.right()-24 if checked else r.x()+4,r.y()+4,20,20)
                    p.setPen(Qt.NoPen)
                    fill=QColor(c.accent if checked else c.badge_bg)
                    if not checked:fill.setAlpha(225)
                    p.setBrush(fill)
                    p.drawRect(badge)
                    p.setPen(contrast if checked else QColor(c.star))
                    p.drawText(badge,Qt.AlignCenter,'✓' if checked else tr('荐'))

class Pane:
    def __init__(self,d,side):
        self.d=d
        self.side=side
        self.photo=Photo()
        self.photo.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.photo.backdrop=d.bg
        self.photo.dark=d.dark
        self.photo.activated.connect(lambda:d.activate(side))
        self.photo.moved.connect(lambda:d.link(side))
        self.photo.scaleChanged.connect(lambda value:d.show_scale(side,value))
        self.file=label('','filename',True)
        self.stars=ratings.StarBar(25 if d.compare else 32,d.ink if d.dark else None)
        self.stars.setFixedWidth(195 if d.compare else 228)
        self.stars.changed.connect(self.rate)
        self.check=button('',self.toggle,'pick')
        self.check.setCheckable(True)
        self.score=button('',self.review,'score',tr('查看解读与复评'))
        self.scale=label('','muted')
        if d.compare:
            self.file.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
            self.title=button(tr('参考片') if not side else tr('候选片'),lambda:d.activate(side),'pane',
                              tr('参考片保持固定，点击交换位置可更换参考片') if not side else tr('用方向键或下方底片更换候选片'))
            if not side:self.title.setIcon(studio.icon('lock',studio.current().mute))
            self.title.setCheckable(True)
            self.layout=line(line(label('AB'[side],'letterB' if side else 'letterA'),self.title,self.file),self.photo,
                             line(self.stars,self.score,1,self.scale,self.check),vertical=True,gap=10)
            self.layout.setStretch(1,1)
            self.layout.itemAt(0).layout().setStretch(2,1)
            self.photo.status.connect(self.status)
    def status(self,text):
        self.file.setToolTip(self.photo.path+'\n'+text)
        if tr('无法') in text:self.scale.setText(tr('读取失败'))
    def item(self):
        return self.d.main.grid.item(self.d.pair[self.side])
    def record(self):
        return self.d.main.data[self.item().data(Qt.UserRole)]
    def refresh(self):
        rec=self.record()
        path=rec['path']
        self.file.setText(self.file.fontMetrics().elidedText(Path(path).name,Qt.ElideMiddle,300 if self.d.compare else 165))
        self.file.setToolTip(path)
        self.check.setChecked(self.item().isSelected())
        self.check.setText(tr('✓  已勾选') if self.item().isSelected() else tr('○  勾选'))
        self.stars.setValue(self.d.main.ratings.get(rec))
        self.score.setText(tr('评分   ')+tr(A.text(rec)))
        self.score.setEnabled(not rec.get('pending'))
        if path!=self.photo.path:self.photo.open(rec)
    def toggle(self):
        self.d.activate(self.side)
        item=self.item()
        item.setSelected(not item.isSelected())
        self.d.refresh()
    def rate(self,value):
        self.d.activate(self.side)
        self.d.main.rate(self.record()['path'],value)
        self.refresh()
    def review(self):
        self.d.activate(self.side)
        rec=self.record()
        dlg=J.Review(self.d.window(),rec)
        if dlg.exec()==QDialog.Accepted:
            self.d.main.set_score(rec,dlg.record)
            self.d.refresh()
        dlg.deleteLater()

class Desk(WorkspaceWindow,QDialog):
    def __init__(self,main,k,mode,pair=None,state=None,embedded=False):
        super().__init__(main)
        self.embedded=embedded
        if embedded:
            self.unified=False
            self.setWindowFlags(Qt.Widget)
        self.main=main
        self.state=state if state is not None else {}
        self.mode=mode
        self.compare=mode=='compare'
        self.pair=list(pair or initial_pair(main,k)) if self.compare else [k]
        self.active=self.state.get('active',1) if self.compare else 0
        self.k=self.pair[self.active]
        self.dark=main.dark
        self.closed=False
        self.next_mode='grid'
        self.library=main.page==2
        c=studio.Colors(self.dark)
        self.bg=c.canvas
        self.ink=c.ink
        self.accent=c.accent
        self.setWindowTitle(tr('择影  ·  ')+(tr('对比') if self.compare else tr('单张')))
        if not embedded:
            # Create the custom frame before copying the workspace size, otherwise
            # Windows adds the reclaimed caption height on every view switch.
            if self.unified:self.winId()
            self.resize(main.size())
            self.setMinimumSize(960,620)
        self.panes=[Pane(self,j) for j in range(len(self.pair))]
        self.strip=Strip(self)
        self.count=label('','muted')
        self.position=label('','position')
        self.position.setProperty('mono',True)
        self.add=button(tr('返回精选库') if self.library else tr('加入精选库'),self.accept if self.library else self.collect,'primary')
        self.minus=button('−',lambda:self.current().adjust(-1),'step',tr('缩小 1 个百分点'))
        self.plus=button('＋',lambda:self.current().adjust(1),'step',tr('放大 1 个百分点'))
        for b in [self.minus,self.plus]:b.setAutoRepeat(True)
        self.fit=button(tr('适屏'),lambda:self.current().change(False),'fit')
        self.mirrors={}
        content=self.comparison() if self.compare else self.single()
        if embedded:
            self.bar=main.bar
            self.compare_button=main.compare
            self.body=frame(line(content,vertical=True,gap=0),'desk')
        else:
            self.bar=self.header()
            self.body=frame(line(self.bar,content,vertical=True,gap=0),'desk')
            self.body.layout().setStretch(1,1)
        if not self.compare:
            self.photo=self.current()
            self.info=self.total
            self.stars=self.panes[0].stars
            self.slider=self.zoom_slider
            self.detail=self.status
        self.body.setFocusPolicy(Qt.StrongFocus)
        self.body.setFocus()
        self.setLayout(line(self.body))
        for b in self.findChildren(QPushButton):b.setAutoDefault(False)
        self._shortcuts=[]
        def bind(key,fn):
            self._shortcuts.append(QShortcut(QKeySequence(key),self,activated=fn))
        if embedded:bind(Qt.Key_Escape,lambda:self.switch('grid'))
        for key,fn in [('Left',lambda:self.step(-1)),('Right',lambda:self.step(1)),
                       ('Space',lambda:self.panes[self.active].toggle()),
                       ('Z',lambda:self.current().change(not self.current().native)),
                       ('F11',self.fullscreen),('-',self.minus.click),('=',self.plus.click),('+',self.plus.click)]:
            bind(key,fn)
        for n in range(6):
            bind(str(n),lambda v=n:self.panes[self.active].rate(v*2))
        self.refresh()
    def header(self):
        modes=[button(t,lambda m=m:self.switch(m)) for t,m in ((tr('网格'),'grid'),(tr('单张'),'single'),(tr('对比'),'compare'))]
        self.compare_button=modes[-1]

        nav=[button(t,lambda m=m:self.switch(m)) for t,m in ((tr('导入'),'home'),(tr('选片'),'pick' if self.library else 'grid'),(tr('精选库'),'library'))]
        theme=studio.tool(button('',lambda:self.switch('theme')),'theme',tr('切换浅色') if self.dark else tr('切换深色'))
        keys=studio.tool(button('',self.shortcuts),'keys',tr('快捷键'))
        full=studio.tool(button('',self.fullscreen),'full',tr('全屏  F11'))
        header=studio.Header(self,nav,[theme,keys,full],modes,self.mode)
        nav[2 if self.library else 1].setChecked(True)
        return header
    @property
    def it(self):
        return self.panes[self.active].item()
    def pick(self):
        self.panes[self.active].toggle()
    def rate(self,value):
        self.panes[self.active].rate(value)
    def comparison(self):
        pair=line(*(p.layout for p in self.panes),gap=20)
        for j in range(2):pair.setStretch(j,1)
        self.linked=button(tr('同步缩放'),self.toggle_link,'sync',tr('同时缩放和拖动两张照片'))
        self.linked.setCheckable(True)
        self.linked.setChecked(self.state.get('link',True))
        self.toggle_link()
        swap=button(tr('交换位置'),self.swap)
        swap.setIcon(studio.icon('swap',studio.current().mute))
        tools=line(self.position,button('←',lambda:self.step(-1)),button('→',lambda:self.step(1)),1,
                   swap,self.linked,self.minus,self.fit,self.plus,1,self.count,self.add,
                   pad=(0,12,0,4))
        work=line(pair,frame(tools,'order'),self.strip,vertical=True,gap=12,pad=(24,16,24,18))
        work.setStretch(0,1)
        return frame(work)
    def mirror(self,source,width):
        cb=Choice()
        cb.setObjectName('inline')
        cb.setFixedWidth(width)
        for j in range(source.count()):cb.addItem(source.itemText(j))
        cb.setCurrentIndex(source.currentIndex())
        cb.currentIndexChanged.connect(lambda index:self.modify(source.setCurrentIndex,index))
        self.mirrors[source]=cb
        return cb
    def single(self):
        p=self.panes[0]
        m=self.main
        self.zoom=button('—',self.enter_zoom,'',tr('输入精确百分比'))
        self.zoom.setProperty('mono',True)
        self.zoom.setFixedWidth(68)
        self.zoom_slider=slider(0,1600,0,tr('缩放比例'))
        self.zoom_slider.setMaximumWidth(152)
        self.zoom_slider.setMinimumWidth(42)
        self.zoom_slider.valueChanged.connect(lambda n:p.photo.zoom_to(.01*800**(n/1600)))
        thirds=studio.tool(button('',self.thirds),'thirds',tr('显示三分辅助线'))
        thirds.setIcon(studio.icon('thirds',studio.current().mute))
        thirds.setCheckable(True)
        self.folder=label('','muted',True)
        self.folder.setMaximumWidth(176)
        self.folder.setFixedHeight(26)
        zoom_options=button('',lambda:self.scale_menu(QPoint(0,self.fit.height())),'tool',tr('选择原始像素或交付尺寸'))
        zoom_options.setIcon(studio.icon('down',studio.current().mute))
        zoom_options.setIconSize(QSize(16,16))
        zoom_options.setStyleSheet('padding:0')
        zoom_options.setFixedWidth(18)
        self.fit.setToolTip(tr('适应窗口'))
        tools=line(self.folder,self.mirror(m.format_filter,120),self.mirror(m.genre_filter,116),1,
                   self.minus,self.zoom_slider,self.plus,self.zoom,self.fit,zoom_options,thirds,gap=3,pad=(18,7,16,5))
        tools.setStretch(0,2)
        back=button('‹',lambda:self.step(-1),'prev',tr('上一张'))
        forward=button('›',lambda:self.step(1),'prev',tr('下一张'))
        for b in (back,forward):b.setFixedSize(32,32)
        stage=line(back,p.photo,forward,pad=(16,0,16,0))
        stage.setStretch(1,1)
        self.badge=label(tr('推荐'),'badgePill')
        meta=line(p.check,p.file,self.badge,1,p.stars,1,self.position,pad=(12,4,20,6))
        meta.setStretch(1,2)
        meta.setStretch(5,3)
        width=slider(50,136,self.strip.height()-10,tr('缩略图尺寸'))
        width.setFixedWidth(82)
        width.valueChanged.connect(self.strip.set_size)
        filters=line(self.mirror(m.stars_filter if self.library else m.filter,124),self.mirror(m.sort_by,124),1,label(tr('缩略图'),'muted'),width,
                     button('‹',back.click,'step'),button('›',forward.click,'step'))
        film=frame(line(filters,self.strip,vertical=True,pad=(16,3,16,12),gap=2),'film')
        film.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Fixed)
        stage_frame=frame(stage)
        stage_frame.setStyleSheet('QFrame{background:'+self.bg+'}')
        canvas=line(tools,stage_frame,meta,film,vertical=True,gap=0)
        canvas.setStretch(1,1)
        p.file.setMaximumWidth(175)
        return frame(line(canvas,self.inspector(p),gap=0))

    def inspector(self,p):
        self.hist=Histogram()
        self.hist.plot.dark=self.dark
        self.hist.setFixedHeight(193)
        for b in self.hist.buttons.values():
            b.setAutoDefault(False)

        p.photo.histogram.connect(self.hist.set_stats)
        p.photo.probe.connect(self.hist.sample)
        self.capture=CaptureInfo()
        p.photo.capture.connect(self.capture.display)
        self.status=label('','muted',True)
        self.ext=label('','muted')
        self.ext.setProperty('mono',True)
        p.photo.status.connect(self.status.setText)
        def group(*items):
            return frame(line(*items,vertical=True,gap=7,pad=(14,10,14,10)),'group')
        capture=group(self.capture,line(self.status,self.ext))
        self.total=label('','total')
        self.subject=label('','muted',True)
        self.subject.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        self.parts=[]
        scores=QGridLayout()
        scores.setHorizontalSpacing(9)
        scores.setVerticalSpacing(4)
        for j,name in enumerate(A.NAMES):
            bar=QProgressBar()
            bar.setTextVisible(False)
            bar.setRange(0,4*A.WEIGHTS[j])
            bar.setFixedHeight(2)
            val=label()
            val.setProperty('mono',True)
            scores.addWidget(label(tr(name),'field'),j,0)
            scores.addWidget(bar,j,1)
            scores.addWidget(val,j,2,Qt.AlignRight)
            self.parts.append((bar,val))
        scores.setColumnStretch(1,1)
        self.details=button(tr('解读与复评  ↗'),p.review,'link')
        score_note=label(tr('评分仅作辅助参考，非作品优劣评判标准'),'muted')
        score_note.setWordWrap(True)
        score=group(line(label(tr('作品评分'),'headline'),1,self.details),
                    line(self.total,self.subject),scores,score_note)
        self.points=label()
        self.points.setProperty('mono',True)
        threshold=slider(0,100,self.main.points.value(),tr('选片严格度'))
        threshold.setTracking(False)
        threshold.sliderMoved.connect(lambda n:self.points.setText(tr('{0} 分').format(n)))
        threshold.valueChanged.connect(lambda n:self.modify(self.main.points.setValue,n))
        rules=group(label(tr('推荐条件'),'headline'),line(label(tr('严格度'),'muted'),threshold,self.points),
                    line(label(tr('相似组推荐上限'),'muted'),1,self.mirror(self.main.cap,134)))
        panel=frame(line(frame(line(self.hist,pad=(14,10,14,10))),capture,score,rules,1,vertical=True,gap=0),'panel')
        rules.setVisible(not self.library)
        scroll=self.sidebar=QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(panel)
        scroll.viewport().setAutoFillBackground(False)
        panel.setAutoFillBackground(False)
        self.clear=button(tr('清空'),lambda:self.modify(self.main.clear_checks))
        footer=group(line(self.count,1,self.clear),self.add)
        rail=frame(line(scroll,footer,vertical=True,gap=0),'rail')
        rail.setFixedWidth(max(310,min(400,round(self.width()*.218))))
        self.rail=rail
        return rail
    def scale_menu(self,point):
        menu=QMenu(self)
        menu.addAction(tr('适应窗口'),lambda:self.current().change(False))
        menu.addAction(tr('原始像素   100%'),lambda:self.current().change(True))
        menu.addAction(tr('交付尺寸'),self.target_view)
        menu.exec(self.fit.mapToGlobal(point))
        menu.deleteLater()
    def target_view(self):
        size=self.current().source
        if size.isValid():self.current().zoom_to(self.main.task['target']/max(size.width(),size.height()))
    def update_info(self,rec):
        path=Path(rec['path'])
        self.folder.setText(self.folder.fontMetrics().elidedText(path.parent.name,Qt.ElideMiddle,168))
        self.folder.setToolTip(str(path.parent))
        if self.ext.property('file')!=str(path):
            self.ext.setProperty('file',str(path))
            try:size=f'  ·  {path.stat().st_size/1048576:.1f} MB'
            except OSError:size=''
            self.ext.setText(path.suffix[1:].upper()+size)
        self.total.setText(tr(A.text(rec)))
        self.total.setStyleSheet('font-size:18px;font-style:normal' if len(tr(A.text(rec)))>7 else '')
        self.subject.setText(self.subject.fontMetrics().elidedText(genre_title(rec),Qt.ElideRight,145))
        self.subject.setToolTip(genre_title(rec))
        self.details.setToolTip(notes.short_note(rec))
        self.details.setEnabled(not rec.get('pending'))
        for (bar,val),number in zip(self.parts,rec.get('parts') or [None]*6):
            bar.setValue(round((number or 0)*4))
            val.setText(tr('待评') if number is None else f'{number:g}')
        self.badge.setVisible(bool(rec.get('best')))
        self.points.setText(tr('{0} 分').format(self.main.points.value()))
        self.clear.setEnabled(bool(self.main.grid.selectedItems() if self.library else self.main.marked))
        for source,cb in self.mirrors.items():
            with QSignalBlocker(cb):cb.setCurrentIndex(source.currentIndex())
            cb.setToolTip(source.currentText())
            cb.setEnabled(source.isEnabled())
    def modify(self,fn,*args):
        path=self.current().path
        fn(*args)
        g=self.main.grid
        if not g.count():
            self.accept()
            return
        self.pair[0]=next((j for j in range(g.count()) if g.item(j).data(Qt.UserRole)==path),0)
        self.refresh()
    def activate(self,side):
        self.active=side
        self.k=self.pair[side]
        if self.compare:
            for j,p in enumerate(self.panes):p.title.setChecked(j==side)
    def refresh(self):
        self.activate(self.active)
        for p in self.panes:p.refresh()
        visible=len(self.main.grid.selectedItems())
        n=visible if self.library else len(self.main.marked)
        hidden=n-visible
        self.count.setText(tr('已勾选  {0} 张').format(n)+(tr('（含隐藏 {0} 张）').format(hidden) if hidden else ''))
        self.add.setEnabled(self.library or n>0)
        self.position.setText(f'{self.pair[-1]+1}   /   {self.main.grid.count()}')
        self.compare_button.setEnabled(self.main.grid.count()>1)
        if not self.compare:self.update_info(self.panes[0].record())
        self.strip.reveal()
    def choose(self,j):
        if not 0<=j<self.main.grid.count():return
        if self.compare and j==self.pair[0]:
            self.activate(0)
            return
        self.pair[-1]=j
        self.active=len(self.pair)-1
        self.refresh()
    def step(self,delta):
        n=self.main.grid.count()
        if not n:return
        j=(self.pair[-1]+delta)%n
        if self.compare and j==self.pair[0]:j=(j+delta)%n
        self.choose(j)
    def swap(self):
        self.pair.reverse()
        self.active=1
        self.refresh()
    def toggle_link(self):
        self.linked.setText(tr('✓  同步缩放') if self.linked.isChecked() else tr('○  同步缩放'))
        self.link(self.active)
    def link(self,side):
        if self.compare and self.linked.isChecked():
            self.panes[1-side].photo.match(self.panes[side].photo)
    def current(self):return self.panes[self.active].photo
    def show_scale(self,side,value):
        text=f'{value*100:.1f}%' if value else '—'
        if self.compare:self.panes[side].scale.setText(text)
        else:
            self.zoom.setText(text)
            with QSignalBlocker(self.zoom_slider):
                self.zoom_slider.setValue(round(1600*math.log(max(1.,value*100),800)))
    def enter_zoom(self):
        value,ok=QInputDialog.getDouble(self.window(),tr('精确缩放'),tr('缩放比例（%）'),max(1.,self.current().scale()*100),1.,800.,1)
        self.window().activateWindow()
        self.current().setFocus()
        if ok:self.current().zoom_to(value/100)
    def thirds(self):
        p=self.current()
        p.thirds=not p.thirds
        p.update()
    def collect(self):
        self.main.destinations(True)
        if self.main.page==2:self.accept()
    def shortcuts(self):
        QMessageBox.information(self.window() if self.embedded else self.main,tr('选片快捷键'),tr('← →    切换照片或候选片 B\n空格    勾选当前照片\n1 ~ 5    评星，0 清除\nZ    原始像素 / 适屏\n+  −    微调缩放\nF11    全屏\nEsc    返回网格\n\n对比时，点击照片选定操作侧。交换位置可更换参考片。'))
    def fullscreen(self):
        if self.embedded:
            if self.main.isFullScreen():
                self.main.restore_fullscreen()
            else:
                self.main._pre_full_maximized=self.main.isMaximized()
                self.main.showFullScreen()
                self.bar.sync_controls()
        elif self.isFullScreen():self.showNormal()
        else:self.showFullScreen()
    def switch(self,mode):
        if self.closed or mode==self.mode:return
        if self.library and mode=='library':mode='grid'
        self.next_mode=mode
        self.accept()
    def accept(self):
        if not self.embedded:return super().accept()
        if not self.closed:self.main.finish_view(self.next_mode,self)
    def reject(self):
        if not self.embedded:return super().reject()
        if not self.closed:self.main.finish_view(self.next_mode,self)
    def resizeEvent(self,e):
        super().resizeEvent(e)
        if hasattr(self,'rail'):
            self.rail.setFixedWidth(max(310,min(400,round(self.width()*.218))))
            self.folder.setVisible(self.width()>=1090)
            self.zoom_slider.setMaximumWidth(104 if self.width()<1090 else 152)
    def shutdown(self):
        if self.closed:return
        self.closed=True
        for sc in self._shortcuts:sc.setEnabled(False)
        if self.compare:self.state.update(active=self.active,link=self.linked.isChecked())
        self.strip.stop()
        for p in self.panes:p.photo.clear()
    def done(self,result):
        self.shutdown()
        super().done(result)

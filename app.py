import sys,json,os,traceback
from pathlib import Path
import localvision as V
if __name__=='__main__' and '--local-ai' in sys.argv:sys.exit(V.worker())
from languages import tr
from version import VERSION, COPYRIGHT
import semantics as S
from typography import text_font,serif_font,mono_font,register_windows_fonts
from paper import Choice,Number,InkButton,DiamondCheckBox,blend,diamond
from collections import Counter
from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
from brand import window_icon
import languages as lang
from languages import guide
import reports
import storage
import engine as E
import curation as C
import desk,studio
import ratings
import assessment as A
import judging as J
import library as L
from thumbnails import ThumbReader

from paper import Landing
from studio import Header,theme
from winframe import WorkspaceWindow

def label(t,name=''):
    l=QLabel(t);l.setObjectName(name);l.setTextFormat(Qt.PlainText);return l
def btn(t,cb,name=''):
    b=(InkButton if name=='primary' else QPushButton)(t);b.setObjectName(name);b.setCursor(Qt.PointingHandCursor);b.clicked.connect(lambda:cb());return b
def box(parent=None,h=False,m=0,g=12):
    l=(QHBoxLayout if h else QVBoxLayout)(parent)
    l.setContentsMargins(m,m,m,m);l.setSpacing(g);return l
def row(l,*items):
    for i in items:
        if type(i)==int:l.addStretch(i)
        elif isinstance(i,QLayout):l.addLayout(i)
        else:l.addWidget(i)
    return l
def notice(parent,title,msg,details=''):
    d=QMessageBox(parent);d.setWindowTitle(title);d.setTextFormat(Qt.PlainText);d.setText(msg)
    if details:d.setDetailedText(details)
    d.exec()

def write_catalog(data,albums,task=None):
    temp=STATE.with_suffix('.tmp')
    with temp.open('w',encoding='utf8') as stream:
        # Encode one record at a time with the C encoder, retaining the v5 JSON format.
        encode=json.JSONEncoder(ensure_ascii=False,separators=(',',':')).encode
        stream.write('{"data":{')
        for n,(path,record) in enumerate(data.items()):
            if n:stream.write(',')
            stream.write(encode(path))
            stream.write(':')
            stream.write(encode(record))
        stream.write('},"albums":'+encode(albums)+',"group_version":'+str(C.VERSION)+',"task":'+encode(task or A.TASK)+'}')
    temp.replace(STATE)

class Job(QThread):
    progress=Signal(str,int,int)
    result=Signal(object,object)
    def __init__(self,work,dest=None,records=None,albums=(),minimum=C.DEFAULT_MINIMUM,limit=C.DEFAULT_LIMIT,upgrade=False,include_copies=False,task=None):
        super().__init__();self.work=work;self.dest=dest;self.records=records or {}
        self.albums=list(albums)
        self.minimum=minimum
        self.limit=limit
        self.include_copies=include_copies
        self.upgrade=upgrade
        self.task=task or A.TASK
        self.merged=None
    def run(self):
        ok=[];bad=[]
        vision=V.Session()
        try:
            if self.dest: files=self.work
            else:
                known={(i['hash'],Path(i['path']).suffix.casefold()):i for i in self.records.values()}
                files={}
                def add(p):
                    if p.suffix.lower()[1:] in E.EXT: files[p.absolute()]=1
                self.progress.emit(tr('正在查找照片'),0,0)
                for p in self.work:
                    if self.isInterruptionRequested():break
                    if p.is_dir():
                        for base,dirs,names in os.walk(p,onerror=lambda e:bad.append(str(e))):
                            if self.isInterruptionRequested():break
                            isjunction=getattr(os.path,'isjunction',lambda path:False)
                            dirs[:]=[d for d in dirs if Path(base,d)!=CACHE and not isjunction(Path(base,d))]
                            if Path(base)==CACHE:continue
                            for name in sorted(names):add(Path(base,name))
                    elif p.is_file(): add(p)
            for k,f in enumerate(files):
                if self.isInterruptionRequested():break
                name=f['path'] if self.dest else str(f)
                self.progress.emit((tr('正在复制并校验  ') if self.dest else tr('正在本机分析画面与题材  '))+Path(name).name,k,len(files))
                try:ok.append(E.export(f,self.dest) if self.dest else E.inspect(f,CACHE,known,self.task,vision,defer=True))
                except Exception as e:
                    bad.append(f'{name}  ·  {e}')
                    if not self.dest:
                        try:ok.append(E.failed_record(f,self.task,str(e)))
                        except OSError:pass
            if not self.dest:
                vision.flush()
                known.clear()
                changes=[]
                for i in ok:
                    old=self.records.get(i['path'],{})
                    if old is i:continue
                    if old.get('hash')==i['hash']:
                        if not old.get('pending') and not i.get('pending') and (not i.get('ai') or i['ai']==old.get('ai')):continue
                        i.update({k:old[k] for k in ('album','also','review','legacy_manual') if k in old})
                    changes.append(i)
                if changes or self.upgrade:
                    self.progress.emit(tr('正在归类相似照片'),0,0)
                    # Never mutate visible records or transfer selection to a replaced file.
                    merged={p:i.copy() for p,i in self.records.items()}
                    replaced=[merged[i['path']] for i in changes if i['path'] in merged and merged[i['path']]['hash']!=i['hash']]
                    if replaced:J.archive(STATE.parent,replaced,'导入新版本')
                    merged.update((i['path'],i) for i in changes)
                    if self.upgrade:
                        J.archive(STATE.parent,self.records.values(),'评审条件或规则变更')
                        for k,i in enumerate(merged.values()):
                            self.progress.emit(tr('正在更新离线评分'),k,len(merged))
                            if self.isInterruptionRequested():
                                if 'metrics' not in i or i.get('task')!=self.task:
                                    i.update(task=self.task,pending=True,decode_error='更新中止，请重新导入')
                                continue
                            E.upgrade_record(i,self.task)
                            E.enrich(i,vision)
                    vision.close()
                    groups=E.group(list(merged.values()),self.minimum,self.limit,self.include_copies)
                    ordered={i['path']:i for g in groups for i in g}
                    self.progress.emit(tr('正在保存选片记录'),0,0)
                    write_catalog(ordered,self.albums,self.task)
                    self.merged=ordered
        except Exception as e:
            if not self.dest:ok.clear()
            bad.append(str(e))
        finally:
            vision.close()
            self.ai_error=vision.error
        self.result.emit(ok,bad)

class Card(QStyledItemDelegate):
    def sizeHint(self,o,idx):
        size=self.parent().gridSize()
        return size if size.isValid() else QSize(240,240)
    def paint(self,p,o,idx):
        i=self.parent().records[idx.data(Qt.UserRole)]
        dark=getattr(self.parent(),'dark',False)
        def tone(light,night):return night if dark else light
        r=o.rect.adjusted(5,5,-5,-5)
        on=bool(o.state & QStyle.State_Selected)
        hover=self.parent().hover_progress(idx.row())
        p.save();p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform|QPainter.TextAntialiasing)
        c=studio._PALETTES[bool(dark)]
        p.translate(0,-3*hover)
        if hover:
            for pad in range(4,0,-1):
                p.fillRect(r.adjusted(-pad,2,pad,pad+3),QColor(12,11,9,round(hover*(10 if dark else 5))))
        p.setBrush(QColor(c.select if on else c.card))
        p.setPen(QPen(blend(c.line,c.brass,1. if on else hover),1.5 if on else 1))
        p.drawRect(r)
        area=r.adjusted(6,6,-6,-86)
        frame=QPainterPath()
        frame.addRect(QRectF(area))
        p.save()
        p.setClipPath(frame,Qt.IntersectClip)
        key=i['hash']
        pm=QPixmapCache.find(key)
        grid=self.parent()
        if pm is None and i['path'] not in grid.failed:
            grid.request_thumb(idx.row(),i,area.size()*p.device().devicePixelRatioF())
        p.fillRect(area,QColor(c.canvas))
        if pm is not None and not pm.isNull():
            target=QRect(QPoint(),pm.size().scaled(area.size(),Qt.KeepAspectRatio));target.moveCenter(area.center())
            p.translate(area.center())
            scale=1+.032*hover
            p.scale(scale,scale)
            p.translate(-area.center())
            p.drawPixmap(target,pm)
        else:
            p.setPen(QColor(c.mute));p.drawText(area,Qt.AlignCenter,tr('请检查原片位置') if i['path'] in grid.failed else tr('读取中…'))
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255,255,255,16) if dark else QColor(25,24,22,20),1))
        p.drawPath(frame)
        if i['best'] or i['dup']:
            p.setFont(text_font(12))
            label=(tr('推荐 · 副本') if i['dup'] else tr('推荐')) if i['best'] else tr('重复')
            dot=12
            a=QRect(area.x()+7,area.y()+7,p.fontMetrics().horizontalAdvance(label)+16+dot,21)
            bg=QColor(c.badge_bg)
            bg.setAlpha(218)
            p.setBrush(bg)
            p.setPen(QColor(255,255,255,36))
            p.drawRect(a)
            diamond(p,QPointF(a.x()+10,a.y()+10.5),5,'#dec99e')
            p.setPen(QColor('#f5f2ea'))
            p.drawText(a.adjusted(dot,0,0,0),Qt.AlignCenter,label)
        p.setFont(text_font(14))
        a=QRect(area.right()-27,area.y()+7,21,21)
        p.setPen(Qt.NoPen if on else QPen(QColor(245,242,234,245 if hover else 180),1.25))
        p.setBrush(QColor(c.brass) if on else QColor(14,14,13,130 if hover else 95))
        p.drawRect(a)
        if on:
            p.setPen(QPen(QColor(c.bg),2.1,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            origin=QPointF(a.topLeft())
            p.drawPolyline(QPolygonF([origin+QPointF(5,10.5),origin+QPointF(9,14.5),origin+QPointF(16.5,6.5)]))
        p.setPen(QColor(c.ink))
        score=(tr('暂 ') if i.get('status') in A.STATUS[1:3] else '')+tr(A.text(i))
        p.setFont(serif_font(19,italic=True))
        sw=p.fontMetrics().horizontalAdvance(score)
        p.setPen(QColor(c.accent if i['best'] or (i.get('score') or 0)>=90 else c.ink))
        p.drawText(r.right()-12-sw,r.bottom()-64,score)
        p.setFont(mono_font(12))
        p.setPen(blend(c.mute,c.ink,hover))
        name=p.fontMetrics().elidedText(Path(i['path']).name,Qt.ElideMiddle,max(0,r.width()-36-sw))
        p.drawText(QPointF(r.x()+12,r.bottom()-65-1.5*hover),name)
        if hover:
            p.save()
            p.setOpacity(hover)
            plate=QRect(area.x()+7,area.bottom()-24,43,18)
            p.fillRect(plate,QColor(c.badge_bg))
            p.setPen(QColor('#dec99e'))
            p.drawText(plate,Qt.AlignCenter,f'{idx.row()+1:03}')
            p.restore()
        p.setFont(text_font(12));p.setPen(QColor(c.mute))
        tag=((tr('第 ')+str(i['place'])+tr(' 名 · ')) if i.get('place') and getattr(grid,'ranking',False) else '')+tr(i.get('outcome',''))+(tr(' · 并列') if i.get('tied') else tr(' · 复评') if i.get('near') or i.get('weakness') else '')
        labels=[lang.file_type(C.kind(i))]
        if i['group']:labels.append(tr('组 {0:02}  /  {1} 张').format(i['group'], i['count']))
        if getattr(grid,'library',False):
            labels.append(('、' if lang.UI=='zh' else ', ').join(L.members(i)) or tr('未分类'))
        elif tag and (tag!=tr('常规未入选') or grid.ranking):
            labels.append(tag)
        labels.append(lang.genre_title(i))
        sub='  ·  '.join(labels)
        p.drawText(r.x()+12,r.bottom()-43,p.fontMetrics().elidedText(sub,Qt.ElideRight,r.width()-20))
        highlight=grid.starHover[1] if grid.starHover[0]==idx.row() else None
        p.translate(0,3*hover)
        ratings.draw(p,ratings.card_area(o.rect),24,grid.ratings.get(i),highlight,tone(None,c.ink))
        p.restore()

class Grid(QListWidget):
    rated=Signal(str,int)
    starHover=(-1,None)
    def __init__(self):
        super().__init__();self.setViewMode(QListView.IconMode);self.setMovement(QListView.Static)
        self.setResizeMode(QListView.Adjust);self.setSelectionMode(QAbstractItemView.MultiSelection)
        self.hover_row=-1
        self.lifts={}
        self.setItemDelegate(Card(self));self.setUniformItemSizes(True);self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel);self.setAcceptDrops(False)
        self.empty=label('','muted');self.empty.setParent(self.viewport());self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.reader=ThumbReader(self)
        self.reader.finished.connect(self.thumb_done)
        self.pending={}
        self.failed=set()
        self.generation=0
        self.active=False
        self.closed=False
        self.queue_timer=QTimer(self)
        self.queue_timer.setSingleShot(True)
        self.queue_timer.timeout.connect(self.next_thumb)
    def reset_thumbs(self):
        for a in self.lifts.values():
            a.stop()
            a.deleteLater()
        self.lifts.clear()
        self.hover_row=-1
        self.generation+=1
        self.pending.clear()
        self.failed.clear()
        self.queue_timer.stop()
    def stop_thumbs(self):
        self.closed=True
        self.reset_thumbs()
        self.reader.requestInterruption()
        self.reader.wait()
        self.reader.image=None
    def request_thumb(self,row,i,limit):
        if self.closed or limit.isEmpty():return
        task=(self.generation,row,i['path'],i['hash'],limit)
        if self.active and self.reader.task==task:return
        self.pending[row]=task
        if not self.active and not self.queue_timer.isActive():self.queue_timer.start(0)
    def next_thumb(self):
        if self.active or self.closed:return
        while self.pending:
            row=next(iter(self.pending))
            task=self.pending.pop(row)
            if not self.isVisible() or not 0<=row<self.count():continue
            rect=self.visualItemRect(self.item(row))
            if not rect.intersects(self.viewport().rect()):continue
            if QPixmapCache.find(task[3]) is not None:
                self.viewport().update(rect)
                continue
            self.active=True
            self.reader.task=task
            self.reader.start()
            break
    def thumb_done(self):
        self.reader.wait()
        self.active=False
        gen,row,path,key,limit=self.reader.task
        img,self.reader.image=self.reader.image,None
        if not self.closed and gen==self.generation and row<self.count() and self.item(row).data(Qt.UserRole)==path:
            if img is not None and not img.isNull():
                QPixmapCache.insert(key,QPixmap.fromImage(img))
            else:self.failed.add(path)
            self.viewport().update(self.visualItemRect(self.item(row)))
        self.next_thumb()
    def resizeEvent(self,e):
        super().resizeEvent(e);w=self.viewport().width()-12
        width=max(225,w//max(1,w//(232 if w<750 else 248)))
        self.setGridSize(QSize(width,int(width*.65)+104))
        self.empty.setGeometry(self.viewport().rect())
    def hover_progress(self,row):
        return self.lifts[row].currentValue() if row in self.lifts else 0.

    def hover_card(self,row):
        if row==self.hover_row:return
        previous=self.hover_row
        self.hover_row=row
        for k in (previous,row):
            if k<0:continue
            if k not in self.lifts:
                a=QVariantAnimation(self)
                a.setDuration(200)
                a.setEasingCurve(QEasingCurve.OutCubic)
                a.setStartValue(0.)
                a.setEndValue(1.)
                a.valueChanged.connect(lambda _,n=k:self.repaint_card(n))
                a.finished.connect(lambda n=k:self.release_card(n))
                self.lifts[k]=a
            a=self.lifts[k]
            start=a.currentValue()
            a.stop()
            a.setStartValue(start)
            a.setEndValue(float(k==row))
            a.start()

    def repaint_card(self,row):
        if row<self.count():self.viewport().update(self.visualItemRect(self.item(row)))

    def release_card(self,row):
        if row!=self.hover_row:self.lifts.pop(row).deleteLater()

    def starAt(self,e):
        pos=e.position().toPoint()
        it=self.itemAt(pos)
        if it is not None:
            val=ratings.hit(ratings.card_area(self.visualItemRect(it)),pos,24)
            if val is not None:return self.row(it),val
        return -1,None
    def highlight(self,target):
        if self.starHover==target:return
        previous=self.starHover[0]
        self.starHover=target
        self.viewport().setCursor(Qt.PointingHandCursor if target[0]>=0 else Qt.ArrowCursor)
        for k in (previous,target[0]):
            if 0<=k<self.count():self.viewport().update(self.visualItemRect(self.item(k)))
    def mouseMoveEvent(self,e):
        self.hover_card(self.indexAt(e.position().toPoint()).row())
        self.highlight(self.starAt(e))
        super().mouseMoveEvent(e)
    def leaveEvent(self,e):
        self.hover_card(-1)
        self.highlight((-1,None))
        super().leaveEvent(e)
    def scrollContentsBy(self,dx,dy):
        self.hover_card(-1)
        self.highlight((-1,None))
        super().scrollContentsBy(dx,dy)
    def mousePressEvent(self,e):
        k,val=self.starAt(e)
        if k>=0 and e.button()==Qt.LeftButton:
            self.highlight((-1,None))
            self.rated.emit(self.item(k).data(Qt.UserRole),val)
            e.accept()
            return
        if e.modifiers() & Qt.ShiftModifier and self.currentRow()>=0 and self.itemAt(e.pos()):
            a,b=sorted((self.currentRow(),self.row(self.itemAt(e.pos()))))
            span=QItemSelection(self.model().index(a,0),self.model().index(b,0))
            self.selectionModel().select(span,QItemSelectionModel.Select)
        else:super().mousePressEvent(e)
    def mouseDoubleClickEvent(self,e):
        if self.starAt(e)[0]>=0:return
        it=self.itemAt(e.pos())
        if it:
            it.setSelected(not it.isSelected())
            e.accept()
            QTimer.singleShot(0,lambda item=it:self.itemDoubleClicked.emit(item))

class Preview(desk.Desk):
    def __init__(self,main,start,state=None,embedded=False):
        super().__init__(main,start,'single',state=state,embedded=embedded)

class Main(WorkspaceWindow,QWidget):
    def __init__(self):
        super().__init__();self.setObjectName('root');self.setWindowTitle(tr('择影') + (' Lite' if V.LITE else ''))
        self.setMinimumSize(960,620);self.resize(1280,800);self.setAcceptDrops(True)
        self.data={};self.albums=[];self.job=None;self.page=0
        self.state_dir=STATE.parent
        self.task=A.TASK.copy()
        self.settings=STATE.parent/'recommend.json'
        minimum,limit=C.DEFAULT_MINIMUM,C.DEFAULT_LIMIT
        include_copies=False
        try:
            prefs=json.loads(self.settings.read_text(encoding='utf8'))
            minimum=max(0,min(100,int(prefs['minimum'])))
            limit=C.clamp_limit(prefs.get('limit'))
            include_copies=prefs.get('include_copies') is True
        except (OSError,KeyError,ValueError,TypeError,OverflowError):pass
        upgrade=False
        if STATE.exists():
            def compact(record):
                if isinstance(record.get('feature'),list):
                    record['feature']=E.packed(record['feature'])
                return record
            with STATE.open(encoding='utf8') as stream:
                s=json.load(stream,object_hook=compact)
            self.data=s['data'];self.albums=s['albums'];self.task=s.get('task',self.task)
            if self.task.get('category')!='通用':
                self.task=dict(self.task,category='通用')
                for i in self.data.values():
                    if i.get('task'):i['task']=dict(i['task'],category='通用')
            upgrade=bool(self.data) and (s.get('group_version')!=C.VERSION or any('rank' not in i or ('metrics' not in i and not i.get('pending')) for i in self.data.values()))
            if upgrade and len(self.data)<=6:
                J.archive(STATE.parent,self.data.values(),'升级前的评分')
                with V.Session() as vision:
                    for i in self.data.values():
                        E.upgrade_record(i,self.task)
                        E.enrich(i,vision)
                groups=E.group(list(self.data.values()),minimum,limit,include_copies)
                self.data={i['path']:i for g in groups for i in g}
                try:self.save()
                except OSError:pass  # Keep the old catalog intact and retry on next save.
                upgrade=False
            if not upgrade:C.recommend(self.data.values(),minimum,limit,include_copies)
        self.marked={}
        self.draft=STATE.parent/'checks.json'
        self.rebuilding=False
        self.desk=None
        self._view_state={}
        self._pre_full_maximized=False
        self._view_page=1
        self.in_preview=False
        self.rated_in_preview=False
        if self.draft.exists():
            try:
                saved=json.loads(self.draft.read_text(encoding='utf8'))
                self.marked={p:h for p,h in saved.items() if p in self.data and self.data[p]['hash']==h}
            except (OSError,ValueError,AttributeError):pass
        self.draft_timer=QTimer(self)
        self.draft_timer.setSingleShot(True)
        self.draft_timer.timeout.connect(self.save_checks)
        main=box(self,g=0)
        self.build_workspace(minimum,limit,include_copies)
        self.goto(0)
        if upgrade:self.start([],upgrade=True)

    def build_workspace(self,minimum,limit,include_copies):
        main=self.layout()
        self.setWindowTitle(tr('择影') + (' Lite' if V.LITE else ''))
        self.nav=[btn(t,lambda k=k:self.goto(k),'nav') for k,t in enumerate([tr('导入'),tr('选片'),tr('精选库')])]
        self.appearance=self.state_dir/'appearance.json'
        try:self.dark=json.loads(self.appearance.read_text('utf8')).get('dark') is True
        except (ValueError,OSError,AttributeError):self.dark=False
        self.single=btn(tr('单张'),lambda:self.open_view('single'))
        self.compare=btn(tr('对比'),lambda:self.open_view('compare'))
        self.compare.setToolTip(tr('对比两张勾选的照片，未勾选时从当前照片开始'))
        self.theme_button=studio.tool(btn('',self.toggle_theme),'theme',tr('切换外观'))
        self.more_button=more=studio.tool(QPushButton(),'more',tr('更多操作'))
        menu=QMenu(more)
        menu.addAction(tr('清除缓存'),self.purge)
        menu.addAction(tr('使用说明'),self.help)
        menu.addAction(tr('关于择影'),self.about)
        menu.addAction(tr('许可与隐私…'),self.documents)
        menu.addSeparator()
        menu.addAction(tr('立即备份'),self.make_backup)
        menu.addAction(tr('恢复备份…'),self.restore_backup)
        menu.addAction(tr('打开备份目录'),self.open_backups)
        menu.addAction(tr('打开数据目录'),lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.state_dir))))
        menu.addSeparator()
        self.list_action=menu.addAction(tr('导出选片清单…'),lambda:self.save_file(False))
        menu.addAction(tr('保存使用说明…'),lambda:self.save_file(True))
        more.setMenu(menu)
        self.language_button=QPushButton('中 / EN')
        self.language_button.setToolTip(tr('语言设置'))
        self.language_button.setAccessibleName(tr('语言设置'))
        self.language_button.setCursor(Qt.PointingHandCursor)
        self.language_button.setStyleSheet("QPushButton {padding:4px 8px;font-size:13px}")
        self.language_button.clicked.connect(self.choose_language)
        self.keys_button=studio.tool(btn('',lambda:self.desk.shortcuts()),'keys',tr('快捷键'))
        self.full_button=studio.tool(btn('',lambda:self.desk.fullscreen()),'full',tr('全屏  F11'))
        self.keys_button.hide()
        self.full_button.hide()
        grid_button=btn(tr('网格'),lambda:self.desk.switch('grid') if self.desk else self.grid.setFocus())
        tools=[self.language_button,self.theme_button,self.keys_button,self.full_button,more]
        self.bar=Header(self,self.nav,tools,[grid_button,self.single,self.compare])
        self.views=self.bar.views
        self.stack=QStackedWidget();row(main,self.bar,self.stack)
        home=Landing(self);self.stack.addWidget(home);self.resume=home.history
        review=self.review=QWidget();self.stack.addWidget(review);work=box(review,h=True,g=0)
        self.heading=label('','headline');self.filter=Choice()
        self.filter.addItems([tr('全部照片'),tr('仅看推荐'),tr('相似与重复'),tr('完全重复组'),tr('未入库'),tr('已勾选'),tr('正式排名'),tr('同组复评'),tr('待评'),tr('待核验'),tr('不合格'),tr('无法评分'),tr('终评候选'),tr('入选候选'),tr('备选'),tr('常规未入选'),tr('并列'),tr('人工已评')])
        self.stars_filter=Choice()
        self.stars_filter.addItem(tr('全部星级'),-1)
        self.stars_filter.addItem(tr('未评分'),0)
        for k in range(10,0,-1):
            self.stars_filter.addItem(tr('5 星') if k==10 else tr('{0:g} 星及以上').format(k / 2),k)
        self.stars_filter.currentIndexChanged.connect(self.refresh)
        self.filter.currentIndexChanged.connect(self.review_filter)
        self.search=QLineEdit();self.search.setPlaceholderText(tr('搜索文件名'));self.search.setMaximumWidth(210)
        self.search.textChanged.connect(self.refresh)
        self.new=btn(tr('＋ 新建分类'),self.create)
        self.delete=btn(tr('删除分类'),self.delete_album)
        self.sort_by=Choice()
        self.sort_by.addItems([tr('默认分组'),tr('文件名升序'),tr('文件名降序'),tr('总分降序')])
        self.sort_by.setAccessibleName(tr('照片排序'))
        self.sort_by.setToolTip(tr('默认分组保留连拍顺序，正式排名只纳入合格且完整的作品。总分相同可并列。'))
        self.sort_by.currentIndexChanged.connect(self.sort_view)
        self.reset=btn(tr('新一轮选片'),self.clear_session)
        self.format_filter=Choice()
        self.genre_filter=Choice()
        self.genre_filter.setAccessibleName(tr('摄影题材'))
        self.genre_filter.setToolTip(tr('一张照片可以同时属于多个题材。全部题材按实际张数统计。'))
        self.genre_filter.currentIndexChanged.connect(self.refresh)
        self.format_filter.setAccessibleName(tr('文件类别'))
        self.format_filter.currentIndexChanged.connect(self.refresh)
        self.strict_panel=QWidget()
        self.strictness=QSlider(Qt.Horizontal)
        self.strictness.setRange(0,100)
        self.strictness.setValue(minimum)
        self.strictness.setMinimumWidth(70)
        self.strictness.setMaximumWidth(220)
        self.strictness.setAccessibleName(tr('选片严格度'))
        self.strictness.setTracking(False)
        self.points=Number()
        self.points.setRange(0,100);self.points.setButtonSymbols(QAbstractSpinBox.PlusMinus)
        self.points.setSuffix(tr(' 分'))
        self.points.setValue(minimum)
        self.points.setKeyboardTracking(False)
        self.points.setFixedWidth(90)
        self.cap=Choice()
        self.cap.setAccessibleName(tr('相似组推荐上限'))
        for value in range(1,C.MAX_LIMIT+1):self.cap.addItem(tr('每组最多 {0} 张').format(value),value)
        self.cap.setCurrentIndex(self.cap.findData(limit))
        self.rec_count=label('','pill')
        self.rec_count.setToolTip(tr('本轮全部照片的推荐数。筛选格式或星级不会重新分配推荐名额。'))
        tip=tr('只推荐达到最低分的照片，向右更严格。默认 80 分，调整后自动保存。')
        self.strictness.setToolTip(tip)
        self.points.setToolTip(tip)
        self.cap.setToolTip(tr('每组最多推荐 1～8 张达标照片，默认 3 张。手动勾选不限张数。'))
        self.include_copies=DiamondCheckBox(tr('含副本'))
        self.include_copies.setChecked(include_copies)
        self.include_copies.setToolTip(tr('允许推荐内容完全相同的文件。优先推荐不同画面，有剩余名额才推荐达标副本。'))
        settings=box(self.strict_panel,g=10)
        score_note=label(tr('评分仅作辅助参考，非作品优劣评判标准'),'muted')
        score_note.setWordWrap(True)
        row(settings,label(tr('推荐条件'),'headline'),row(box(h=True,g=4),label(tr('严格度'),'muted'),1,self.points),
            self.strictness,self.cap,self.include_copies,score_note)

        self.strictness.sliderMoved.connect(self.preview_minimum)
        self.strictness.valueChanged.connect(self.slider_commit)

        self.points.valueChanged.connect(self.change_rules)
        self.cap.currentIndexChanged.connect(self.change_rules)
        self.include_copies.toggled.connect(self.change_rules)
        self.sidebar=QListWidget();self.sidebar.setMinimumHeight(96);self.sidebar.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Expanding);self.sidebar.currentRowChanged.connect(self.album_changed)
        self.grid=Grid();self.grid.records=self.data;self.grid.selectionModel().selectionChanged.connect(self.selection_changed)
        self.ratings=ratings.Ratings(STATE.parent)
        if self.ratings.damaged:
            notice(self,tr('评分文件损坏'),tr('星级暂时只读，请从备份恢复评分文件后重新启动。'),str(self.ratings.file))
        self.grid.ratings=self.ratings
        self.grid.rated.connect(self.rate)
        self.grid.itemDoubleClicked.connect(self.preview)
        self.count=label('','muted');self.count.setWordWrap(True);self.count.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Preferred);self.add=btn(tr('加入精选库'),lambda:self.destinations(True),'primary')
        self.remove=btn(tr('移出库'),self.unpick);self.move=btn(tr('移动到…'),self.move_to)
        self.remove.setToolTip(tr('从精选库和所有分类移出所选照片，保留原片。'))
        self.move.setToolTip(tr('选择一个或多个分类，可以替换或追加分类。'))
        self.delete.setToolTip(tr('删除左侧选中的分类，照片保留在精选库。'))
        self.out=btn(tr('导出原片'),self.output,'primary')
        self.left=QFrame()
        self.left.setObjectName('left')
        self.left.setFixedWidth(222)
        side=box(self.left,m=18,g=11)
        self.collection_title=label(tr('分类'),'headline')
        self.filters_title=label(tr('筛选'),'headline')
        row(side,self.collection_title,self.sidebar,row(box(h=True,g=2),self.new,self.delete),self.filters_title,
            self.filter,self.format_filter,self.genre_filter,self.stars_filter)
        self.sidegap=QWidget()
        self.sidegap.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Expanding)
        self.rule=QFrame()
        self.rule.setObjectName('rule');self.rule.setFixedHeight(1)
        row(side,self.sidegap,self.rule,self.strict_panel)
        work.addWidget(self.left)
        canvas=box(g=0)
        self.sort_by.setObjectName('inline')
        self.search.setClearButtonEnabled(True)
        self.search_icon=self.search.addAction(studio.icon('search',studio.current().mute),QLineEdit.LeadingPosition)
        self.search.setFixedWidth(160)
        self.import_button=btn(tr('＋  导入'),lambda:self.goto(0))
        tools=row(box(h=True,g=12),self.heading,self.rec_count,1,self.search,self.sort_by,self.reset,self.import_button)
        tools.setContentsMargins(22,12,18,10)
        canvas.addLayout(tools)
        gallery=box(h=True,g=0)
        gallery.setContentsMargins(15,0,12,0)
        gallery.addWidget(self.grid,1)
        canvas.addLayout(gallery,1)
        footer=QFrame();footer.setObjectName('order')
        actions=box(footer,h=True,g=6)
        actions.setContentsMargins(22,12,20,12)
        row(actions,self.count,1,btn(tr('全选当前'),self.grid.selectAll),btn(tr('清空勾选'),self.clear_checks),
            self.remove,self.move,self.add,self.out)
        canvas.addWidget(footer)
        work.addLayout(canvas,1)
        self.busy=QWidget();progress=box(self.busy,m=24)
        self.status=label('');self.progress=QProgressBar();self.progress.setTextVisible(False)
        row(progress,1,label(tr('择影'),'brand'),self.status,self.progress,btn(tr('停止并保留已完成部分'),lambda:self.job.requestInterruption()),1)
        self.stack.addWidget(self.busy)
    def preview_minimum(self,value):
        with QSignalBlocker(self.points):self.points.setValue(value)
    def slider_commit(self,value):
        self.preview_minimum(value)
        self.change_rules()
    def change_rules(self,*args):
        minimum=self.points.value()
        with QSignalBlocker(self.strictness):self.strictness.setValue(minimum)
        limit=self.cap.currentData()
        include_copies=self.include_copies.isChecked()
        C.recommend(self.data.values(),minimum,limit,include_copies)
        if self.filter.currentIndex()==1:self.refresh()
        else:self.grid.viewport().update()
        self.update_total()
        tmp=self.settings.with_suffix('.tmp')
        try:
            tmp.write_text(json.dumps(dict(minimum=minimum,limit=limit,include_copies=include_copies)),encoding='utf8')
            tmp.replace(self.settings)
        except OSError as exc:notice(self,tr('推荐设置未保存'),str(exc))
    def resizeEvent(self,e):
        super().resizeEvent(e)
        self.fit_controls()
    def fit_controls(self):
        if hasattr(self,'left'):
            self.left.setFixedWidth(max(206,min(252,round(self.width()*.173))))
            self.left.layout().setSpacing(9 if self.height()<700 else 13)
            self.search.setFixedWidth((114 if lang.UI=='en' else 144) if self.width()<1100 else 184)
    def update_total(self):
        count=sum(i['best'] for i in self.data.values())
        self.rec_count.setText(tr('推荐 {0} 张').format(count))
    def current_folder(self,idx):
        return None if idx<=0 else '' if idx==1 else self.albums[idx-2]
    def update_formats(self,idx,reset=False):
        key=None if reset else self.format_filter.currentData()
        items=self.data.values()
        if self.page==2:
            folder=self.current_folder(idx)
            items=[i for i in items if L.belongs(i,folder)]
        with QSignalBlocker(self.format_filter):
            self.format_filter.clear()
            for code,title,n in C.options(items):
                self.format_filter.addItem(f'{lang.file_type(title)}    {n}',code)
            self.format_filter.setCurrentIndex(max(0,self.format_filter.findData(key)))
        selected=None if reset else self.genre_filter.currentData()
        totals=Counter(name for i in items for name in S.genres(i))
        with QSignalBlocker(self.genre_filter):
            self.genre_filter.clear()
            self.genre_filter.addItem(tr('全部题材   {0}').format(len(items)),None)
            for name in V.GENRES:
                if totals[name]:self.genre_filter.addItem(f'{tr(name)}   {totals[name]}',name)
            self.genre_filter.setCurrentIndex(max(0,self.genre_filter.findData(selected)))
    def album_changed(self,idx):
        self.delete.setEnabled(idx>=2)
        self.update_formats(idx,True)
        self.refresh()
    def review_filter(self,n):
        self.sort_by.setEnabled(n!=6)
        self.sort_by.setToolTip(tr('正式排名按合格作品总分降序排列。') if n==6 else tr('默认按相似组排列，可切换文件名或总分排序。'))
        if n==5:
            with QSignalBlocker(self.search),QSignalBlocker(self.stars_filter),QSignalBlocker(self.format_filter),QSignalBlocker(self.genre_filter):
                self.genre_filter.setCurrentIndex(0)
                self.format_filter.setCurrentIndex(0)
                self.search.clear()
                self.stars_filter.setCurrentIndex(0)
        self.refresh()
    def save_checks(self):
        self.draft_timer.stop()
        tmp=self.draft.with_suffix('.tmp')
        try:
            tmp.write_text(json.dumps(self.marked,ensure_ascii=False),encoding='utf8')
            tmp.replace(self.draft)
        except OSError as exc:
            notice(self,tr('勾选记录未保存'),str(exc))
            return False
        return True
    def selection_changed(self,added,removed):
        if self.rebuilding:return
        if self.page==1:
            for idx in removed.indexes():self.marked.pop(idx.data(Qt.UserRole),None)
            for idx in added.indexes():
                path=idx.data(Qt.UserRole)
                self.marked[path]=self.data[path]['hash']
            self.draft_timer.start(250)
        self.sync()
    def clear_checks(self):
        if self.page==1:
            self.marked.clear()
            self.save_checks()
        self.grid.clearSelection()
        if self.page==1 and self.filter.currentIndex()==5:self.refresh()
        else:self.sync()
    def rate(self,path,value):
        try:self.ratings.set(self.data[path],value)
        except OSError as exc:notice(self,tr('评分未保存'),str(exc))
        if self.stars_filter.currentData()!=-1:
            if self.in_preview:self.rated_in_preview=True
            else:self.refresh()
        else:self.grid.viewport().update()
    def reorder(self,records,task):
        groups=C.rerank(records,self.points.value(),self.cap.currentData(),self.include_copies.isChecked())
        data={i['path']:i for g in groups for i in g}
        write_catalog(data,self.albums,task)
        self.task=task;self.data=data;self.grid.records=data
        self.update_total()
    def set_score(self,item,record):
        A.grade(record['levels'])
        records=[i.copy() for i in self.data.values()]
        prior=[]
        for i in records:
            if i['hash']==item['hash']:
                prior.append(self.data[i['path']])
                i['review']=record
            elif record.get('pick') and item['group'] and i['group']==item['group'] and i.get('review',{}).get('pick'):
                prior.append(self.data[i['path']])
                i['review']=dict(i['review'],pick=False)
        J.archive(self.state_dir,prior,'复评前')
        self.reorder(records,self.task)
        if self.in_preview:self.rated_in_preview=True
        else:self.sort_view()
    def apply_theme(self):
        self.views.setVisible(self.page in (1,2))
        tip=tr('切换浅色') if self.dark else tr('切换深色')
        self.theme_button.setToolTip(tip)
        self.theme_button.setAccessibleName(tip)
        app=QApplication.instance()
        if self.dark!=bool(app.property('night')):theme(app,self.dark)
        self.grid.dark=self.dark
        self.bar.refresh()
        self.search_icon.setIcon(studio.icon("search",studio.current().mute))
        self.grid.viewport().update()
    def toggle_theme(self):
        self.dark=not self.dark
        self.apply_theme()
        tmp=self.appearance.with_suffix('.tmp')
        try:
            tmp.write_text(json.dumps(dict(dark=self.dark)),encoding='utf8')
            tmp.replace(self.appearance)
        except OSError as exc:notice(self,tr('界面偏好未保存'),str(exc))
        if self.desk:self.finish_view(self.desk.mode)
    def preview(self,it):
        self.open_view('single',self.grid.row(it))
    def open_view(self,mode,start=None):
        if not self.grid.count() or self.job:return
        if mode=='compare' and self.grid.count()<2:return
        if self.desk:
            self.desk.switch(mode)
            return
        self._view_page=self.page
        self.in_preview=True
        self.rated_in_preview=False
        self._view_state={}
        k=max(0,self.grid.currentRow()) if start is None else start
        pair=desk.initial_pair(self,k) if mode=='compare' else None
        self.mount_view(mode,k,pair)
    def view_tools(self,preview):
        self.language_button.setVisible(not preview)
        self.more_button.setVisible(not preview)
        self.keys_button.setVisible(preview)
        self.full_button.setVisible(preview)
        self.bar.refresh()
    def mount_view(self,mode,k,pair):
        state=self._view_state
        view=(desk.Desk(self,k,mode,pair,state,embedded=True) if mode=='compare'
              else Preview(self,k,state,embedded=True))
        self.desk=view
        self.stack.addWidget(view)
        self.stack.setCurrentWidget(view)
        self.setWindowTitle(view.windowTitle())
        self.bar.set_mode(mode)
        self.views.show()
        self.view_tools(True)
        view.body.setFocus()
    def restore_fullscreen(self):
        if self._pre_full_maximized:self.showMaximized()
        else:self.showNormal()
        self.bar.sync_controls()
    def finish_view(self,next_mode,view=None):
        active=self.desk
        if active is None or (view is not None and view is not active):return
        k,mode,pair=active.k,active.mode,active.pair
        state=self._view_state
        if mode=='compare' and self.page==self._view_page:
            state['pair_paths']=[self.grid.item(j).data(Qt.UserRole) for j in pair]
        active.shutdown()
        self.desk=None
        if next_mode=='theme':
            self.toggle_theme()
            next_mode=mode
        if next_mode=='compare' and self.grid.count()<2:next_mode='grid'
        if next_mode in ('single','compare'):
            if next_mode=='compare' and mode=='single':
                rows={self.grid.item(j).data(Qt.UserRole):j for j in range(self.grid.count())}
                pair=[rows[p] for p in state.get('pair_paths',[]) if p in rows]
                if len(pair)!=2 or k not in pair:
                    pair=desk.initial_pair(self,k,pin=True)
                    state['active']=1
                else:state['active']=pair.index(k)
            # Select the replacement before removal so the stack never shows the grid between modes.
            self.mount_view(next_mode,k,pair)
        else:self.stack.setCurrentIndex(1)
        self.stack.removeWidget(active)
        active.hide()
        active.deleteLater()
        if self.desk:return
        if self.isFullScreen():self.restore_fullscreen()
        grabber=QWidget.mouseGrabber()
        if grabber is not None:grabber.releaseMouse()
        self.in_preview=False
        self.setWindowTitle(tr('择影') + (' Lite' if V.LITE else ''))
        self.bar.set_mode('grid')
        self.bar.sync_controls()
        self.view_tools(False)
        if next_mode in ('home','library','pick'):
            self.goto({'home':0,'library':2,'pick':1}[next_mode])
        elif next_mode=='grid':
            if (self.rated_in_preview and self.page) or (self.page==1 and self.filter.currentIndex()==5):
                path=self.grid.item(k).data(Qt.UserRole) if 0<=k<self.grid.count() else None
                self.sort_view()
                k=next((j for j in range(self.grid.count()) if self.grid.item(j).data(Qt.UserRole)==path),-1)
            if 0<=k<self.grid.count():
                self.grid.setCurrentRow(k,QItemSelectionModel.NoUpdate)
                self.grid.scrollToItem(self.grid.item(k))
            self.sync()
            self.grid.setFocus()
    def choose_language(self):
        dialog=QDialog(self)
        dialog.setWindowTitle('语言 / Language')
        dialog.setMinimumWidth(400)
        layout=box(dialog,m=22,g=14)
        ui,files=Choice(),Choice()
        for field,current in ((ui,lang.UI),(files,lang.FILES)):
            for code,name in lang.CHOICES.items():field.addItem(name,code)
            field.setCurrentIndex(field.findData(current))
        note=label(tr('文件语言用于选片清单和使用说明，原片及分类名保持不变。'),'muted')
        note.setWordWrap(True)
        row(layout,label('界面语言 / Interface','headline'),ui,
            label('文件语言 / Files','headline'),files,note,
            row(box(h=True),1,btn(tr('取消'),dialog.reject),btn(tr('应用'),dialog.accept,'primary')))
        if dialog.exec()==QDialog.Accepted:
            self.change_language(ui.currentData(),files.currentData())
        dialog.deleteLater()

    def change_language(self,ui,files):
        if self.desk:self.finish_view('grid')
        if self.job:return
        old=lang.UI
        try:lang.save(QApplication.instance(),self.state_dir,ui,files)
        except OSError as exc:return notice(self,tr('界面偏好未保存'),str(exc))
        if old==ui:return
        # Rebuild only the presentation. Do not reload, rescore or write the catalog.
        page,album=self.page,max(0,self.sidebar.currentRow())
        selected={v['path'] for v in self.selected()} if page==2 else ()
        row_id=self.grid.currentRow()
        scroll=self.grid.verticalScrollBar().value()
        query=self.search.text()
        values=[w.currentIndex() for w in self.filters()]
        rules=self.points.value(),self.cap.currentData(),self.include_copies.isChecked()
        self.setUpdatesEnabled(False)
        try:
            self.grid.stop_thumbs()
            for widget in (self.bar,self.stack):
                self.layout().removeWidget(widget)
                widget.hide()
                widget.deleteLater()
            self.build_workspace(*rules)
            self.goto(page,album)
            if page:
                for widget,index in zip(self.filters(),values):
                    with QSignalBlocker(widget):widget.setCurrentIndex(index)
                with QSignalBlocker(self.search):self.search.setText(query)
                self.sort_by.setEnabled(values[0]!=6)
                self.refresh(restore=selected)
                self.grid.setCurrentRow(row_id,QItemSelectionModel.NoUpdate)
                self.grid.doItemsLayout()
                self.grid.verticalScrollBar().setValue(scroll)
            self.layout().activate()
            self.fit_controls()
            self.bar.show();self.stack.show()
        finally:self.setUpdatesEnabled(True)

    def filters(self):
        return self.filter,self.stars_filter,self.genre_filter,self.format_filter,self.sort_by

    def save_file(self,is_guide):
        records=None
        if not is_guide:
            records=self.selected() or [self.data[self.grid.item(k).data(Qt.UserRole)] for k in range(self.grid.count())]
            if not records:return notice(self,tr('导出结果'),tr('没有符合条件的照片'))
        dest=QFileDialog.getExistingDirectory(self,tr('选择保存位置')+' · '+lang.CHOICES[lang.FILES])
        if dest:
            try:path=reports.export(dest,lang.FILES,records,self.ratings)
            except OSError as exc:return notice(self,tr('操作未完成'),str(exc))
            notice(self,tr('文件已保存'),str(path))

    def purge(self):
        self.grid.reset_thumbs()
        QPixmapCache.clear()
        self.grid.viewport().update()
        notice(self,tr('预览缓存'),tr('已释放缩略图缓存。当前可见照片会按需重新读取。原片、星级和精选记录均保留。'))
    def about(self):
        notice(self,tr('关于择影'),f'择影 PixSort  {VERSION}\n{COPYRIGHT}\n'+
               tr('代码采用 MIT 许可。品牌标识权利保留。第三方组件遵循各自的许可。')+'\n'+tr('许可与隐私…')+'   ·   Qt / PySide6 / LibRaw / pi-heif (LGPL)')
    def documents(self):
        d=QDialog(self)
        d.setWindowTitle(tr('许可与隐私…'))
        d.resize(740,540)
        tabs=QTabWidget()
        base=Path(__file__).resolve().parent
        for title,name in [('使用许可','docs/Terms-'+lang.UI+'.txt'),('隐私说明','docs/Privacy-'+lang.UI+'.txt'),
                           ('第三方组件','THIRD_PARTY_NOTICES.md'),('版权','COPYRIGHT.txt')]:
            view=QPlainTextEdit()
            view.setReadOnly(True)
            view.setPlainText((base/name).read_text('utf-8-sig'))
            tabs.addTab(view,tr(title))
        row(box(d,m=14),tabs)
        d.exec()

    def open_backups(self):
        LAYOUT.backup.mkdir(exist_ok=True,parents=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(LAYOUT.backup)))

    def ready_to_backup(self):
        if self.job:
            notice(self,tr('择影'),tr('请等待当前任务完成。'))
            return False
        return not self.draft_timer.isActive() or self.save_checks()

    def make_backup(self):
        if not self.ready_to_backup():return
        try:path=storage.backup(LAYOUT)
        except OSError as exc:return notice(self,tr('备份失败'),str(exc))
        notice(self,tr('立即备份'),str(path) if path else tr('暂无记录可备份。'))

    def restore_backup(self):
        if not self.ready_to_backup():return
        if choose_backup(self):
            self.restart=True
            self.close()

    def help(self):
        notice(self,tr('使用说明'),guide())
    def save(self):
        write_catalog(self.data,self.albums,self.task)
    def commit(self,data,albums):
        write_catalog(data,albums,self.task)
        self.data=data;self.albums=albums;self.grid.records=data
    def goto(self,k,album_idx=0):
        if self.desk:self.finish_view(None)
        self.list_action.setVisible(k!=0)
        self.page=k;self.stack.setCurrentIndex(bool(k))
        self.apply_theme()
        for j,b in enumerate(self.nav):b.setChecked(j==k)
        self.resume.setVisible(bool(self.data));self.resume.setText(str(len(self.data)))
        if not k:
            self.grid.reset_thumbs()
            self.grid.clear()
            QPixmapCache.clear()
            return
        self.search.blockSignals(True);self.search.clear();self.search.blockSignals(False)
        self.stars_filter.blockSignals(True);self.stars_filter.setCurrentIndex(0);self.stars_filter.blockSignals(False)
        self.sort_by.setEnabled(True)
        self.filter.blockSignals(True);self.filter.setCurrentIndex(0);self.filter.blockSignals(False)
        for w in [self.sidebar,self.collection_title,self.new,self.delete,self.remove,self.move,self.out]:w.setVisible(k==2)
        for w in [self.add,self.filter,self.reset,self.strict_panel,self.rec_count,self.rule,self.sidegap]:w.setVisible(k==1)
        self.update_total()
        self.folders(album_idx,reset=True)
    def folders(self,idx=0,reset=False):
        sizes=Counter(a for i in self.data.values() if 'album' in i for a in (L.members(i) or ['']))
        total=sum('album' in i for i in self.data.values())
        self.sidebar.blockSignals(True);self.sidebar.clear()
        for n,a in enumerate([tr(L.ALL),tr(L.UNFILED)]+self.albums):
            count=total if n==0 else sizes['' if n==1 else a]
            self.sidebar.addItem(f'{a}    {count}')
            self.sidebar.item(n).setToolTip(f'{a}    {count}'.replace('<','＜'))
        self.delete.setEnabled(idx>=2)
        self.sidebar.setCurrentRow(idx);self.sidebar.blockSignals(False)
        self.update_formats(idx,reset)
        self.refresh()
    def sort_view(self,*args):
        keep={i['path'] for i in self.selected()} if self.page==2 else set()
        self.refresh(restore=keep)
    def refresh(self,*args,restore=()):
        if not self.page:return
        lib=self.page==2;idx=self.sidebar.currentRow();f=self.filter.currentIndex();q=self.search.text().casefold()
        filetype=self.format_filter.currentData()
        genre=self.genre_filter.currentData()
        threshold=self.stars_filter.currentData()
        copies={i['hash'] for i in self.data.values() if i['dup']} if f==3 else set()
        self.grid.reset_thumbs()
        self.rebuilding=True
        marked_rows=[]
        self.grid.blockSignals(True);self.grid.highlight((-1,None));self.grid.clear();self.grid.records=self.data
        records=self.data.values()
        self.grid.library=lib
        self.grid.ranking=not lib and f==6
        order=self.sort_by.currentIndex()
        if self.grid.ranking:records=sorted(records,key=lambda i:i.get('place',float('inf')))
        elif order==3:records=sorted(records,key=A.rank_key)
        elif order:records=sorted(records,key=L.name_key,reverse=order==2)
        folder=self.current_folder(idx) if lib else None
        if lib and restore:restore=set(restore)
        rank_text=tr(' · 总排名 ')
        near_text=tr(' · 有近分作品')
        folder_text=tr('\n分类  ')
        separator='、' if lang.UI=='zh' else ', '
        hint=tr('\n双击查看大图和评分\n')+tr(ratings.TIP)
        predicate=(
            None,lambda i:i['best'],lambda i:i['group'],lambda i:i['hash'] in copies,
            lambda i:'album' not in i,lambda i:i['path'] in self.marked,
            lambda i:A.eligible(i) and not i['dup'],lambda i:i.get('near') or i.get('weakness'),
            lambda i:i.get('outcome')=='待评',lambda i:i.get('status')=='待核验',
            lambda i:i.get('status')=='不合格',lambda i:i.get('status')=='无法评分',
            *(lambda i,band=b:i.get('outcome')==band for b in reversed(A.BANDS)),
            lambda i:i.get('tied'),lambda i:i.get('review')
        )[f] if not lib else lambda i:L.belongs(i,folder)
        self.grid.setUpdatesEnabled(False)
        try:
            for i in records:
                if predicate and not predicate(i):continue
                if not C.matches(i,filetype) or (genre and genre not in S.genres(i)):continue
                if threshold!=-1:
                    stars=self.ratings.get(i)
                    if (threshold==0 and stars) or stars<threshold:continue
                if q and q not in Path(i['path']).name.casefold():continue
                it=QListWidgetItem();it.setData(Qt.UserRole,i['path'])
                names=L.members(i)
                it.setToolTip(lang.genre_title(i)+'\n'+i['path']+'\n'+tr(i.get('decode_error',i.get('outcome','')))
                              +(rank_text+str(i['place']) if i.get('place') else '')
                              +(near_text if i.get('cross_near') else '')
                              +(folder_text+separator.join(names) if names else '')+hint)
                self.grid.addItem(it)
                if i['path'] in (restore if lib else self.marked):marked_rows.append(self.grid.count()-1)
        finally:
            self.grid.setUpdatesEnabled(True)
        if marked_rows:
            ranges=QItemSelection()
            model=self.grid.model()
            start=last=marked_rows[0]
            for row_id in marked_rows[1:]:
                if row_id!=last+1:
                    ranges.select(model.index(start,0),model.index(last,0))
                    start=row_id
                last=row_id
            ranges.select(model.index(start,0),model.index(last,0))
            self.grid.selectionModel().select(ranges,QItemSelectionModel.Select)
        self.grid.blockSignals(False)
        self.rebuilding=False
        self.heading.setText(tr('{0} 张照片').format(self.grid.count()))
        self.grid.empty.setText(tr('暂无照片，请先在选片页加入精选库') if lib and not any('album' in i for i in self.data.values()) else
                                tr('暂无推荐，可降低最低分或放宽筛选') if f==1 else tr('没有符合条件的照片'))
        self.grid.empty.setVisible(not self.grid.count());self.sync()
    def sync(self):
        self.single.setEnabled(self.grid.count()>0)
        self.compare.setEnabled(self.grid.count()>1)
        visible=len(self.grid.selectedItems())
        n=len(self.marked) if self.page==1 else visible
        self.count.setText(tr('已勾选 {0} 张，含隐藏 {1} 张').format(n, n - visible) if n>visible else tr('已勾选 {0} 张').format(n) if n else tr('单击勾选，双击预览'))
        self.add.setText(tr('加入精选库 ({0})').format(n) if n else tr('加入精选库'))
        self.add.adjustSize()
        for b in [self.add,self.remove,self.move]:b.setEnabled(n>0)
        self.out.setToolTip(tr('每张原片将复制到它所属的各个分类文件夹。') if self.sidebar.currentRow()==0 else tr('只复制到当前分类。'))
        self.out.setEnabled(self.grid.count()>0);self.out.setText(tr('导出勾选 ({0})').format(n) if n else tr('导出当前列表 ({0})').format(self.grid.count()))
    def selected(self):
        if self.page==1:
            return [self.data[p] for p,h in self.marked.items() if p in self.data and self.data[p]['hash']==h]
        return [self.data[it.data(Qt.UserRole)] for it in self.grid.selectedItems()]
    def destinations(self,collect):
        items=self.selected()
        if not items:return
        dialog=L.Destinations(self,items,collect)
        if dialog.exec()!=QDialog.Accepted:return
        names=dialog.chosen()
        if collect:self.collect(names,dialog.albums)
        else:self.apply_folders(items,names,dialog.albums,dialog.keep.isChecked())
    def apply_folders(self,items,names,albums,keep=False,collect=False):
        data=self.data.copy()
        for i in items:
            copy=i.copy()
            L.assign(copy,names,keep)
            data[i['path']]=copy
        self.commit(data,albums)
        idx=albums.index(names[0])+2 if len(names)==1 else 0 if names or collect else 1
        if collect:
            self.marked.clear();self.save_checks();self.goto(2,idx)
        else:self.folders(idx,reset=True)
    def collect(self,names=(),albums=None):
        self.apply_folders(self.selected(),names,self.albums if albums is None else albums,True,True)
    def unpick(self):
        data=self.data.copy()
        for i in self.selected():
            copy=i.copy()
            copy.pop('album',None);copy.pop('also',None)
            data[i['path']]=copy
        self.commit(data,self.albums)
        self.folders(self.sidebar.currentRow())
    def create(self):
        a,yes=QInputDialog.getText(self,tr('新建分类'),tr('分类名称（导出时用作子文件夹）'))
        if not yes:return
        a=a.strip()
        if not L.valid(a,self.albums):
            return notice(self,tr('名称不可用'),tr('请使用不重复的有效文件夹名称。'))
        self.apply_folders(self.selected(),[a],self.albums+[a],True)
    def delete_album(self):
        idx=self.sidebar.currentRow()
        if idx<2:return
        a=self.current_folder(idx)
        count=sum(L.belongs(i,a) for i in self.data.values())
        msg=tr('删除分类「{0}」？\n其中 {1} 张照片仍保留在精选库。没有其他分类的照片将归入未分类。原片和已导出的文件不变。').format(a, count)
        if QMessageBox.question(self,tr('删除分类'),msg,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        data=self.data.copy()
        for p,i in self.data.items():
            if L.belongs(i,a):
                data[p]=i.copy()
                L.assign(data[p],[x for x in L.members(i) if x!=a])
        self.commit(data,[v for v in self.albums if v!=a])
        self.folders(0,reset=True)
    def move_to(self):
        self.destinations(False)
    def regroup(self, *, start_over=False):
        # Work with a separate copy until the replacement catalog is on disk.
        keep=[item.copy() for item in self.data.values() if not start_over or 'album' in item]
        groups=E.group(keep,self.points.value(),self.cap.currentData(),self.include_copies.isChecked())
        self.commit({i['path']:i for group in groups for i in group},self.albums)
        self.marked={} if start_over else {p:h for p,h in self.marked.items()
                                           if p in self.data and self.data[p]['hash']==h}
        if self.draft.exists() or self.marked:self.save_checks()
    def clear_session(self):
        if QMessageBox.question(self,tr('新一轮选片'),tr('清除未入库的选片记录？精选库和所有原片都会保留。'))==QMessageBox.Yes:
            J.archive(self.state_dir,(i for i in self.data.values() if 'album' not in i and i.get('review')),'新一轮前人工评审')
            try:
                self.regroup(start_over=True)
            except OSError as exc:
                notice(self,tr('操作未完成'),str(exc))
                return
            self.goto(0)
    def files(self):
        paths,_=QFileDialog.getOpenFileNames(self,tr('选择照片'),'',tr('照片 (')+' '.join('*.'+x for x in sorted(E.EXT))+tr(');;全部文件 (*)'))
        if paths:self.start([Path(p) for p in paths])
    def folder(self):
        path=QFileDialog.getExistingDirectory(self,tr('选择照片文件夹'))
        if path:self.start([Path(path)])
    def dragEnterEvent(self,e):
        if self.desk:return
        if not self.job and any(u.isLocalFile() for u in e.mimeData().urls()):e.setDropAction(Qt.CopyAction);e.accept()
    def dropEvent(self,e):
        if self.desk:return
        if not self.job:
            e.setDropAction(Qt.CopyAction);e.accept()
            self.start([Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()])
    def output(self):
        paths=self.selected() or [self.data[self.grid.item(k).data(Qt.UserRole)] for k in range(self.grid.count())]
        count=len(paths)
        paths=L.export_plan(paths,self.current_folder(self.sidebar.currentRow()))
        dest=QFileDialog.getExistingDirectory(self,tr('将 {0} 张原片按分类复制为 {1} 份到…').format(count, len(paths)))
        if dest:self.start(paths,dest)
    def start(self,paths,dest=None,upgrade=False,task=None):
        if self.desk:self.finish_view(None)
        if self.job:return
        self.stack.setCurrentIndex(2)
        self.views.hide()
        self.grid.reset_thumbs()
        QPixmapCache.clear()
        for b in self.nav:b.setDisabled(True)
        self.language_button.setEnabled(False);self.list_action.setEnabled(False)
        self.job=Job(paths,dest,self.data,self.albums,self.points.value(),self.cap.currentData(),upgrade,include_copies=self.include_copies.isChecked(),task=task or self.task);self.job.progress.connect(self.update_progress);self.job.result.connect(self.done)
        self.update_progress(tr('准备中'),0,0);self.job.start()
    def update_progress(self,name,k,n):
        self.status.setText(f'{k} / {n}    '+name[:70]);self.progress.setRange(0,n);self.progress.setValue(k)
    def done(self,ok,bad):
        j=self.job;j.wait();self.job=None
        self.language_button.setEnabled(True);self.list_action.setEnabled(True)
        for b in self.nav:b.setEnabled(True)
        if j.dest:
            self.stack.setCurrentIndex(1)
            self.views.show()
            notice(self,tr('导出结果'),tr('成功复制并校验 {0} 份，失败 {1} 张。\n{2}').format(len(ok), len(bad), j.dest),'\n'.join(bad))
        else:
            if j.merged is not None:
                self.data=j.merged;self.task=j.task
                self.marked={p:h for p,h in self.marked.items() if p in self.data and self.data[p]['hash']==h}
                if self.draft.exists() or self.marked:self.save_checks()
            self.goto(self.page if j.upgrade else 1 if self.data else 0)
            if j.upgrade and bad:
                if j.merged is None:
                    groups=E.group(list(self.data.values()),self.points.value(),self.cap.currentData(),self.include_copies.isChecked())
                    self.data={i['path']:i for g in groups for i in g}
                notice(self,tr('选片记录更新失败'),tr('请检查选片数据目录是否可写。'),'\n'.join(bad))
            if not j.upgrade and (bad or not ok):notice(self,tr('导入结果'),tr('成功读取 {0} 张，失败 {1} 张。请检查格式或文件是否可用。').format(sum((not i.get('pending') for i in ok)), len(bad)),'\n'.join(bad))
        if j.ai_error:notice(self,tr('本地 AI 未完成'),tr('已保留画面评分。可在修复模型后重新导入补充识别。'),j.ai_error)
        j.deleteLater()
    def closeEvent(self,e):
        if self.desk:self.desk.shutdown()
        if self.job:self.job.requestInterruption();e.ignore()
        else:
            if self.draft_timer.isActive():self.save_checks()
            self.grid.stop_thumbs()
            QPixmapCache.clear()
            e.accept()

def choose_backup(parent):
    paths=storage.snapshots(LAYOUT.backup)
    if STATE.exists():
        paths=[p for p in paths if storage.contains_catalog(p)]
    if not paths:
        notice(parent,tr('恢复备份…'),tr('暂无可用备份。'))
        return False
    names=[p.name for p in paths]
    name,ok=QInputDialog.getItem(parent,tr('恢复备份…'),tr('选择本地备份'),names,0,False)
    if not ok:return False
    if QMessageBox.question(parent,tr('恢复备份…'),tr('将先备份当前记录，再恢复所选的图库、评分和设置并重新打开窗口。原片不会改变。'),
                            QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return False
    try:storage.restore(LAYOUT,paths[names.index(name)])
    except OSError as exc:
        notice(parent,tr('恢复失败'),str(exc))
        return False
    return True


def init(root,layout=None,home=None):
    global CACHE,STATE,LAYOUT
    LAYOUT=layout or storage.Layout(root,root/'thumbs',root/'Backup')
    CACHE=LAYOUT.cache
    root.mkdir(exist_ok=True,parents=True)
    CACHE.mkdir(exist_ok=True,parents=True)
    STATE=root/'catalog.json'
    app=QApplication.instance() or QApplication(sys.argv)
    register_windows_fonts()
    app.setStyle('Fusion')
    lang.load(app,root,home)
    theme(app)
    app.setApplicationVersion(VERSION)
    app.setWindowIcon(window_icon());QPixmapCache.setCacheLimit(20*1024)
    return app
def launch(root, testing=False,layout=None,home=None):
    app=init(root,layout,home)
    lock=QLockFile(str(root/'session.lock'))
    if not lock.tryLock(0):
        if testing:raise RuntimeError(str(lock.error()))
        msg=tr('已有选片窗口正在运行。') if lock.error()==QLockFile.LockFailedError else tr('无法写入选片数据目录，请检查写入权限。\n{0}').format(root)
        notice(None,tr('择影'),msg)
        return 1
    def report(t,v,tb):notice(None,tr('操作未完成'),str(v),''.join(traceback.format_exception(t,v,tb)))
    if not testing:sys.excepthook=report
    try:
        if not testing:
            storage.recover(LAYOUT)
            lang.load(app,root,home)
            try:storage.backup(LAYOUT,'auto')
            except OSError as exc:notice(None,tr('备份失败'),str(exc))
        while True:
            try:w=Main()
            except (ValueError,KeyError,TypeError,AttributeError):
                if testing or not STATE.exists():raise
                try:storage.validate_catalog({'catalog.json':STATE.read_bytes()})
                except OSError:
                    notice(None,tr('恢复备份…'),tr('图库无法读取。可选择较早的备份，或取消后退出。'))
                    if choose_backup(None):
                        lang.load(app,root,home)
                        continue
                    return 1
                raise
            w.show()
            if testing:
                from verify import check
                app.processEvents()
                assert w.isVisible() and w.stack.currentIndex()==0 and lock.isLocked()
                check(root,w)
                w.close()
                return 0
            code=app.exec()
            if not getattr(w,'restart',False):
                try:storage.backup(LAYOUT,'auto')
                except OSError as exc:notice(None,tr('备份失败'),str(exc))
                return code
            w.deleteLater()
            QCoreApplication.sendPostedEvents(None,QEvent.DeferredDelete)
            del w
            lang.load(app,root,home)
    finally:
        if 'w' in locals() and not w.grid.closed:w.grid.stop_thumbs()
        lock.unlock()

if __name__=='__main__':
    if '--self-test' in sys.argv:
        from tempfile import TemporaryDirectory
        try:
            with TemporaryDirectory() as tmp:
                launch(Path(tmp),True)
                assert not (Path(tmp)/'session.lock').exists()
        except Exception:
            Path('check.log').write_text(traceback.format_exc(),encoding='utf8')
            sys.exit(1)
        Path('check.log').write_text('PASS',encoding='utf8')
        sys.exit()
    home=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
    try:
        layout=storage.locations(home)
        if layout.legacy and not layout.root.exists() and layout.legacy.exists():
            old_lock=QLockFile(str(layout.legacy/'session.lock'))
            if not old_lock.tryLock(0):raise OSError(tr('已有选片窗口正在运行。'))
            try:storage.migrate(layout)
            finally:old_lock.unlock()
        sys.exit(launch(layout.root,layout=layout,home=home))
    except Exception as exc:
        details=traceback.format_exc()
        try:(home/tr('启动错误.log',lang.FILES)).write_text(details,encoding='utf8')
        except OSError:pass
        app=QApplication.instance() or QApplication(sys.argv)
        notice(None,tr('择影 · 启动失败'),str(exc),details)
        sys.exit(1)

"""Offline rubric editor, direct pair comparisons and offline visual cues."""
from languages import tr
from pathlib import Path
import json
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap,QImage
from PySide6.QtWidgets import (QDialog,QLabel,QWidget,QComboBox,QVBoxLayout,
    QHBoxLayout,QGridLayout,QLineEdit,QPushButton,QTabWidget,QPlainTextEdit,
    QFormLayout,QScrollArea)
import assessment as A
import commentary_en as notes
from languages import genre_title
from paper import Choice,Number,InkButton,DiamondCheckBox

def label(text,style='muted'):
    w=QLabel(text);w.setTextFormat(Qt.PlainText);w.setObjectName(style);w.setWordWrap(True)
    return w

def button(title,fn,main=False):
    b=(InkButton if main else QPushButton)(title);b.setAutoDefault(False);b.clicked.connect(fn)
    if main:b.setObjectName('primary')
    return b

def combo(items):
    c=Choice();c.addItems([tr(k) for k in items]);return c

def number(lo,hi,value):
    s=Number();s.setRange(lo,hi);s.setValue(value);return s

def archive(root,records,event):
    with (root/'review-history.jsonl').open('a',encoding='utf8') as stream:
        for i in records:
            row=dict(event=event,time=A.stamp(),**A.snapshot(i))
            stream.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')

def picture(w,i):
    import engine
    try:
        with engine.read(i['path'],900) as im:
            width,h=im.size
            raw=im.tobytes()
        frame=QImage(raw,width,h,width*3,QImage.Format_RGB888)
        w.setPixmap(QPixmap.fromImage(frame).scaled(368,260,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        del frame,raw
    except Exception:w.setText(tr('无法读取原片'))

class Review(QDialog):
    def __init__(self,parent,item):
        super().__init__(parent)
        self.setWindowTitle(tr('评分依据与复评 · ')+Path(item['path']).name)
        self.resize(880,746);self.setMinimumSize(730,490)
        self.i=item;self.main=getattr(parent,'main',parent);self.original=item.get('review',{})
        self.auto=item['auto_levels'];self.reset_requested=False
        task=item['task'];render=item['render']
        outer=QVBoxLayout(self);outer.setContentsMargins(18,14,18,14)
        self.title=label('','brand');outer.addWidget(self.title)
        outer.addWidget(label(f"{genre_title(item)}  ·  {tr(task['purpose'])} {task['target']} px    /    {tr(render['source'])} {render['size'][0]} × {render['size'][1]}  ·  {tr(render['color'])}    /    {tr(A.RULE)}"))
        outer.addWidget(label(tr('评分仅作辅助参考，非作品优劣评判标准'),'muted'))
        self.tabs=QTabWidget();outer.addWidget(self.tabs,1)
        sheet=QWidget();sheet.setObjectName('sheet')
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(sheet)
        self.tabs.addTab(scroll,tr('六项评分'))
        grid=QGridLayout(sheet);grid.setColumnStretch(2,1);grid.setContentsMargins(14,12,14,12)
        grid.setHorizontalSpacing(10);grid.setVerticalSpacing(6)
        self.fields=[];self.reasons=[];self.types=[];self.help=[]
        self.initial_reasons=self.original.get('reasons',item['auto_reasons'])
        for k,(name,weight) in enumerate(zip(A.NAMES,A.WEIGHTS)):
            title=label(tr(name)+' · '+str(weight),'tag')
            title.setWordWrap(False)
            title.setToolTip('\n'.join(tr('{0} 档  {1}').format(j, tr(a)) for j,a in enumerate(A.ANCHORS[k])))
            field=number(-1,4,-1 if item['levels'][k] is None else item['levels'][k])
            field.setSpecialValueText(tr('待评'));field.setSuffix(tr(' 档'));field.setMinimumWidth(82)
            field.setAccessibleName(tr(name))
            reason=QLineEdit(notes.reason(self.initial_reasons[k]) if self.initial_reasons[k]==item['auto_reasons'][k] else self.initial_reasons[k]);reason.setCursorPosition(0)
            reason.setToolTip(notes.reason(item['auto_reasons'][k]));reason.setPlaceholderText(tr('写下你在画面中看到的细节和理由'))
            source=combo(A.SOURCES);source.setCurrentIndex(self.original.get('types',item['auto_types'])[k])
            hint=label('')
            grid.addWidget(title,k*2,0);grid.addWidget(field,k*2,1);grid.addWidget(hint,k*2,2)
            grid.addWidget(source,k*2+1,0);grid.addWidget(reason,k*2+1,1,1,2)
            self.fields.append(field);self.reasons.append(reason);self.types.append(source);self.help.append(hint)
        grid.setRowStretch(12,1)
        panel=QWidget();self.tabs.addTab(panel,tr('参评核验'))
        form=QFormLayout(panel);form.setSpacing(14)
        self.status=combo(A.STATUS);self.status.setCurrentIndex(A.STATUS.index(item['status']))
        self.proof=QLineEdit(self.original.get('proof',''));self.proof.setPlaceholderText(tr('核验结果、问题或不合格的具体依据'))
        self.caption=QPlainTextEdit(self.original.get('caption',''))
        self.caption.setPlaceholderText(tr('标题、图注、拍摄说明与依据。区分图注陈述和画面推断。'))
        form.addRow(tr('任务要求'),label(task['verify'] or tr('无需额外材料')))
        form.addRow(tr('参评状态'),self.status);form.addRow(tr('核验依据'),self.proof);form.addRow(tr('背景说明'),self.caption)
        form.addRow(label(tr('事实、后期合规和拍摄伦理需人工核验。只有合格且六项齐全的作品进入正式排名。')))
        self.pairs=QWidget();self.tabs.addTab(self.pairs,tr('并排复评'))
        layout=QVBoxLayout(self.pairs)
        self.other=Choice();self.other.setMinimumWidth(240)
        self.other.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        layout.addWidget(self.other)
        self.pair_note=label('','tag');layout.addWidget(self.pair_note)
        pics=QHBoxLayout();layout.addLayout(pics,1);self.pics=[QLabel(),QLabel()]
        for pic in self.pics:
            pic.setObjectName('previewBox');pic.setMinimumSize(180,140)
            pic.setAlignment(Qt.AlignCenter);pics.addWidget(pic,1)
        self.comparison=label('');layout.addWidget(self.comparison)
        self.pick=DiamondCheckBox(tr('同组同档并列时优先保留左图，请在下方写明复评理由'))
        self.pick.setChecked(bool(self.original.get('pick')));self.pick.setEnabled(bool(item['tied'] or self.pick.isChecked()))
        layout.addWidget(self.pick)
        self.history=QPlainTextEdit();self.history.setReadOnly(True);self.tabs.addTab(self.history,tr('评分记录'))
        self.interpretation=QPlainTextEdit()
        self.interpretation.setReadOnly(True)
        self.interpretation.setPlainText(notes.describe(item))
        self.tabs.addTab(self.interpretation,tr('AI 解读'))
        self.tabs.currentChanged.connect(self.page)
        self.other.currentIndexChanged.connect(self.pair)
        self.note=QLineEdit();self.note.setPlaceholderText(tr('改分依据或复评结论。调整档位时请同时修改对应分项的理由。'))
        outer.addWidget(self.note)
        self.error=label('','danger');self.error.hide();outer.addWidget(self.error)
        row=QHBoxLayout();outer.addLayout(row)
        row.addWidget(button(tr('恢复自动档'),self.reset));row.addWidget(label(tr('0 档表示严重失效，待评表示证据不足。')),1)
        row.addWidget(button(tr('取消'),self.reject));row.addWidget(button(tr('保存评审'),self.accept,True))
        for f in self.fields:f.valueChanged.connect(self.total)
        self.status.currentIndexChanged.connect(self.total)
        self.total()
    def values(self):return [None if f.value()==-1 else f.value() for f in self.fields]
    def total(self):
        levels=self.values();row={}
        A.summary(row,levels,A.STATUS[self.status.currentIndex()],self.i['task'])
        self.title.setText((tr('暂评  ') if row['status'] in A.STATUS[1:3] else '')+tr(A.text(row))+'  ·  '+tr(row['outcome'])+(tr('   /   短板复评') if row['weakness'] else ''))
        for k,v in enumerate(levels):
            auto=tr('待评') if self.auto[k] is None else str(self.auto[k])+tr(' 档')
            hint=tr('证据不足，暂缓评分') if v is None else tr('{0} 分    ').format(A.fmt(v * A.WEIGHTS[k]))+tr(A.ANCHORS[k][v])
            self.help[k].setText(tr('自动 ')+auto+'    /    '+hint)
    def reset(self):
        for k,v in enumerate(self.auto):
            self.fields[k].setValue(-1 if v is None else v)
            self.reasons[k].setText(notes.reason(self.i['auto_reasons'][k]));self.reasons[k].setCursorPosition(0)
            self.types[k].setCurrentIndex(self.i['auto_types'][k])
        self.note.setText(tr('恢复本地自动分项'));self.reset_requested=True
    def page(self,k):
        if k==2 and not self.other.count():
            picture(self.pics[0],self.i)
            options=A.near_frames(self.i,self.main.data.values())
            options+=[x for x in self.main.data.values() if self.i['group'] and x['group']==self.i['group'] and
                x['hash']!=self.i['hash'] and not x['dup'] and not A.close(self.i,x)]
            for t in options:
                self.other.addItem((tr('同组') if self.i['group'] and self.i['group']==t['group'] else tr('跨组'))+'    '+A.text(t)+'    '+Path(t['path']).name,t['path'])
            if not options:self.pair_note.setText(tr('没有可对照的同组作品或分差不超过 2 分的照片。'))
        if k==3:
            rows=[tr('当前记录    ')+self.i.get('evaluated',''),self.i.get('model',A.MODEL).replace(A.MODEL,tr(A.MODEL))+tr('    文件版本 ')+self.i['hash'][:16], tr('评审线  ')+str(self.i['task']['lines'])+tr('  推荐最低分  ')+str(self.i.get('minimum','—'))]
            if self.i.get('legacy_manual'):rows.append(tr('旧版人工分项    ')+str(self.i['legacy_manual']))
            def write(i):
                r=i.get('review',{})
                rows.append(f"{tr(i.get('status',''))}  {tr(A.text(i))}    {r.get('time','')}   {tr(r.get('note',''))}")
                rows.append(tr('自动档位 ')+str(i.get('auto_levels','—'))+tr('    采纳档位 ')+str(i.get('levels',i.get('parts'))))
                rows.append(tr('自动依据'))
                rows.extend(map(notes.reason,i.get('auto_reasons',[])))
                if r:
                    rows.append(tr('人工评审    ')+r.get('proof','')+'  '+r.get('caption',''))
                    rows.extend(notes.reason(v) if v in i.get('auto_reasons',[]) else v for v in r.get('reasons',[]))
            write(self.i)
            f=self.main.state_dir/'review-history.jsonl'
            if f.exists():
                with f.open(encoding='utf8') as stream:
                    for line in stream:
                        try:rec=json.loads(line)
                        except ValueError:continue
                        if rec.get('path')==self.i['path'] or rec.get('hash')==self.i['hash']:
                            rows.append('\n'+tr(rec['event'])+'    '+rec['time']+'    '+rec['hash'][:12]);write(rec)
            self.history.setPlainText('\n'.join(rows))
    def pair(self,*args):
        other=self.main.data.get(self.other.currentData())
        if not other:return
        picture(self.pics[1],other)
        same=self.i['group'] and self.i['group']==other['group']
        order=(2,1,5) if same else (0,4,1)
        delta=tr('暂缓排名')
        if A.eligible(self.i) and A.eligible(other):
            delta=tr('相差 ')+A.fmt(abs(self.i['score_units']-other['score_units']))+tr(' 分')
            if A.close(self.i,other):delta+=tr(' · 建议复评')
        self.pair_note.setText(tr('左图 ')+A.text(self.i)+tr('    右图 ')+A.text(other)+'    '+delta)
        self.comparison.setText(tr('同分比较顺序    ')+'    →    '.join(f"{tr(A.NAMES[n])}  {self.i['levels'][n]} / {other['levels'][n]}" for n in order))
    def accept(self):
        levels=self.values();reasons=[]
        for k,r in enumerate(self.reasons):
            value=r.text().strip()
            generated=self.i['auto_reasons'][k]
            if value==notes.reason(generated) and (self.reset_requested or self.initial_reasons[k]==generated):
                value=generated
            reasons.append(value)
        status=A.STATUS[self.status.currentIndex()];proof=self.proof.text().strip()
        def fail(msg,k):
            self.tabs.setCurrentIndex(k);self.error.setText(msg);self.error.show()
        if (status in A.STATUS[2:] or status==A.STATUS[0] and self.i['task']['verify']) and not proof:
            return fail(tr('请记录核验材料或具体原因。'),1)
        for k,v in enumerate(levels):
            if not reasons[k] or (v!=self.i['levels'][k] and reasons[k]==self.initial_reasons[k] and not (self.reset_requested and v==self.auto[k])):
                return fail(tr('请为「')+tr(A.NAMES[k])+tr('」写明区域、观察和影响。'),0)
        changed=levels!=self.i['levels'] or status!=self.i['status'] or self.pick.isChecked()!=self.original.get('pick',False)
        if changed and not self.note.text().strip():
            return fail(tr('请在下方填写改分依据或复评结论。'),self.tabs.currentIndex())
        self.record=dict(levels=levels,reasons=reasons,types=[t.currentIndex() for t in self.types],
            status=status,proof=proof,caption=self.caption.toPlainText(),note=self.note.text().strip() or '确认当前评审',
            time=A.stamp(),pick=self.pick.isChecked(),peer=self.other.currentData(),reviewer='本机人工评审')
        super().accept()

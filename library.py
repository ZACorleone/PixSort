"""Logical library folders, natural view order and per-folder export plans."""
from languages import tr
from pathlib import Path
import re
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,
    QListWidget,QListWidgetItem,QCheckBox,QPushButton,QAbstractItemView,QGridLayout,QSpinBox)

ALL='全部精选图片'
UNFILED='未分类'
def members(item):
    if 'album' not in item:return []
    return list(dict.fromkeys([item['album']]+item.get('also',[]))) if item['album'] else []

def belongs(i,folder):
    if 'album' not in i:return False
    if folder is None:return True
    if not folder:return not i['album']
    return folder==i['album'] or folder in i.get('also',[])

def assign(i,folders,keep=False):
    names=list(dict.fromkeys((members(i) if keep else [])+list(folders)))
    i['album']=names[0] if names else ''
    if len(names)>1:i['also']=names[1:]
    else:i.pop('also',None)

def valid(name,albums):
    return bool(name and len(name)<=80 and not name.endswith('.') and
        not re.search(r'[<>:"/\\|?*\x00-\x1f]',name) and
        not re.match(r'(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)',name) and
        name.casefold() not in {n.casefold() for n in [*albums,ALL,'全部精选',UNFILED,'All favorites','Unfiled']})

def export_plan(items,folder):
    return [dict(i,album=a) for i in items for a in
            ([folder] if folder is not None else members(i) or [''])]

def name_key(i):
    name=Path(i['path']).name.casefold()
    return (tuple(int(v) if n%2 else v for n,v in enumerate(re.split(r'(\d+)',name))),name,i['path'].casefold())

class CheckList(QListWidget):
    def mousePressEvent(self,event):
        item=self.itemAt(event.position().toPoint())
        if event.button()==Qt.LeftButton and item:
            self.setCurrentItem(item)
            item.setCheckState(Qt.Unchecked if item.checkState()==Qt.Checked else Qt.Checked)
            event.accept()
        else:super().mousePressEvent(event)

class Destinations(QDialog):
    def __init__(self,parent,items,collect):
        super().__init__(parent)
        self.setWindowTitle(tr('加入精选库') if collect else tr('移动到分类'))
        self.setMinimumWidth(405)
        self.resize(430,462)
        self.albums=parent.albums.copy()
        self.collect=collect
        layout=QVBoxLayout(self)
        layout.setContentsMargins(20,18,20,18);layout.setSpacing(12)
        heading=QLabel(tr('为 {0} 张照片选择分类').format(len(items)))
        heading.setObjectName('brand')
        layout.addWidget(heading)
        tip=QLabel(tr('可以多选。已入库照片会保留原有分类。') if collect else tr('可以多选。移动会替换这些照片的原有分类。'))
        tip.setWordWrap(True);tip.setObjectName('muted');layout.addWidget(tip)
        self.list=CheckList()
        self.list.setSelectionMode(QAbstractItemView.NoSelection)
        layout.addWidget(self.list)
        self.uncat=QCheckBox(tr('不指定分类，新照片进入未分类') if collect else tr('移至未分类'))
        self.uncat.setChecked(collect)
        layout.addWidget(self.uncat)
        self.keep=QCheckBox(tr('保留原有分类，仅追加所选分类'))
        self.keep.setVisible(not collect)
        layout.addWidget(self.keep)
        bar=QHBoxLayout();layout.addLayout(bar)
        self.entry=QLineEdit();self.entry.setPlaceholderText(tr('输入新分类名称'))
        add=QPushButton(tr('新建并选中'));add.setAutoDefault(False)
        bar.addWidget(self.entry);bar.addWidget(add)
        add.clicked.connect(self.create)
        self.entry.returnPressed.connect(self.create)
        self.error=QLabel();self.error.setObjectName('tag');self.error.hide();layout.addWidget(self.error)
        actions=QHBoxLayout();layout.addLayout(actions)
        cancel=QPushButton(tr('取消'));cancel.clicked.connect(self.reject)
        self.ok=QPushButton(tr('确认入库') if collect else tr('确认移动'))
        self.ok.setObjectName('primary');self.ok.clicked.connect(self.accept)
        for button in (self.ok,cancel):button.setAutoDefault(False)
        actions.addStretch(1);actions.addWidget(cancel);actions.addWidget(self.ok)
        for a in self.albums:self.add_item(a,False)
        self.uncat.toggled.connect(self.toggle_uncat)
        self.keep.toggled.connect(self.state)
        self.list.itemChanged.connect(self.toggled)
        self.state()

    def add_item(self,name,checked):
        it=QListWidgetItem(name)
        it.setCheckState(Qt.Checked if checked else Qt.Unchecked)
        it.setToolTip(name.replace('<','＜'))
        self.list.addItem(it)
        return it
    def create(self):
        name=self.entry.text().strip()
        if not valid(name,self.albums):
            self.error.setText(tr('名称重复或不可用，请更换一个名称。'))
            self.error.show()
            return
        self.error.hide();self.entry.clear()
        self.albums.append(name)
        self.list.scrollToItem(self.add_item(name,True))
        self.uncat.setChecked(False)
        self.state()
    def chosen(self):
        return [self.list.item(k).text() for k in range(self.list.count())
                if self.list.item(k).checkState()==Qt.Checked]
    def toggle_uncat(self,on):
        if on:
            self.keep.setChecked(False)
            for k in range(self.list.count()):self.list.item(k).setCheckState(Qt.Unchecked)
        self.state()
    def toggled(self,item):
        if item.checkState()==Qt.Checked:self.uncat.setChecked(False)
        self.state()
    def state(self):
        self.keep.setEnabled(not self.uncat.isChecked())
        self.ok.setEnabled(self.uncat.isChecked() or bool(self.chosen()))
        if not self.collect:self.ok.setText(tr('确认追加') if self.keep.isChecked() else tr('确认移动'))

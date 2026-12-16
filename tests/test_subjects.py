"""Secondary topics must not inflate photo counts or change ratings."""
from pathlib import Path
import os,tempfile
os.environ['QT_QPA_PLATFORM']='offscreen'
import app,engine as E,localvision as V,semantics as S
from PySide6.QtGui import QFontDatabase
def record(label,setting='自然风光',body=None):
    t={'genre':[label,.245,.012,True],'setting':[setting,.239,.02,True],
       'figure':['有人',.242,.012,True],'alternatives':[[label,.245,.246],[setting,.238,.237]]}
    return dict(version=V.VERSION,body=body or {},tags=t,expression='',face_seen=False)
def person():
    return dict(area=.07,score=.71,zone='右侧',tone=-36)
assert S.genres(dict(ai=record('自然风光',body=person())))==('自然风光','人物')
assert S.genres(dict(ai=record('人物',body=person())))==('人物','自然风光')
assert S.genres(dict(ai=record('自然风光',body={'score':.24,'area':.05})))==('自然风光',)
assert S.genres(dict(ai=record('动物',setting='近景')))==('动物',)
assert S.genres(dict(ai=record('自然风光',body=person()),pending=True))==('待确认',)
with tempfile.TemporaryDirectory(dir='.') as t:
 root=Path(t).resolve()
 q=app.init(root)
 for name in ('msyh','msyhbd'):QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+name+'.ttc')
 first=E.inspect(Path('samples/img102.jpg'),None)
 second=E.inspect(Path('landscape.png').resolve(),None)
 first.update(ai=record('自然风光',body=person()),album='山间')
 second.update(ai=record('自然风光'))
 w=app.Main()
 w.data={i['path']:i for g in E.group([first,second]) for i in g};w.albums=['山间']
 for tab in (1,2):
    w.goto(tab);n=3-tab
    assert w.grid.count()==n and w.genre_filter.itemText(0).endswith(str(n))
    for label,total in [('人物',1),('自然风光',n)]:
        w.genre_filter.setCurrentIndex(w.genre_filter.findData(label))
        assert w.grid.count()==total,(tab,label,w.grid.count())
    assert w.grid.count()<=len(w.data)
 assert '右侧' in S.short_note(first) and '显著性' not in S.short_note(first)
 assert not S.cues(first)[0]
 assert S.short_note(dict(first,review={'note':'我的评语'}))=='我的评语'
 assert not hasattr(w,'series')
 w.close();q.processEvents()
print('PASS multi-label, no duplicate counts, human corroboration, manual priority')

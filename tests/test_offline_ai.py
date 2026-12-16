import tempfile,os
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
import app,engine as E,judging as J,assessment as A,semantics as S,localvision as V
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PIL import Image

def make(face='平静神态',genre='人物',hash='a'):
    labels=dict(genre=genre,people='人物可见',story='亲密互动',nature='动物行为',theme='情感与关系',style='突出主体')
    return dict(ai=dict(version=V.VERSION,expression=face,tags={k:[v,.24,.01,True] for k,v in labels.items()}),
                metrics={'focus':.4,'local':.5},hash=hash)

def boost(item,distinct='',delta=.02):
    levels=[2,3,2,3,3,3]
    S.boost(item,levels,['区域，线索']*6,[3]*6,delta,distinct)
    return levels

a=make()
assert boost(a)==boost(make('笑容'))==[3,3,2,3,3,3]
assert not S.cues(make(genre='动物'))[0]
assert not S.cues(make(genre='动物'))[2]
b=make(hash='b')
c=make('笑容',hash='c')
distinct=S.changes([a,b,c])
assert not distinct['a'] and distinct['c']
assert boost(c,distinct['c'])==[2,3,3,3,3,3]
assert boost(c,distinct['c'],.001)==[3,3,2,3,3,3]
assert boost({})==[2,3,2,3,3,3]
a['ai']['tags']['genre'][2]=.0001
a['ai']['expression']=''
a['ai']['tags']['people'][2]=.0001
assert S.genre(a)=='待确认' and boost(a)==boost({})
with tempfile.TemporaryDirectory(dir='.') as td:
    root=Path(td).resolve()
    q=app.init(root)
    for font in ('msyh','msyhbd'):QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font+'.ttc')
    w=app.Main();w.resize(960,620);w.show()
    sample=Path('landscape.png').resolve()
    with V.Session() as v:
        cache={}
        row=E.inspect(sample,None,cache,vision=v)
        assert row.get('ai') and not v.error,v.error
        assert S.genre(row)!='待确认',row['ai']
    with V.Session() as v:
        repeat=E.inspect(sample,None,cache,vision=v)
        assert row['ai']==repeat['ai'] and not v.process
    blank=root/'flat.jpg'
    Image.new('RGB',(432,288)).save(blank)
    r=E.inspect(blank,None)
    r['ai']=make()['ai']
    assert S.genre(r)=='待确认'
    w.data={j['path']:j for g in E.group([row,r]) for j in g}
    w.goto(1);q.processEvents()
    assert w.genre_filter.count()==3 and w.grid.count()==2 and not hasattr(w,'rules')
    w.genre_filter.setCurrentIndex(w.genre_filter.findData(S.genre(row)))
    assert w.grid.count()==1
    QTest.qWait(350);w.grab().save('build/ai/genre.png')
    d=app.Preview(w,0);edit=J.Review(d,row);edit.tabs.setCurrentIndex(4)
    edit.show();q.processEvents()
    assert S.title(row) in edit.interpretation.toPlainText() and S.short_note(row) in edit.interpretation.toPlainText()
    edit.grab().save('build/ai/interpretation.png')
    edit.close();d.photo.clear();d.close();q.processEvents()
    w.set_score(row,dict(levels=[2]*6,status='合格',note='复评'))
    assert w.data[row['path']]['score']==50
    w.data[row['path']]['album']=''
    w.goto(2)
    assert w.genre_filter.count()==2
    w.close();q.processEvents()
print('PASS detection gates, frame differences, confidence, real inference, cache, UI, manual override, library')

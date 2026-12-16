import os, tempfile, shutil, json,time
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
import app, assessment as A, engine as E,curation as C,judging as J
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QDialog
from PySide6.QtTest import QTest
from PIL import Image,ImageCms

assert A.grade([3,2,4,3,4,2])==(295,295)
assert A.grade([2,2,4,4,4,None])==(260,320)
assert A.grade([None]*6)==(0,400)
for x in [True,5,-1,1.5]:
    try:A.grade([x]*6);assert False
    except ValueError:pass
for units,expected in [(360,3),(359,2),(320,2),(319,1),(280,1),(279,0)]:
    assert A.outcome(units,[70,80,90])==A.BANDS[expected]
test=[dict(hash=str(v),group=1,dup=False,score=v,score_units=v*4,levels=[3]*6) for v in [90,88,86]]
assert A.near_frames(test[0],test)==[test[1]]
assert len(A.near_frames(test[1],test))==2
a,b=test[:2];a['levels']=[4,2,1,4,4,4];b.update(levels=[1,2,4,4,4,4],score_units=360)
assert A.rank_key(a)<A.rank_key(b) and A.rank_key(a,True)>A.rank_key(b,True)
def wait():
    limit=time.monotonic()+20
    while w.job:
        q.processEvents();time.sleep(.005);assert time.monotonic()<limit
    q.processEvents()
with tempfile.TemporaryDirectory(dir='.') as td:
    root=Path(td).resolve()
    q=app.init(root)
    for font in ('msyh','msyhbd'):QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font+'.ttc')
    w=app.Main();w.resize(960,620);w.show()
    src=root/'src';src.mkdir()
    pic=Image.open('samples/img102.jpg').convert('RGB')
    for k in range(5):
        ex=Image.Exif();ex[270]=str(k)
        pic.save(src/f'{k}.jpg',exif=ex,icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
    w.start([src]);wait()
    assert len(w.data)==5
    rows=list(w.data.values())
    assert all(i['render']['color']=='ICC → sRGB' and len(i['auto_reasons'])==6 for i in rows)
    w.points.setValue(0);w.cap.setCurrentIndex(0);assert not any(i['best'] for i in w.data.values())
    d=app.Preview(w,0)
    edit=J.Review(d,rows[0]);edit.show();q.processEvents()
    edit.tabs.setCurrentIndex(2);q.processEvents()
    assert edit.other.count()==4
    edit.grab().save('build/compare-rules.png')
    edit.pick.setChecked(True)
    edit.note.setText('左图细节清楚')
    edit.accept();assert edit.result()==QDialog.Accepted
    w.set_score(rows[0],edit.record);d.close()
    assert sum(i['best'] for i in w.data.values())==1
    for idx,(status,lv) in enumerate(zip(A.STATUS,[[3,2,4,3,4,2],[4]*6,[4]*6,[4]*6])):
        w.set_score(rows[idx],dict(levels=lv,status=status,note='test',proof='test'))
    w.set_score(rows[4],dict(levels=[2,2,4,4,4,None],status='合格'))
    result=[w.data[i['path']] for i in rows]
    assert result[0]['score']==73.75 and result[0]['score_units']==295
    assert all(i['score']==None and not i['best'] for i in result[1:])
    assert A.text(result[4])=='65.00–80.00'
    for k in [6,8,9,10,11]:w.filter.setCurrentIndex(k);assert w.grid.count()==1,(k,w.grid.count())
    w.filter.setCurrentIndex(0)
    QTest.qWait(280);w.grab().save('build/grid-rules.png')
    assert not hasattr(w,'series') and not hasattr(J,'Series')
    assert w.data[rows[0]['path']]['score']==73.75
    w.close();w=app.Main();w.show();w.goto(1)
    assert w.data[rows[0]['path']]['score']==73.75
    task=dict(A.TASK,verify='图注',category='纪实',target=1024)
    w.start([],upgrade=True,task=task);wait()
    assert w.task==task and all(i['status']=='待核验' and not i['best'] for i in w.data.values())
    assert all(max(i['render']['size'])<=1024 for i in w.data.values())
    old=next(iter(w.data.values()))
    assert len((root/'review-history.jsonl').read_text('utf8').splitlines())>=11
    shutil.copyfile('samples/img100.jpg',old['path'])
    w.start([Path(old['path'])]);wait()
    assert w.data[old['path']]['hash']!=old['hash']
    assert '导入新版本' in (root/'review-history.jsonl').read_text('utf8')
    w.close()
    corrupt=root/'bad.jpg';corrupt.write_bytes(b'broken')
    item=E.failed_record(corrupt,task,'broken')
    assert not A.eligible(item) and item['score'] is None
    print('PASS grade intervals, thresholds, non-transitive review, status filters, tie decision, ICC, tasks, history, new file, no series editor')

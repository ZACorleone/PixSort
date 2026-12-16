"""Bounded inference and v5 catalog compatibility."""
import json, tempfile, os
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
import app,engine as E,localvision as V,curation as C
from bench_batch import run,output_hash

with tempfile.TemporaryDirectory(dir='.') as tmp:
    root=Path(tmp).resolve()
    qt=app.init(root)
    folder=root/'含 空格'
    folder.mkdir()
    source=Path('samples')
    for k,n in enumerate([100,100,102,101,102]):
        (folder/f'{k}.jpg').write_bytes((source/f'img{n}.jpg').read_bytes())
    rows,elapsed=run(folder,{})
    assert len(rows)==5 and all(i.get('ai') for i in rows.values())
    with V.Session() as v:
        serial=[E.inspect(p,None,vision=v) for p in sorted(folder.iterdir())]
    ordered={i['path']:i for g in E.group(serial) for i in g}
    assert output_hash(rows)==output_hash(ordered)
    with patch.object(V.Session,'_send',side_effect=AssertionError('AI should be cached')):
        assert run(folder,rows)[0] is None
    album=['半星 "保留" \\ 雪']
    app.write_catalog(rows,album)
    encoded=json.dumps(dict(data=rows,albums=album,group_version=C.VERSION,task=app.A.TASK),ensure_ascii=False,separators=(',',':'))
    assert app.STATE.read_text('utf8')==encoded
    try:app.write_catalog(dict(broken=object()),[])
    except TypeError:pass
    else:raise AssertionError('invalid catalog accepted')
    assert app.STATE.read_text('utf8')==encoded
    # Failed worker must leave a reviewable catalog; a later import fills missing AI.
    j=app.Job([folder])
    with patch.object(V.Session,'receive',side_effect=RuntimeError('worker unavailable')):j.run()
    assert j.ai_error and len(j.merged)==5 and all('ai' not in x and x['score'] is not None for x in j.merged.values())
    first=next(iter(j.merged.values()))
    first['album']='saved'
    first['review']=dict(levels=[3]*6,status='合格')
    fixed,_=run(folder,j.merged)
    assert fixed[first['path']]['album']=='saved' and fixed[first['path']]['score']==75
    assert all(i.get('ai') for i in fixed.values())
print('PASS serial vs batch, reused copies, atomic catalog, failed AI and retry with manual override')

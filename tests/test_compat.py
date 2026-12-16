import os,tempfile,json,importlib.util
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
import app,engine
spec=importlib.util.spec_from_file_location('legacy',Path(__file__).with_name('fixtures')/'legacy_engine.py')
old=importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
with tempfile.TemporaryDirectory(dir='.') as tmp:
    root=Path(tmp).absolute()
    q=app.init(root)
    pics=[old.inspect(p,app.CACHE) for p in sorted(Path('samples').glob('*.jpg'))]
    old.group(pics)
    pics[2]['album']='精选'
    data={i['path']:i for i in pics}
    app.STATE.write_text(json.dumps(dict(data=data,albums=['精选']),ensure_ascii=False),encoding='utf8')
    def validate():
        w=app.Main()
        assert w.albums==['精选'] and w.data[pics[2]['path']]['album']=='精选'
        assert all(isinstance(i['feature'],str) for i in w.data.values())
        w.regroup()
        for path,i in w.data.items():
            fresh=engine.inspect(path,app.CACHE)
            assert i['hash']==data[path]['hash'] and i['hist']==fresh['hist']
            assert i['metrics']==fresh['metrics'] and (not i['best'] or i['score']>=80)
            assert len(i['parts'])==6 and sum(i['parts'])==i['score']
        w.goto(2)
        assert w.grid.count()==1
        w.grid.selectAll()
        out=engine.export(w.selected()[0],root/'output')
        assert engine.digest(out)==pics[2]['hash']
        w.close()
    validate()
    validate()
    print('Legacy load, regroup, album selection, export, reopen PASS')
    import numpy as np
    rng=np.random.default_rng(42)
    items=[dict(hash=str(k),feature=rng.normal(size=305).tolist(),score=80) for k in range(1040)]
    for j in (0,511,512,1023,1033):
        items.append(dict(hash='t'+str(j),feature=items[j]['feature'],score=87))
    baseline=old.group(items)
    check=[[i['hash'] for i in g] for g in baseline]
    for i in items:i['feature']=engine.packed(i['feature'])
    assert check==[[i['hash'] for i in g] for g in engine.group(items)]
    print('1045 records match across chunk boundaries')

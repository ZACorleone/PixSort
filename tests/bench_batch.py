"""Repeatable Windows fixtures. Never opens or writes the live catalog."""
import tempfile,time,json,hashlib,sys,os,ctypes as ct
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
import app
from statistics import median
def footprint():
    info=(ct.c_size_t*10)()
    assert ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(info),ct.sizeof(info))
    return round(info[1]/1048576,1)
def output_hash(records):
    fields=('hash','feature','metrics','hist','ai','auto_levels','auto_reasons','score','rank','group','best','place','status','near','dup','tied')
    data=[{k:i.get(k) for k in fields} for i in records.values()]
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
def run(folder,records):
    j=app.Job([folder],records=records)
    t=time.perf_counter()
    errors=[]
    j.result.connect(lambda ok,bad:errors.extend(bad))
    j.run()
    assert not errors and not j.ai_error,(errors,j.ai_error)
    return j.merged, time.perf_counter()-t
if __name__=='__main__':
    n=int(sys.argv[1]) if len(sys.argv)>1 else 48
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        root=Path(tmp).resolve();app.init(root)
        src=root/'photos';src.mkdir()
        for k in range(n):
            path=Path(f'samples/img{100+k%6}.jpg')
            (src/f'{k:03}.jpg').write_bytes(path.read_bytes()+k.to_bytes(4,'little'))
        data,first=run(src,{})
        assert len(data)==n and all(i.get('ai') for i in data.values())
        print('first',round(first,3),'n',len(data),'peak',footprint(),'result',output_hash(data),flush=True)
        again=[run(src,data) for _ in range(5)]
        assert all(a is None for a,b in again)
        print('repeat',round(median(b for a,b in again),4))
        expanded={str(k)+p:i for k in range(20) for p,i in data.items()}
        times=[]
        for _ in range(4):
            t=time.perf_counter();app.write_catalog(expanded,[]);times.append(time.perf_counter()-t)
        print('save',len(expanded),round(median(times),4),'bytes',app.STATE.stat().st_size)

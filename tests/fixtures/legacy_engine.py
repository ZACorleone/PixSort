"""Historical read-only scoring baseline for migration tests."""
import os, io, hashlib, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
import pi_heif
pi_heif.register_heif_opener()
RAW=set("cr2 cr3 crw arw sr2 srf nef nrw raf rw2 orf dng pef raw rwl 3fr fff iiq x3f erf mos mrw srw dcr kdc".split())
EXT=RAW|set("jpg jpeg jpe jfif png webp bmp tiff tif heic heif avif gif psd ico jp2 mpo".split())
def digest(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def read(path,size):
    if Path(path).suffix.lower()[1:] in RAW:
        import rawpy
        with rawpy.imread(str(path)) as r:
            try:
                t=r.extract_thumb()
                im=Image.open(io.BytesIO(t.data)) if isinstance(t.data,bytes) else Image.fromarray(t.data)
                if max(im.size)<min(900,size): raise ValueError()
                im.load()
                if not im.getexif().get(274):
                    rotation={3:180,5:90,6:270}.get(r.sizes.flip)
                    if rotation: im=im.rotate(rotation,expand=True)
            except Exception:
                im=Image.fromarray(r.postprocess(use_camera_wb=True,half_size=True))
    else:
        im=Image.open(path)
    with im:
        im.thumbnail((size,size),Image.Resampling.LANCZOS)
        return ImageOps.exif_transpose(im).convert('RGB')

def analyse(im):
    rgb=np.asarray(im.resize((144,144)),dtype='f')/255
    y=rgb@np.array([.299,.587,.114],dtype='f')
    dy,dx=np.gradient(y)
    edge=np.hypot(dx,dy)
    v,u=np.mgrid[0:144,0:144]/143
    # Edge energy near thirds and center, penalize distracting borders
    focus=np.maximum.reduce([np.exp(-((u-x)**2+(v-z)**2)/.037) for x,z in
        [(1/3,1/3),(2/3,1/3),(1/3,2/3),(2/3,2/3),(.5,.5)]])
    energy=edge.sum()+1e-6
    border=edge[(u<.05)|(u>.95)|(v<.05)|(v>.95)].sum()/energy
    comp=42+88*(edge*focus).sum()/energy-65*border
    blocks=y.reshape(8,18,8,18)
    light=36+min(44,blocks.mean((1,3)).std()*240)+min(20,blocks.std((1,3)).mean()*220)
    sat=rgb.max(2)-rgb.min(2)
    chroma=rgb-y[:,:,None]
    smooth=np.abs(np.diff(chroma,axis=0)).mean()
    color=82+min(15,sat.std()*110)-90*max(0,sat.mean()-.46)-smooth*150
    if sat.mean()<.025: color=84
    p,q=np.percentile(y,[3,97])
    tone=28+min(44,(q-p)*56)+min(28,edge.mean()*760)
    hist=np.histogram(y,bins=48,range=(0,1))[0]
    clipping=(hist[0]+hist[-1])/y.size
    parts=np.clip([comp,light,color,tone],0,100).round().astype(int).tolist()
    score=round(float(np.dot(parts,[.32,.26,.18,.24])-min(10,clipping*30)))
    small=np.array(im.resize((16,16)).convert('L'),dtype='f').ravel()/255
    feature=np.concatenate([(small-small.mean())/max(.08,small.std())/16,
        np.array(im.resize((4,4)),dtype='f').ravel()/255/4,[math.log(im.width/im.height)]])
    return score,parts,hist.tolist(),feature.tolist()

def inspect(path,cache):
    path=Path(path)
    h=digest(path)
    im=read(path,1080)
    score,parts,hist,feature=analyse(im)
    thumb=cache/(h+'.jpg')
    if not thumb.exists():
        im.thumbnail((560,560))
        im.save(thumb,quality=88)
    return dict(path=str(path),hash=h,score=score,parts=parts,hist=hist,feature=feature)

def group(items):
    groups=[]; exact={}; reps=np.empty((len(items),305),dtype='f')
    n=0
    for item in items:
        h=item["hash"]
        if h in exact:
            exact[h].append(item)
            continue
        a=np.asarray(item["feature"],dtype='f')
        if n:
            diff=reps[:n]-a
            ds=np.einsum('ij,ij->i',diff,diff)
            k=ds.argmin()
        if n and ds[k]<.245:
            g=groups[k]
        else:
            g=[]
            groups.append(g)
            reps[n]=a
            n+=1
        exact[h]=g
        g.append(item)
    cutoff=max(65,float(np.percentile([i["score"] for i in items],70))) if items else 65
    for number,g in enumerate(sorted(groups,key=len,reverse=True),1):
        g.sort(key=lambda i:(-i['score'],i['hash']))
        seen=set()
        for i in g:
            i['group']=number if len(g)>1 else 0
            i['count']=len(g)
            i['dup']=i['hash'] in seen
            i['best']=not i['dup'] and (len(seen)<(3 if len(g)>=6 else 2) if len(g)>1 else i['score']>=cutoff)
            seen.add(i['hash'])
    return sorted(groups,key=len,reverse=True)

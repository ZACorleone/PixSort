from languages import tr
import os, io, hashlib, shutil, math
from pathlib import Path
import base64, struct
from contextlib import closing
from functools import lru_cache

# Single-threaded thumbnail analysis never needs a BLAS worker pool.
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='2'

@lru_cache(maxsize=1)
def enable_heif():
    import pi_heif
    pi_heif.register_heif_opener()

def packed(values):
    return base64.b64encode(struct.pack('<305f',*values)).decode('ascii')

import assessment as A
import localvision as V
from curation import RAW,group,metadata,category
EXT=RAW|set("jpg jpeg jpe jfif png webp bmp tiff tif heic heif avif gif psd ico jp2 mpo".split())
def digest(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def draft_jpeg(im,size):
    # Decode JPEG blocks close to the requested size, preserving the aspect ratio.
    if im.format in ('JPEG','MPO') and max(im.size)>=2*size:
        factor=size/max(im.size)
        im.draft(None,tuple(max(1,math.ceil(dim*factor)) for dim in im.size))

def read(path,size,info=None):
    from PIL import Image, ImageOps
    ext=Path(path).suffix.lower()[1:]
    if ext in ('heic','heif'):enable_heif()
    source="成片";preview=False
    if ext in RAW:
        import rawpy
        with rawpy.RawPy() as r:
            r.open_file(str(path))
            try:
                t=r.extract_thumb()
                im=Image.open(io.BytesIO(t.data)) if isinstance(t.data,bytes) else Image.fromarray(t.data)
                if max(im.size)<min(900,size): raise ValueError()
                source="RAW 内嵌预览";preview=True;native=max(im.size)
                draft_jpeg(im,size)
                im.thumbnail((size,size),Image.Resampling.LANCZOS)
                im.load()
                if not im.getexif().get(274):
                    rotation={3:180,5:90,6:270}.get(r.sizes.flip)
                    if rotation: im=im.rotate(rotation,expand=True)
            except Exception:
                r.unpack()
                im=Image.fromarray(r.postprocess(use_camera_wb=True,half_size=True))
                native=max(im.size);source='RAW 半尺寸解码';preview=True
    else:
        im=Image.open(path)
        native=max(im.size)
        draft_jpeg(im,size)
    with im:
        im.thumbnail((size,size),Image.Resampling.LANCZOS)
        ImageOps.exif_transpose(im,in_place=True)
        profile=im.info.get('icc_profile')
        color='默认 sRGB'
        if profile:
            try:
                from PIL import ImageCms
                im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(io.BytesIO(profile)),ImageCms.createProfile('sRGB'),outputMode='RGB')
                color='ICC → sRGB'
            except Exception:color='ICC 无法转换'
        if info is not None:info.update(size=list(im.size),native=native,source=source,preview=preview,color=color)
        return im if im.mode=='RGB' else im.convert('RGB')

def analyse(im):
    import numpy as np
    with closing(im.resize((144,144))) as preview:
        rgb=np.asarray(preview,dtype='f')/255
    y=rgb@A._observation_constants()[0]
    metrics=A.observe(im,rgb,y)
    hist=np.histogram(y,bins=48,range=(0,1))[0]
    with closing(im.resize((16,16))) as thumb, closing(thumb.convert('L')) as gray:
        small=np.array(gray,dtype='f').ravel()/255
    with closing(im.resize((4,4))) as tile:
        colors=np.array(tile,dtype='f').ravel()/255/4
    feature=np.concatenate([(small-small.mean())/max(.08,small.std())/16,
        colors,[math.log(im.width/im.height)]])
    return metrics,hist.tolist(),packed(feature)

def enrich(item,vision,im=None,checked=False,defer=False):
    if item.get('pending') or vision is None or vision.error or item.get('ai',{}).get('version')==V.VERSION:return
    owned=im is None
    try:
        if im is None:
            if not checked and digest(item['path'])!=item['hash']:return
            im=read(item['path'],768)
        if defer:
            vision.queue(item,im)
            return
        ai=vision.analyze(im)
        if ai:item.update(ai=ai,evaluated=A.stamp())
    except (OSError,ValueError,RuntimeError):return
    finally:
        if owned and im is not None:im.close()

def inspect(path,cache,known=None,task=None,vision=None,defer=False):
    im=None
    path=Path(path)
    h=digest(path)
    task=task or A.TASK
    key=(h,path.suffix.casefold())
    old=(known or {}).get(key,{})
    try:
        if 'metrics' in old and not old.get('pending') and old.get('task')==task:
            # Copies can arrive while the previous frame is still being scored.
            if defer and vision is not None and old is vision.pending:vision.flush()
            if defer and old['path']==str(path) and old.get('ai',{}).get('version')==V.VERSION:
                return old
            result={k:old[k] for k in ('metrics','hist','feature','kind','camera','taken','render','evaluated')}
        else:
            result=metadata(path)
            render={}
            im=read(path,min(4096,task['target']),render)
            metrics,hist,feature=analyse(im)
            result.update(metrics=metrics,hist=hist,feature=feature,render=render,evaluated=A.stamp())
        result.update(path=str(path),hash=h,task=task)
        if old.get('ai',{}).get('version')==V.VERSION:result['ai']=old['ai']
        enrich(result,vision,im,checked=True,defer=defer)
    finally:
        if im is not None:im.close()
    if not defer:A.compare([[result]])
    if known is not None:known[key]=result
    return result

def upgrade_record(item,task=None):
    task=task or A.TASK
    if 'kind' not in item:item.update(metadata(item['path']))
    if item.get('rule')==A.RULE and item.get('task')==task and 'metrics' in item and not item.get('pending'):return
    A.preserve_old(item)
    if item.get('task') and task!=item.get('task'):
        item.pop('review',None)
        if 'metrics' in item and not item.get('pending') and task['target']==item['task']['target']:
            item['task']=task
            item['evaluated']=A.stamp()
            return
    item['task']=task
    try:
        updated=inspect(item['path'],None,task=task)
        if updated['hash']!=item['hash']:raise ValueError(tr('原片内容已更改，请重新导入'))
        item.update(updated)
        for k in ('base_parts','auto_parts','pending','decode_error'):item.pop(k,None)
    except Exception as e:
        item.update(pending=True,decode_error=str(e)[:220])
        A.summary(item,[None]*6,A.STATUS[3],task)

def failed_record(path,task,message):
    failed=dict(path=str(path),hash=digest(path),pending=True,task=task,decode_error=message[:220],
                kind=category(path),camera='',taken=0,feature=packed([0]*305),
                rule=A.RULE,evaluated=A.stamp())
    A.summary(failed,[None]*6,A.STATUS[3],task)
    return failed

def export(item,dest):
    src=Path(item['path'])
    root=Path(dest).resolve()
    folder=root/item['album']
    if folder.resolve().parent!=root and folder.resolve()!=root: raise ValueError(tr('无效的分类路径'))
    folder.mkdir(parents=True,exist_ok=True)
    for n in range(100000):
        out=folder/(src.name if not n else f'{src.stem} ({n}){src.suffix}')
        try: f=out.open('xb')
        except FileExistsError: continue
        try:
            with f,src.open('rb') as original: shutil.copyfileobj(original,f,1024*1024)
            if digest(out)!=item['hash']: raise ValueError(tr('原片已变化或复制校验失败'))
            shutil.copystat(src,out)
            return out
        except Exception:
            out.unlink(missing_ok=True)
            raise
    raise ValueError(tr('同名文件过多'))

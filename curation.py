"""File types, similarity components and highlight budgets for a catalog."""
from pathlib import Path
from collections import Counter
import base64

DEFAULT_MINIMUM=80
MAX_LIMIT=8
DEFAULT_LIMIT=3
VERSION=6
import assessment as A
BRANDS={
    '索尼':'arw sr2 srf', '佳能':'cr2 cr3 crw', '尼康':'nef nrw', '富士':'raf',
    '松下':'rw2', '奥林巴斯 / OM':'orf', '宾得':'pef', '徕卡':'rwl',
    '哈苏':'3fr fff', '飞思':'iiq', '适马':'x3f', '爱普生':'erf', '利图':'mos',
    '美能达':'mrw', '三星':'srw', '柯达':'dcr kdc'
}
BY_EXT={ext:name for name,exts in BRANDS.items() for ext in exts.split()}
RAW=set(BY_EXT)|{'raw','dng'}
MAKES={'sony':'索尼','canon':'佳能','nikon':'尼康','fuji':'富士','panasonic':'松下',
       'olympus':'奥林巴斯 / OM','om digital':'奥林巴斯 / OM','pentax':'宾得',
       'leica':'徕卡','hasselblad':'哈苏','phase one':'飞思','sigma':'适马',
       'epson':'爱普生','leaf':'利图','minolta':'美能达','samsung':'三星','kodak':'柯达',
       'ricoh':'理光','apple':'苹果','dji':'大疆','huawei':'华为','xiaomi':'小米'}
ALIASES={'jpeg':'JPG','jpe':'JPG','jfif':'JPG','tif':'TIFF'}

def category(path,make=''):
    ext=Path(path).suffix.lower()[1:]
    if ext not in RAW:return ALIASES.get(ext,ext.upper() or '其他')
    brand=BY_EXT.get(ext)
    if not brand:
        brand=next((name for prefix,name in MAKES.items() if prefix in make.lower()),make[:24] or '未知品牌')
    return brand+' · '+ext.upper()

def metadata(path):
    from shooting import capture
    make,camera,taken=capture(path)
    return dict(kind=category(path,make),camera=camera,taken=taken)

def kind(i):
    return i.get('kind') or category(i['path'])

def options(records):
    counts=Counter(kind(i) for i in records)
    raw=[k for k in sorted(counts) if ' · ' in k]
    yield '', '全部格式',sum(counts.values())
    if raw:
        yield '*','全部 RAW',sum(counts[k] for k in raw)
        for k in raw:yield k,k,counts[k]
    for k in sorted(counts.keys()-set(raw)):yield k,k,counts[k]

def matches(i,key):
    return not key or (' · ' in kind(i) if key=='*' else kind(i)==key)

def components(unique):
    """Join matching pairs, including indirect links between burst frames."""
    import numpy as np
    n=len(unique)
    parent=list(range(n))
    def root(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]]
            k=parent[k]
        return k
    if n<2:return parent
    features=np.empty((n,305),dtype='f')
    for k,i in enumerate(unique):
        f=i['feature']
        features[k]=np.frombuffer(base64.b64decode(f),dtype='<f4') if isinstance(f,str) else f
    gray=features[:,:256]
    norm=np.linalg.norm(gray,axis=1)
    shape=gray/np.maximum(norm[:,None],1e-6)
    colors=features[:,256:304]
    energy=np.einsum('ij,ij->i',colors,colors)
    aspect=features[:,304]
    times=np.array([i.get('taken',0) for i in unique],dtype=np.int64)
    cameras={}
    device=np.array([cameras.setdefault(i.get('camera'),len(cameras)+1) if i.get('camera') else 0 for i in unique])
    # Bounded blocks avoid allocating an N x N matrix for a large import.
    for start in range(0,n,256):
        a=slice(start,min(n,start+256))
        for off in range(0,start+1,512):
            b=slice(off,min(a.stop,off+512))
            corr=shape[a]@shape[b].T
            dist=energy[a,None]+energy[b]-2*(colors[a]@colors[b].T)
            ratio=np.abs(aspect[a,None]-aspect[b])
            textured=(norm[a,None]>.13)&(norm[b]>.13)
            same=(device[a,None]!=0)&(device[a,None]==device[b])&(times[a,None]>0)&(times[b]>0)
            gap=np.abs(times[a,None]-times[b])
            strong=((corr>=.86)&(dist<.115))|((corr>=.96)&(dist<.38))
            # Fine edges can shift on a pan while large color blocks stay very close.
            strong|=(corr>=.72)&(dist<.015)&(ratio<.05)
            burst=same&(((gap<=4)&(corr>=.55)&(dist<.125))|
                        ((gap<=15)&(corr>=.73)&(dist<.105)))
            # Low contrast alone is insufficient evidence for a match.
            flat=(~textured)&(dist<.001)&(np.abs(norm[a,None]-norm[b])<.05)&((corr>.90)|((norm[a,None]<.02)&(norm[b]<.02)))
            links=(ratio<.12)&((textured&(strong|burst))|flat)
            # Columns span two row blocks. Only the overlapping tail needs masking.
            if start<b.stop:
                links[:,start-off:]&=np.arange(start,a.stop)[:,None]>np.arange(start,b.stop)
            for r in np.flatnonzero(links.any(axis=1)):
                k=root(start+int(r))
                for j in np.flatnonzero(links[r]):
                    z=root(off+int(j))
                    if z!=k:
                        parent[max(k,z)]=min(k,z)
                        k=min(k,z)
    return [root(k) for k in range(n)]

def rank(i):
    return A.rank_key(i,True)

def clamp_limit(value):
    try:return max(1,min(MAX_LIMIT,int(value)))
    except (ValueError,TypeError,OverflowError):return DEFAULT_LIMIT

def recommend(records,minimum=DEFAULT_MINIMUM,limit=DEFAULT_LIMIT,include_copies=False):
    """Apply one budget per group before filtering. Prefer distinct frames."""
    limit=clamp_limit(limit)
    count=0
    used=Counter()
    extra=[]
    for i in records:
        i['minimum']=minimum
        i['limit']=limit
        passed=A.eligible(i) and (i['score_units'] if 'score_units' in i else i['score']*4)>=minimum*4
        i['best']=passed and not i['dup'] and i['rank']<=limit
        if limit==1 and i.get('tied') and 'levels' in i and not i.get('review',{}).get('pick'):
            i['best']=False
        count+=i['best']
        if include_copies and i['group']:
            if i['best']:used[i['group']]+=1
            elif i['dup'] and passed and not (limit==1 and i.get('tied')):extra.append(i)
    # Catalog order is by group, then score. Exact copies only fill spare slots.
    for i in extra:
        key=i['group']
        if used[key]<limit:
            i['best']=True
            used[key]+=1
            count+=1
    return count

def group(items,minimum=DEFAULT_MINIMUM,limit=DEFAULT_LIMIT,include_copies=False):
    copies={}
    for i in items:copies.setdefault(i['hash'],[]).append(i)
    valid=[g for g in copies.values() if not g[0].get('pending')]
    unique=[g[0] for g in valid]
    clusters={}
    for h,files in copies.items():
        if files[0].get('pending'):clusters[h]=[files]
    for k,files in zip(components(unique),valid):
        clusters.setdefault(k,[]).append(files)
    return order_groups(clusters.values(),minimum,limit,include_copies)

def rerank(items,minimum,limit,include_copies):
    # Reuse group IDs when a user changes only the rubric.
    clusters={}
    for i in items:
        key=i['group'] or i['hash']
        clusters.setdefault(key,{}).setdefault(i['hash'],[]).append(i)
    return order_groups((list(x.values()) for x in clusters.values()),minimum,limit,include_copies)

def order_groups(clusters,minimum,limit,include_copies):
    groups=[]
    for cluster in clusters:
        A.compare(cluster)
        ordered=sorted(cluster,key=lambda c:(rank(c[0]),not c[0].get('review',{}).get('pick',False),c[0]['hash']))
        g=[]
        for pos,files in enumerate(ordered):
            head=files[0]
            neighbors=[ordered[j][0] for j in (pos-1,pos+1) if 0<=j<len(ordered)]
            near='score_units' in head and any(A.close(head,t) for t in neighbors)
            tie=A.eligible(head) and any(rank(head)==rank(t) for t in neighbors)
            for idx,i in enumerate(files):
                i.update(dup=idx>0,rank=pos+1,near=near,tied=tie)
                g.append(i)
        groups.append(g)
    groups.sort(key=len,reverse=True)
    for number,g in enumerate(groups,1):
        for i in g:
            i['group']=number if len(g)>1 else 0
            i['count']=len(g)
        recommend(g,minimum,limit,include_copies)
    # Merge each scene's established order. Compare the leading frames of
    # different scenes on theme, viewpoint and composition for equal totals.
    import heapq
    streams=[iter([i for i in g if A.eligible(i) and not i['dup']]) for g in groups]
    ranked=list(heapq.merge(*streams,key=A.rank_key))
    prior=None
    for idx,i in enumerate(ranked):
        same=bool(prior and i['group'] and i['group']==prior['group'])
        if prior is None or A.rank_key(i,same)!=A.rank_key(prior,same):place=idx+1
        prior=i
        i['place']=place
        i['cross_near']='score_units' in i and any(A.close(i,ranked[j]) for j in (idx-1,idx+1) if 0<=j<len(ranked))
    for g in groups:
        for i in g:
            if i['dup'] or not A.eligible(i):
                i.pop('place',None)
                i['cross_near']=False
    return groups

"""Offline single-frame judging. Units are quarter points; None is not zero."""
from datetime import datetime
from functools import cache
from comments import critique,compare_note
import base64
import semantics as S

RULE='离线摄影评分 v1.0'
MODEL='本地画面分析 2.1'
WEIGHTS=(20,20,15,15,15,15)
NAMES=('主题与信息','构图与视觉层次','瞬间与细节','光线与色调','视角与辨识度','技术与交付')
STATUS=('合格','待核验','不合格','无法评分')
SOURCES=('成片直接可见','图注陈述','对照帧验证','画面推断','待核验')
TASK=dict(category='通用',purpose='屏幕选图',target=2048,verify='',lines=[70,80,90])
BANDS=('常规未入选','备选','入选候选','终评候选')
ANCHORS=(
 ('主要内容难以辨明','可辨对象，关系不清','题材或情绪可读','线索指向具体关系或处境','多处线索形成鲜明表达，能指出不可缺少的细节'),
 ('误裁或遮挡妨碍观看','背景、重叠或边缘争夺注意','重点可辨，基本有序','背景或留白支持明确的观看顺序','位置与比例共同完成表达，改变裁切会损失信息'),
 ('错过关键状态，无法辨认','遮挡或姿态削弱表达','状态可用，易被替代','具体动作、投影或细节增加信息','状态不可替代，能说明错开时机会失去的关系'),
 ('光色遮蔽关键信息','明暗或色彩干扰观看','内容可读，调性一致','局部光色或灰阶区分层次、引导视线','光色是表达关键，能指出改变后会失去什么'),
 ('取景妨碍理解','视角遗漏信息或造成遮挡','视角完整，观察较常规','取景揭示易被忽视的信息','特定机位或尺度揭示鲜明关系，常规视角会丢失'),
 ('关键区域无法使用','技术缺陷影响交付','有瑕疵，目标尺寸仍可读','关键区域达到用途，次要区域有轻微缺陷','目标尺寸下细节与有意的模糊、颗粒均受控'))

def stamp():
    return datetime.now().astimezone().isoformat(timespec='seconds')

def grade(levels,weights=WEIGHTS):
    if len(levels)!=len(weights) or any(x is not None and (type(x)!=int or not 0<=x<=4) for x in levels):
        raise ValueError('每项只能为 0～4 整数档或待评')
    lo=sum(x*w for x,w in zip(levels,weights) if x is not None)
    hi=lo+sum(4*w for x,w in zip(levels,weights) if x is None)
    return lo,hi

def fmt(units):
    return f'{units/4:.2f}'

def text(i):
    if i.get('status')==STATUS[3] or i.get('pending'):return STATUS[3]
    if 'range_units' not in i:return str(i.get('score','—'))
    a,b=i['range_units']
    return fmt(a) if a==b else f'{fmt(a)}–{fmt(b)}'

def outcome(units,lines):
    return BANDS[sum(units>=4*t for t in lines)]

def summary(i,levels,status,task):
    low,high=grade(levels)
    ok=status==STATUS[0] and low==high
    i.update(status=status,levels=levels,range_units=[low,high] if status!=STATUS[3] else None,
             score_units=low if ok else None,score=low/4 if ok else None,
             parts=[None if v is None else w*v/4 for w,v in zip(WEIGHTS,levels)],
             outcome=outcome(low,task['lines']) if ok else status if status!=STATUS[0] else '待评',
             weakness=bool(ok and low>=task['lines'][2]*4 and min(levels)<2))

def eligible(i):
    return not i.get('pending') and i.get('score') is not None and i.get('status',STATUS[0])==STATUS[0]

def rank_key(i,same=False):
    if not eligible(i):return (1,)
    order=(2,1,5) if same else (0,4,1)
    levels=i.get('levels',[0]*6)
    units=i['score_units'] if 'score_units' in i else round(i['score']*4)
    return (0,-units,*(-levels[k] for k in order))

def close(a,b):
    return (a['hash']!=b['hash'] and eligible(a) and eligible(b)
            and abs(a['score_units']-b['score_units'])<=8)

def near_frames(item,items):
    def key(i):
        same=bool(item['group'] and item['group']==i['group'])
        return (not same,abs(i['score_units']-item['score_units']),rank_key(i,same))
    return sorted([i for i in items if not i['dup'] and close(item,i)],key=key)

@cache
def _observation_constants():
    import numpy as np
    yy,xx=np.mgrid[:12,:12]
    border=(xx==0)|(xx==11)|(yy==0)|(yy==11)
    return np.array([.299,.587,.114],dtype='f'),yy,xx,border

def observe(im,rgb=None,y=None):
    """Measurements at the declared render size, no saliency-based claims of semantics."""
    import numpy as np
    if rgb is None:rgb=np.asarray(im.resize((144,144)),dtype='f')/255
    luma,yy,xx,border=_observation_constants()
    if y is None:y=rgb@luma
    def pool(z):
        return z.reshape(12,12,12,12,*z.shape[2:]).mean((1,3))
    def smooth(z):
        a=np.pad(z,1,mode='edge')
        return sum(a[j:j+12,k:k+12] for j in range(3) for k in range(3))/9
    lum=pool(y)
    edge=pool(np.hypot(*np.gradient(y)))
    chroma=pool(rgb)-lum[:,:,None]
    color=np.linalg.norm(chroma-chroma.mean((0,1)),axis=2)
    sal=smooth(.45*abs(lum-lum.mean())+.55*color+abs(lum-smooth(lum))+2.4*edge)
    mass=np.maximum(sal-.74*sal.mean(),0)**2
    py,px=np.unravel_index(sal.argmax(),sal.shape)
    area=(xx-px)**2+(yy-py)**2<=6
    weights=mass/(mass.sum()+1e-9)
    name=('左上','上方','右上','左侧','中心','右侧','左下','下方','右下')[int(py//4*3+px//4)]
    p,q=np.percentile(y,[2,98])
    # Keep a local crop at the requested scale instead of measuring sharpness on a thumbnail.
    x0,y0=int(im.width*(px+.5)/12),int(im.height*(py+.5)/12)
    r=max(12,min(196,min(im.size)//6))
    crop=im.crop((max(0,x0-r),max(0,y0-r),min(im.width,x0+r),min(im.height,y0+r)))
    fine=np.asarray(crop.convert('L'),dtype='f')/255
    sharp=0
    if min(fine.shape)>=4:
        grad=np.hypot(*np.gradient(fine))
        lap=abs(4*fine[1:-1,1:-1]-fine[2:,1:-1]-fine[:-2,1:-1]-fine[1:-1,2:]-fine[1:-1,:-2])
        sharp=.55*np.percentile(grad,94)+.45*np.percentile(lap,94)
    values=dict(isolation=(sal[area].mean()-sal[~area].mean())/(sal.mean()+.01),
            focus=weights[area].sum(),rim=weights[border].sum(),span=q-p,
            layers=lum.std(),edge=edge[area].mean(),local=lum[area].mean(),
            rest=lum[~area].mean(),color=color[area].mean(),sharp=sharp,
            clip=pool(((y<.009)|(y>.991)).astype('f'))[area].mean(),
            diversity=sal.std()/(sal.mean()+.01),texture=edge.mean())
    return dict(zone=name,**{k:round(float(v),5) for k,v in values.items()})

def step(value,thresholds):
    return sum(value>=cut for cut in thresholds)

def automatic(i,local_delta,spread,peers,distinct=""):
    m=i['metrics'];render=i['render']
    task=i['task'];target=task['target'];span=m['span']
    flat=span<.035 and m['texture']<.003 and m['color']<.02
    sep=m['isolation'];focus=m['focus'];rim=m['rim']
    separation=abs(m['local']-m['rest'])
    # Scoring domains are separate: e.g. local sharpness affects delivery alone.
    theme=step(.65*sep+.35*focus,[.035,.13,.36,.82])
    layout=step(.53*min(1,focus*2)+.47*(1-rim),[.19,.38,.56,.88])
    moment=step(m['edge']+min(local_delta,.08)*.50,[.003,.017,.048,.115])
    light=step(.34*span+.36*separation+.19*min(1,m['color']*4)+.11*min(1,m['layers']*5),[.045,.16,.35,.595])
    view=step(m['diversity']+.65*min(spread,.55),[.045,.13,.32,.64])
    if local_delta<.036:moment=min(moment,3)
    if not peers:view=min(view,3)
    if flat:theme=layout=moment=light=view=0
    tech=step(m['sharp'],[.0015,.008,.027,.084])
    if m['clip']>.42:tech=min(tech,1)
    elif m['clip']>.14:tech=min(tech,2)
    size=max(render['size'])
    short=size<target
    if (short and render['preview']) or size<min(target,render['native']) or size>target:
        tech=None
    elif short:tech=min(2,tech)
    levels=[theme,layout,moment,light,view,tech]
    types=[3,3,2 if peers else 3,3,2 if peers else 3,4 if tech is None else 0]
    reasons=critique(i,levels,local_delta,spread,peers,distinct,flat)
    S.boost(i,levels,reasons,types,local_delta,distinct)
    return levels,reasons,types

def compare(cluster):
    import numpy as np
    heads=[files[0] for files in cluster if not files[0].get('pending') and 'metrics' in files[0]]
    changes=S.changes(heads)
    differences={}
    if len(heads)>1:
        a=np.array([np.frombuffer(base64.b64decode(i['feature']),dtype='<f4')[:256] for i in heads])
        delta=np.abs(a-a.mean(0))
        for i,lo,sp in zip(heads,np.partition(delta,-12,axis=1)[:,-12:].mean(1),np.linalg.norm(delta,axis=1)):
            differences[i['hash']]=(float(lo),float(sp))
    # Compute group reference once. Exact duplicates get one vote.
    baseline={k:sum(row['metrics'][k] for row in heads)/len(heads) for k in ('local','rest','span','rim','sharp')} if len(heads)>1 else {}
    for files in cluster:
        first=files[0]
        if 'metrics' not in first and not first.get('pending'):continue
        review=next((i['review'] for i in files if i.get('review')),None)
        for i in files:
            if i.get('pending'):
                summary(i,[None]*6,STATUS[3],i.get('task',TASK))
                continue
            auto,reasons,types=automatic(i,*differences.get(i['hash'],(0,0)),max(0,len(heads)-1),changes.get(i["hash"]))
            i.pop('comparison',None)
            if baseline and not changes.get(i['hash']):
                note=compare_note(i,baseline,auto[5])
                if note:i['comparison']=note
            i.update(auto_levels=auto,auto_reasons=reasons,auto_types=types,model=MODEL+(" + CLIP / NanoDet / YuNet / MobileFaceNet" if i.get("ai") else ""),rule=RULE)
            if review:i['review']=review
            current=review or {}
            status=current.get('status',STATUS[1] if i['task']['verify'] else STATUS[0])
            summary(i,current.get('levels',auto),status,i['task'])

def preserve_old(i):
    # Convert only explicit old corrections. Keep the exact points for audit.
    if 'manual_parts' in i:
        prior=i.pop('manual_parts')
        i['legacy_manual']=prior
        levels=[min(range(5),key=lambda n:abs(n*w-4*p)) for w,p in zip(WEIGHTS,prior)]
        i['review']=dict(levels=levels,status=STATUS[0],time=stamp(),note='旧版人工校正按最近档位迁移，原分保留在历史中',
                         reasons=[f'原人工评分 {v}/{w}，旧版未记录文字依据，建议复核' for v,w in zip(prior,WEIGHTS)],
                         types=[4]*6,reviewer='旧版人工校正')
    for k in ('base_parts','auto_parts'):i.pop(k,None)

def snapshot(i):
    return {k:i[k] for k in ('hash','path','ai','ai_effect','task','rule','model','render','review','manual_parts','legacy_manual','auto_parts','minimum','limit','auto_levels',
                 'auto_reasons','auto_types','levels','parts','group','status','score_units','score','outcome','range_units','evaluated') if k in i}

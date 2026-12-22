"""Write short, evidence-led comments. Do not equate visual salience with a face."""
import semantics as S

def critique(i,levels,delta,spread,peers,distinct,flat):
    m=i['metrics']
    z=m['zone']
    tone=m['local']-m['rest']
    theme,layout,moment,light,view,tech=levels
    labels=S.genres(i)
    human='人物' in labels
    body=(i.get('ai') or {}).get('body',{})
    face,story,_,style=S.cues(i,True)
    where=body.get('zone','')
    portrait=human and where and (body['score']>=.4 or body.get('confirm',0)>.43)
    scenery=any(n.endswith('风光') for n in labels)
    contrast=body.get('tone',0)
    if portrait and '城市风光' in labels and contrast<-32:
        intro=f'{where}的剪影与明亮的城市背景分得很开，人物的姿态比表情更引人注意。'
    elif portrait and body['area']<.08 and contrast<-32:
        intro=(f'{where}的人影在亮处衬托下很清楚。' if not scenery else f'沿着景色看到{where}，才留意到那道深色的人影。')
    elif portrait and body.get('color') and body['area']>.05:
        intro=f"{where}人物身上的{body['color']}色调很醒目，目光会先在这里停一下。"
    elif portrait and body['area']>.08 and abs(contrast)>30:
        intro=f"{where}的人物比画面整体{'亮' if contrast>0 else '暗'}，轮廓从环境里分了出来。"
    elif portrait and body['area']<.055:
        intro=f'{where}的人影占得很小，却给这片空间标出了尺度。'
    elif portrait and body['area']>.38:
        intro=f'人物占了画面很大一部分，第一眼会先看{where}的身影。'
    elif human and scenery:
        intro='有了人物作对照，景物的远近和大小更容易读出来。'
    elif portrait:
        intro=f'看过{where}的人物，再回头看周围的环境，才更容易读懂这一刻。'
    elif theme>=3:
        intro=f'{z}的'+('亮部' if tone>.11 else '暗部' if tone<-.11 else '色彩' if m['color']>.12 else '轮廓')+'先抓住了视线，和周围拉开了距离。'
    elif scenery and m['layers']<.115:
        intro=f'风景里的明暗过渡很缓，{z}有些起伏，画面的安静感就从这里来。'
    elif scenery and m['span']>.66:
        intro=f'这张风景里，{z}的明暗反差先吸引了视线，远近的层次也随之展开。'
    elif theme==2:intro=f'视线先落在{z}，但别处的反差也不弱，主次还可以拉开些。'
    else:intro='几处明暗分量相近，第一眼很难确定该停在哪里。'
    if portrait and scenery and body['area']<.04:
        composition='人物只占一小块，周围的景色因此有了可比较的尺度。'
    elif portrait and where!='中部' and m['rim']<.35:
        composition=f'人物靠{where}，另一侧留出了交代环境的空间。'
    elif m['rim']>.44:
        composition=f'画面边缘很抢眼，试着稍收一点边，看看{z}的分量会不会改变。'
    elif layout>=3:
        composition=f'{z}的视觉重心很稳，四周留出的空间没有分散注意力。' if m['rim']<.22 else f'视线从{z}向外展开，边上的细节还留得住。'
    elif m['focus']<.18:composition='目光容易在几处来回走。裁掉一小部分边缘，再看视线会不会更集中。'
    else:composition=f'重点偏向{z}，裁切时要留意另一侧还能不能接住视线。'
    if distinct and delta>=.012:
        detail='同组里较少见到'+distinct.split('（')[-1].rstrip('）')+'，这是这张值得单独留下来比较的地方。'
    elif peers and delta<.012:
        detail='和同组照片相比，这一帧的变化很小。'+('可以把人物的姿态并排看一遍。' if human else '选一张细节更清楚的就够了。')
    elif peers and delta>=.036:
        detail='这张有几处和同组明显不同，值得并排细看'+('人物的动作。' if human else '光线落下的位置。')
    elif face and face!='表情待确认':detail=f'面部呈现出{face}，这个细节让人物更具体。'
    elif story in S.ACTIONS:detail='这一帧最值得看的是可能的'+story+'，前后两秒或许会有不同的意味。'
    elif moment>=3:detail=f'{z}的细节经得起多看一眼，缩小后仍能分出轮廓。'
    elif moment==2:detail=f'{z}的轮廓辨得出来，更细的变化还不太明显。'
    else:detail=f'{z}的细节很轻，单看这一帧，留下印象的更多是大块明暗。'
    if portrait and contrast<-32 and body['area']<.08:
        color='暗部的形状比面部细节更重要，提亮时可以保留这份反差。'
    elif tone>.18:color=f'{z}比周围亮出一截，目光很自然地被引到这里。'
    elif tone<-.18:color=f'{z}沉在暗调里，较亮的部分把它的轮廓衬了出来。'
    elif m['color']>.13:color=f'{z}靠颜色和周围分开，明暗反差倒在其次。'
    elif m['span']<.32:color='明暗靠得很近，画面显得柔和，细微的层次也容易混在一起。'
    elif m['layers']>.19:color='亮处和暗处各占了一定分量，即使缩小看，层次依然分明。'
    else:color=f'{z}和周围亮度接近，画面的节奏主要来自细小的明暗变化。'
    if portrait and '建筑' in labels and body['area']<.08:
        viewpoint='把人和建筑放在一起，空间有多大就有了参照。'
    elif peers and spread>.30:viewpoint='和同组相比，明暗块面的位置变化很大，这张有不同的观看顺序。'
    elif peers and spread<.1:viewpoint='同组几张的空间布局接近，单靠取景不太容易把这张认出来。'
    elif portrait and body['area']<.12:viewpoint='保留环境比单独放大人物更有意思，裁得太紧会丢掉空间感。'
    elif style=='突出局部细节':viewpoint=f'近看{z}的纹理比通看全图更有意思，这个局部值得保留。'
    elif view>=3:viewpoint=f'{z}和其余部分的疏密差别很明显，这是这张照片容易被记住的地方。'
    else:viewpoint='各处的形状和分量比较接近，换一个拍摄距离，前后关系可能会更清楚。'
    if tech is None:quality='当前预览不足以判断交付清晰度，需按目标尺寸再看。'
    elif m['clip']>.14:quality=f'{z}有部分'+('亮处' if m['local']>.65 else '暗处' if m['local']<.35 else '区域')+'几乎没有层次，交付前最好对照原片。'
    elif max(i['render']['size'])<i['task']['target']:quality='这张的像素尺寸小于交付目标，放大后要留意细节。'
    elif tech>=3:quality=f'按交付尺寸看，{z}的线条仍然清楚。'
    else:quality=f'{z}的边缘偏软，放到原大看看，是否影响了你想保留的细节。'
    if flat:return ['画面接近单色，难以看出具体内容。','没有足够的明暗差异来引导视线。','目前看不出可辨认的细节。','最亮和最暗的部分几乎融在一起。','缺少能看出取景差别的轮廓。',quality]
    return [intro,composition,detail,color,viewpoint,quality]

def compare_note(i,ref,tech):
    m=i['metrics']
    z=m['zone']
    if m['span']<.035:return ''
    change=(m['local']-m['rest'])-(ref['local']-ref['rest'])
    if abs(change)>.010:
        if m['local']<m['rest'] and change<0:
            return f'和同组相比，{z}的暗部与周围反差稍大，轮廓更突出。'
        if m['local']>m['rest'] and change>0:
            return f'这一帧{z}的亮部更显眼。并排看时，视线会更早落到这里。'
        if abs(m['local']-m['rest'])<abs(ref['local']-ref['rest']):
            return f'同组里，这张{z}与周围的明暗过渡更柔和，轮廓也没那么抢眼。'
    if m['rim']>ref['rim']+.075:return '和旁边几帧相比，边缘更容易分散视线，可以先比较裁切。'
    if m['rim']<ref['rim']-.075:return '这一帧边缘的干扰更少，视线容易留在画面里。'
    if m['span']>ref['span']+.05:return '这一帧从亮到暗拉得更开，和同组相比反差更鲜明。'
    if m['span']<ref['span']-.05:return '和同组相比，这一帧的调子更柔和，大块明暗的分界也淡了一些。'
    if tech is not None and ref['sharp']>.01 and m['sharp']>1.3*ref['sharp']:
        return f'同组对照时，{z}的线条更清楚。不妨放大到原尺寸确认。'
    return ''

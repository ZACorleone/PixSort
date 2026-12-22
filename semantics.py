"""Conservative interpretation of local model outputs. No inference at browse time."""
import localvision as V

UNKNOWN='待确认'
HUMAN={'人物','纪实','街头','运动','舞台演出','婚礼'}
ACTIONS={'人物对视或交谈','亲密互动','协作与照料','劳动或专注操作','行走或奔跑','庆祝或集体活动','运动中的瞬间','舞台动作','动物间互动','动物行为'}

def tag(i,key,strong=False):
    ai=i.get('ai') or {}
    if ai.get('version') not in (V.VERSION,'clip-b32-int8-1') or i.get('pending'):return ''
    value=ai.get('tags',{}).get(key)
    if not value:return ''
    name,similarity,gap,agree=value
    if strong:
        return name if agree and similarity>=.205 and gap>=.006 else ''
    return name if similarity>=.185 and gap>=(.002 if agree else .005) else ''

def genres(i):
    ai=i.get('ai') or {}
    m=i.get('metrics',{})
    if i.get('pending') or ai.get('version') not in (V.VERSION,'clip-b32-int8-1'):return (UNKNOWN,)
    if m.get('span',1)<.035 and m.get('texture',1)<.003 and m.get('color',1)<.02:return (UNKNOWN,)
    tags=ai.get('tags',{})
    top,score,gap,agree=tags.get('genre',('',0,0,False))
    g=tag(i,'genre')
    body=ai.get('body') or {}
    prob=body.get('score',0)
    area=body.get('area',0)
    confirm=body.get('confirm',0)
    figure=tag(i,'figure',True)=='有人'
    portrait=tag(i,'people',True)=='人物可见'
    # A silhouette can be significant at a small scale. Require independent support.
    human=bool(ai.get('face_seen') or prob>=.60 or
               (confirm>=.45 and (prob>=.35 or figure)) or
               (prob>=.42 and (portrait or top in HUMAN or (figure and area<.30)) and area>.002) or
               (prob>=.30 and figure and area<=.01) or
               (top in HUMAN and (portrait or (figure and prob>=.23))) or
               (top=='人物' and agree and gap>=.008 and score>=.21))
    if 'body' not in ai:human=bool(g=='人物' or top in HUMAN and ai.get('expression') and (g or tag(i,'people')=='人物可见'))
    if g=='人物' and not human:g=''
    labels=[g] if g and g!='其他' else []
    if human and '人物' not in labels:labels.append('人物')
    scene=tag(i,'setting',True)
    candidates=tags.get('alternatives',[])
    # A scene can be a co-subject, even when person recognition wins the first vote.
    if scene in ('自然风光','城市风光','街头') and scene not in labels:
        support=any(n==scene and max(v,whole)>=max(.206,score-.021) for n,v,whole in candidates)
        if (support or (human and area<.32 and tags['setting'][2]>=.016)) and not (
            scene.endswith('风光') and any(n.endswith('风光') for n in labels)):
            labels.append(scene)
    if not labels and top in ('街头','建筑','城市风光','自然风光') and top==scene:labels.append(top)
    # Allow compatible themes rather than automatically taking the top N classes.
    for n,v,whole in candidates[:3]:
        if n in labels or min(v,whole)<max(.211,score-.009):continue
        if (n=='建筑' and (scene in ('城市风光','街头') or g=='抽象' and tag(i,'style')=='强调空间秩序')
            or n=='纪实' and human and tag(i,'story',True) in ACTIONS
            or n=='运动' and human and tag(i,'story',True)=='运动中的瞬间'
            or n=='舞台演出' and human and tag(i,'story',True)=='舞台动作'
            or n=='动物' and scene=='自然风光' and tag(i,'nature',True) in ACTIONS):
            labels.append(n)
    return tuple(labels[:3]) or (g or UNKNOWN,)

def genre(i):
    return genres(i)[0]

def title(i):
    return ' · '.join(genres(i))

def cues(i,strong=False):
    labels=genres(i);g=labels[0]
    if g==UNKNOWN:return ('',)*4
    person='人物' in labels
    face=i['ai'].get('expression','') if person else ''
    story=tag(i,'story',strong) if person else tag(i,'nature',strong) if g=='动物' else ''
    if story=='静态场景' or (story in ('人物对视或交谈','亲密互动','协作与照料') and not tag(i,'story',True)):story=''
    theme=tag(i,'theme',strong)
    if theme in ('人与环境','人物神态','日常生活','情感与关系') and not person:theme=''
    if theme=='人物神态' and not face:theme=''
    if not theme and face and story=='面向镜头的摆姿':theme='人物神态'
    if theme=='物件与质感' and g not in ('静物美食','建筑','抽象','花草微距','交通工具'):theme=''
    if theme=='速度与力量' and g not in ('运动','交通工具','动物','街头','舞台演出'):theme=''
    if theme=='自然与季节' and g not in ('自然风光','动物','花草微距'):theme=''
    style=tag(i,'style',strong)
    if style=='营造剪影' and i['metrics']['local']>.4:style=''
    if not theme and not strong:
        if story=='动物间互动':theme='动物间的关系'
        elif story=='栖息环境':theme='动物与栖息地'
        elif story in ('人物对视或交谈','亲密互动','协作与照料'):theme='人物关系'
        elif style=='以光色渲染氛围':theme='光影氛围'
        elif style=='强调空间秩序':theme='空间与秩序'
    return face,story,theme,style

def boost(i,levels,reasons,types,delta,distinct):
    i.pop('ai_effect',None)
    if levels[5] is None or levels[5]<2:return
    face,story,theme,style=cues(i,True)
    clear=face and face!='表情待确认'
    action=story in ACTIONS
    if not tag(i,'genre',True) and not (clear and (action or story=='面向镜头的摆姿')):return
    # Reward a change in expression only if both frames have a readable face.
    if distinct and (1<=levels[2]<=2 and delta>=.012 or levels[2]==3 and delta>=.036 and action):
        k=2
        clue='同组出现不同的'+distinct+'，局部细节也有变化'
    elif 1<=levels[0]<=2 and levels[1]>=2 and levels[3]>=2 and i['metrics']['focus']>=.16:
        k=0
        if clear and theme in ('人物神态','情感与关系'):
            clue=face+'与「'+theme+'」的线索一致'
        elif action and theme and (theme in ('人与环境','日常生活','情感与关系','速度与力量') or genre(i)=='动物'):
            clue=story+'为「'+theme+'」提供线索'
        elif style=='交代环境' and story in ('栖息环境','环境中的独处','行走或奔跑'):
            clue=story+'与环境取景相呼应'
        elif (theme,style) in {('光影氛围','以光色渲染氛围'),('秩序与几何','强调空间秩序'),('速度与力量','强调动势'),('物件与质感','突出局部细节')}:
            clue='「'+theme+'」与「'+style+'」的取景线索一致'
        else:return
    else:return
    levels[k]+=1
    i['ai_effect']=('主题与信息' if k==0 else '瞬间与细节')+'提高 1 档，'+clue
    types[k]=3

def changes(items):
    pairs={}
    from collections import Counter
    expressions=Counter()
    actions=Counter()
    for i in items:
        face,story,_,_=cues(i,True)
        if face=='表情待确认':face=''
        if story not in ACTIONS:story=''
        if face:expressions[face]+=1
        if story:actions[story]+=1
        pairs[i['hash']]=(face,story)
    return {h:('表情线索（'+face+'）' if face and expressions[face]<max(expressions.values()) else
               '动作线索（'+story+'）' if story and actions[story]<max(actions.values()) else '') for h,(face,story) in pairs.items()}

def short_note(i):
    if i.get('pending'):return '暂时无法读取照片。'
    manual=i.get('review') or {}
    if manual:return manual.get('note') or next((t for t in manual.get('reasons',[]) if t),'已采用人工评分。')
    text=i.get('auto_reasons') or []
    if len(text)<6:return ''
    m=i.get('metrics',{})
    body=(i.get('ai') or {}).get('body',{})
    if m.get('clip',0)>.14:extra=5
    elif i.get('comparison'):return text[0]+i['comparison']
    elif i.get('count',0)>1:extra=2
    elif '人物' in (labels:=genres(i)):
        if '城市风光' in labels and body.get('tone',0)<-32:extra=3
        elif '建筑' in labels and body.get('area',1)<.08:extra=4
        elif body.get('tone',0)<-32:extra=3
        elif body.get('area',1)<.12:extra=4
        else:extra=2 if m.get('edge',0)>.04 else 1
    elif m.get('rim',0)>.44:extra=1
    elif m.get('span',1)<.32 or m.get('color',0)>.13:extra=3
    elif m.get('edge',0)>.036:extra=2
    else:extra=4
    return text[0]+text[extra]

def describe(i):
    face,story,theme,style=cues(i,True)
    body=(i.get('ai') or {}).get('body',{})
    lines=[title(i),short_note(i)]
    if '人物' in genres(i):
        if face and face!='表情待确认':lines.append('面部可见的特征接近「'+face+'」。单凭这一帧，无法确定人物当时的心情。')
        elif body:lines.append('人物在画面'+body['zone']+'，面部细节不足以判断表情。')
        else:lines.append('画面里能辨出人物，表情还看不真切。')
    if story:lines.append('从画面看，可能拍到了「'+story+'」。')
    if theme or style:lines.append('创作意图推测    '+('这张照片让我想到「'+theme+'」。' if theme else '')+('取景上更倾向于'+style+'。' if style else ''))
    if i.get('ai_effect') and not i.get('review'):lines.append('评分依据    '+i['ai_effect']+'。')
    if i.get('review'):lines.append('当前采用你的人工复评。')
    if not i.get('ai'):lines.append('本次只能依据画面明暗和细节判断。接入原片后可重新导入。')
    return '\n\n'.join(filter(None,lines))

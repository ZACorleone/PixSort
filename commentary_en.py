"""Render machine-generated evidence from existing and new catalogs in English."""
import re
import languages as lang
import semantics as S
from languages import tr

# Match only whole generated statements. Never translate free-form user notes.
_TEMPLATES = """
{}的剪影与明亮的城市背景分得很开，人物的姿态比表情更引人注意。|The silhouette on the {} stands out against the bright city. The pose draws more attention than the expression.
{}的人影在亮处衬托下很清楚。|A bright backdrop outlines the figure at the {}.
沿着景色看到{}，才留意到那道深色的人影。|The dark figure at the {} emerges as the eye travels through the landscape.
{}人物身上的{}色调很醒目，目光会先在这里停一下。|At the {}, the figure’s {} tones catch the eye first.
{}的人物比画面整体{}，轮廓从环境里分了出来。|The figure at the {} looks {} than its surroundings, making the outline clear.
{}的人影占得很小，却给这片空间标出了尺度。|The small figure at the {} gives the space a sense of scale.
人物占了画面很大一部分，第一眼会先看{}的身影。|The figure fills much of the frame and draws the eye to the {}.
有了人物作对照，景物的远近和大小更容易读出来。|The figure makes depth and scale easier to read.
看过{}的人物，再回头看周围的环境，才更容易读懂这一刻。|The figure at the {} and its surroundings together give context to this moment.
{}的{}先抓住了视线，和周围拉开了距离。|At the {}, the {} stands out against the surroundings.
风景里的明暗过渡很缓，{}有些起伏，画面的安静感就从这里来。|Gentle tonal changes around the {} give this scene a quiet feel.
这张风景里，{}的明暗反差先吸引了视线，远近的层次也随之展开。|Contrast at the {} attracts the eye and reveals depth.
视线先落在{}，但别处的反差也不弱，主次还可以拉开些。|The {} draws the eye first, but contrast elsewhere competes for attention.
几处明暗分量相近，第一眼很难确定该停在哪里。|Several areas have similar visual weight, leaving no clear starting point.
人物只占一小块，周围的景色因此有了可比较的尺度。|The small figure gives the surrounding landscape a sense of scale.
人物靠{}，另一侧留出了交代环境的空间。|The figure sits at the {}, leaving room on the other side for context.
画面边缘很抢眼，试着稍收一点边，看看{}的分量会不会改变。|The edges draw attention. Try a tighter crop to see how it affects the {}.
{}的视觉重心很稳，四周留出的空间没有分散注意力。|The {} holds attention, with enough space around it.
视线从{}向外展开，边上的细节还留得住。|The eye travels outward from the {}, with detail still visible near the edges.
目光容易在几处来回走。裁掉一小部分边缘，再看视线会不会更集中。|The eye moves between several points. Try a small crop to concentrate attention.
重点偏向{}，裁切时要留意另一侧还能不能接住视线。|The emphasis is at the {}. Check the balance across the frame when cropping.
同组里较少见到{}，这是这张值得单独留下来比较的地方。|This frame shows something uncommon in its group, worth comparing separately — {}.
和同组照片相比，这一帧的变化很小。可以把人物的姿态并排看一遍。|Little changes across this group. Compare the poses side by side.
和同组照片相比，这一帧的变化很小。选一张细节更清楚的就够了。|Little changes across this group. Choose the frame with clearer detail.
这张有几处和同组明显不同，值得并排细看人物的动作。|Several areas differ from nearby frames. Compare the gestures side by side.
这张有几处和同组明显不同，值得并排细看光线落下的位置。|Several areas differ from nearby frames. Compare where the light falls.
面部呈现出{}，这个细节让人物更具体。|The visible features suggest {}, adding character to the portrait.
这一帧最值得看的是可能的{}，前后两秒或许会有不同的意味。|The frame suggests {}. Nearby moments may read differently.
{}的细节经得起多看一眼，缩小后仍能分出轮廓。|Detail at the {} stays distinct even at a smaller size.
{}的轮廓辨得出来，更细的变化还不太明显。|The outline at the {} is visible, though finer detail is faint.
{}的细节很轻，单看这一帧，留下印象的更多是大块明暗。|Fine detail at the {} is subtle. Large tonal areas dominate.
暗部的形状比面部细节更重要，提亮时可以保留这份反差。|Shadow shapes carry more weight than facial detail. Preserve that contrast when brightening.
{}比周围亮出一截，目光很自然地被引到这里。|Extra brightness at the {} naturally draws the eye.
{}沉在暗调里，较亮的部分把它的轮廓衬了出来。|Brighter surroundings define the darker shape at the {}.
{}靠颜色和周围分开，明暗反差倒在其次。|Color separates the {} from its surroundings more than brightness does.
明暗靠得很近，画面显得柔和，细微的层次也容易混在一起。|Close tonal values give a soft look and can merge subtle layers.
亮处和暗处各占了一定分量，即使缩小看，层次依然分明。|Light and dark areas both carry weight. The layers read clearly at small sizes.
{}和周围亮度接近，画面的节奏主要来自细小的明暗变化。|Brightness at the {} is close to its surroundings. Subtle shifts create rhythm.
把人和建筑放在一起，空间有多大就有了参照。|The figure gives the architecture a sense of scale.
和同组相比，明暗块面的位置变化很大，这张有不同的观看顺序。|The arrangement of light and shade changes the viewing order compared with this group.
同组几张的空间布局接近，单靠取景不太容易把这张认出来。|Similar framing makes this shot hard to distinguish from others in the group.
保留环境比单独放大人物更有意思，裁得太紧会丢掉空间感。|The surroundings add interest. A tight crop would lose the sense of space.
近看{}的纹理比通看全图更有意思，这个局部值得保留。|The texture at the {} rewards a closer look and is worth keeping.
{}和其余部分的疏密差别很明显，这是这张照片容易被记住的地方。|The change in visual density at the {} makes this image memorable.
各处的形状和分量比较接近，换一个拍摄距离，前后关系可能会更清楚。|Shapes carry similar weight throughout. A different shooting distance may clarify depth.
当前预览不足以判断交付清晰度，需按目标尺寸再看。|Check sharpness at delivery size. This preview is insufficient.
{}有部分{}几乎没有层次，交付前最好对照原片。|At the {}, some {} show almost no tonal detail. Check the original before delivery.
这张的像素尺寸小于交付目标，放大后要留意细节。|Resolution is below the delivery target. Check details when enlarging.
按交付尺寸看，{}的线条仍然清楚。|Lines at the {} remain clear at delivery size.
{}的边缘偏软，放到原大看看，是否影响了你想保留的细节。|Edges at the {} look soft. Check important details at 100%.
画面接近单色，难以看出具体内容。|The nearly uniform frame makes the subject hard to identify.
没有足够的明暗差异来引导视线。|Too little tonal contrast to guide the eye.
目前看不出可辨认的细节。|No distinct detail is visible.
最亮和最暗的部分几乎融在一起。|Light and dark areas nearly merge.
缺少能看出取景差别的轮廓。|Too few outlines to distinguish the framing.
和同组相比，{}的暗部与周围反差稍大，轮廓更突出。|Shadows at the {} have stronger contrast than in nearby frames.
这一帧{}的亮部更显眼。并排看时，视线会更早落到这里。|Highlights at the {} stand out sooner in a side-by-side comparison.
同组里，这张{}与周围的明暗过渡更柔和，轮廓也没那么抢眼。|Tonal transitions at the {} are softer than in nearby frames.
和旁边几帧相比，边缘更容易分散视线，可以先比较裁切。|The edges distract more than in nearby frames. Compare crops first.
这一帧边缘的干扰更少，视线容易留在画面里。|Fewer distractions at the edges keep the eye inside this frame.
这一帧从亮到暗拉得更开，和同组相比反差更鲜明。|This frame has stronger contrast than its group.
和同组相比，这一帧的调子更柔和，大块明暗的分界也淡了一些。|This frame has softer tones and gentler transitions than its group.
同组对照时，{}的线条更清楚。不妨放大到原尺寸确认。|Lines at the {} look clearer than in nearby frames. Check at 100%.
原人工评分 {}/{}，旧版未记录文字依据，建议复核|Previous manual score {}/{}. No written reason was recorded. Review recommended.
{}提高 1 档，同组出现不同的{}（{}），局部细节也有变化|{} gained one level for a change in {} ({}) and local detail.
{}提高 1 档，{}与「{}」的线索一致|{} gained one level because {} supports the theme of {}.
{}提高 1 档，{}为「{}」提供线索|{} gained one level because {} suggests {}.
{}提高 1 档，{}与环境取景相呼应|{} gained one level because {} fits the environmental framing.
{}提高 1 档，「{}」与「{}」的取景线索一致|{} gained one level because {} fits the use of {}.
"""
_PARTS={'亮':'brighter','暗':'darker','亮部':'highlight','暗部':'shadow','色彩':'color',
        '轮廓':'outline','亮处':'highlights','暗处':'shadows','区域':'areas',
        '动作线索':'action','表情线索':'expression'}
_PATTERNS=[]
for line in _TEMPLATES.strip().splitlines():
    source,target=line.split('|')
    _PATTERNS.append((re.compile('(.+?)'.join(map(re.escape,source.split('{}')))),target))


def reason(text):
    if lang.UI=='zh':return text
    for pattern,target in _PATTERNS:
        found=pattern.fullmatch(text)
        if found:return target.format(*(_PARTS.get(k,tr(k)) for k in found.groups()))
    return tr(text)


def short_note(item):
    if lang.UI=='zh':return S.short_note(item)
    if item.get('pending'):return 'Cannot read this photo yet.'
    if item.get('review'):return tr(S.short_note(item))
    auto=item.get('auto_reasons',[])
    if not auto:return ''
    text=S.short_note(item)
    return ' '.join(reason(part) for part in (auto[0],text[len(auto[0]):]) if part)


def describe(item):
    if lang.UI=='zh':return S.describe(item)
    face,story,theme,style=S.cues(item,True)
    body=(item.get('ai') or {}).get('body',{})
    lines=[lang.genre_title(item),short_note(item)]
    if '人物' in S.genres(item):
        if face and face!='表情待确认':
            lines.append(f'The visible features resemble {tr(face)}. One frame cannot establish how someone felt.')
        elif body:lines.append(f'The figure is at the {tr(body["zone"])}. Facial detail is limited.')
        else:lines.append('A person is visible. The expression is unclear.')
    if story:lines.append(f'The image may show {tr(story)}.')
    if theme:lines.append(f'Possible theme — {tr(theme)}.')
    if style:lines.append(f'Framing suggests {tr(style)}.')
    if item.get('review'):lines.append('Your manual review is in use.')
    elif item.get('ai_effect'):lines.append(reason(item['ai_effect']))
    if not item.get('ai'):lines.append('Only tonal and detail cues were available. Reimport when the original is accessible.')
    return '\n\n'.join(filter(None,lines))

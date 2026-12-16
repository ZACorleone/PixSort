"""Optional file exports. Never rewrite originals or catalog data."""
import csv
from pathlib import Path
import assessment as A
import library as L
from languages import tr, guide, genre_title

def _cell(value):
    # Keep file and album names literal in Excel.
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    return value

def export(folder, lang, records=None, ratings=None):
    def t(key): return tr(key, lang)
    is_guide = records is None
    stem, ext = (t('择影使用说明'), '.txt') if is_guide else (t('择影选片清单'), '.csv')
    for n in range(10000):
        path = Path(folder) / (stem + (f' ({n})' if n else '') + ext)
        try:
            stream = path.open('x', encoding='utf-8-sig', newline='')
        except FileExistsError:
            continue
        try:
            with stream:
                if is_guide:
                    stream.write(t('择影使用说明') + '\r\n\r\n' + guide(lang).replace('\n','\r\n'))
                else:
                    writer = csv.writer(stream)
                    writer.writerow([t(k) for k in ('文件名','分类','摄影题材','星级','总分','推荐','评审结果','组号')])
                    for item in records:
                        albums = ' / '.join(L.members(item)) or t('未分类' if 'album' in item else '未入库')
                        row = [Path(item['path']).name, albums, genre_title(item,lang),
                               ratings.get(item)/2 or '', t(A.text(item)),
                               t('是' if item.get('best') else '否'), t(item.get('outcome','')), item.get('group') or '']
                        writer.writerow(map(_cell, row))
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return path
    raise FileExistsError(t('同名文件过多'))

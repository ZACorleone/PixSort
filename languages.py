"""Display and generated file languages are separate from the stored photo model."""
import json
from pathlib import Path
from PySide6.QtCore import QLibraryInfo, QTranslator
from strings_en import EN, GUIDES

UI = 'zh'
FILES = 'zh'
CHOICES = {'zh': '简体中文', 'en': 'English'}


def tr(key, lang=None):
    return EN.get(key, key) if (lang or UI) == 'en' else key


def guide(lang=None):
    return GUIDES[lang or UI]


def file_type(kind):
    return ' · '.join(tr(part) for part in kind.split(' · '))


def genre_title(record, lang=None):
    import semantics
    return ' · '.join(tr(name, lang) for name in semantics.genres(record))


def configure(app, ui, files):
    global UI, FILES
    UI, FILES = ui, files
    app.setApplicationDisplayName(tr('择影'))
    if getattr(app, 'pixsort_translator', None):
        app.removeTranslator(app.pixsort_translator)
        app.pixsort_translator = None
    if ui == 'zh':
        qt = QTranslator()
        if qt.load('qtbase_zh_CN', QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
            app.installTranslator(qt)
            app.pixsort_translator = qt


def load(app, root, home=None):
    try:
        default = ((home or root.parent) / 'install-language.txt').read_text('utf-8-sig').strip()
    except (OSError,UnicodeError):
        default = 'zh'
    if default not in CHOICES:
        default = 'zh'
    try:
        prefs = json.loads((root / 'language.json').read_text('utf8'))
        ui, files = prefs.get('ui'), prefs.get('files')
    except (OSError, ValueError, AttributeError):
        ui = files = default
    configure(app, ui if ui in tuple(CHOICES) else default,
              files if files in tuple(CHOICES) else default)


def save(app, root, ui, files):
    if ui not in CHOICES or files not in CHOICES:
        raise ValueError('Unknown language')
    path = root / 'language.json'
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(dict(ui=ui, files=files)), 'utf8')
    temp.replace(path)
    configure(app, ui, files)

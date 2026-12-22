"""Editorial type in logical pixels, including Windows offscreen rendering."""
from functools import lru_cache
from pathlib import Path
import sys
from PySide6.QtGui import QFont,QFontDatabase,QGuiApplication

CHAT_FONTS = ('STZhongsong', 'Cormorant Garamond', 'Instrument Serif', 'Georgia', 'STSong', 'SimSun', 'Microsoft YaHei UI', 'Segoe UI Symbol')
SERIF_FONTS = ('Instrument Serif', 'Cormorant Garamond', 'STZhongsong', 'STSong', 'Georgia', 'SimSun', 'Microsoft YaHei UI')
TITLE_SERIF_FONTS = ('STZhongsong', 'Instrument Serif', 'Cormorant Garamond', 'STSong', 'Georgia', 'Microsoft YaHei UI')
SCORE_SERIF_FONTS = ('Cormorant Garamond', 'Instrument Serif', 'STZhongsong', 'STSong', 'Georgia', 'Microsoft YaHei UI')
MONO_FONTS = ('IBM Plex Mono', 'Cascadia Mono', 'Consolas', 'STZhongsong', 'Microsoft YaHei UI')

def register_windows_fonts():
    app=QGuiApplication.instance()
    if not app or app.property('fontsReady'):
        return
    folder=Path(__file__).with_name('fonts')
    for pattern in ('*.ttf','*.otf'):
        for path in sorted(folder.glob(pattern)):
            QFontDatabase.addApplicationFont(str(path))
    if sys.platform=='win32' and app.platformName()=='offscreen':
        for name in ('STZHONGS.TTF','STSONG.TTF','msyh.ttc',
                     'segoeui.ttf','seguisym.ttf','consola.ttf','georgia.ttf','georgiai.ttf'):
            path=Path('C:/Windows/Fonts')/name
            if path.is_file():QFontDatabase.addApplicationFont(str(path))
    app.setProperty('fontsReady',True)

def css_families(names):
    return ','.join('"'+name+'"' for name in names)

def _font(names,pixels,italic=False):
    return QFont(_font_prototype(names,pixels,italic))

@lru_cache(maxsize=64)
def _font_prototype(names,pixels,italic):
    font=QFont()
    font.setFamilies(names)
    font.setPixelSize(pixels)
    font.setWeight(QFont.Normal)
    font.setItalic(italic)
    font.setHintingPreference(QFont.PreferDefaultHinting if names==MONO_FONTS else QFont.PreferNoHinting)
    return font

def text_font(pixels):return _font(CHAT_FONTS,pixels)
def serif_font(pixels,italic=False):return _font(SCORE_SERIF_FONTS if italic else SERIF_FONTS,pixels,italic)
def title_serif_font(pixels):return _font(TITLE_SERIF_FONTS,pixels)
def mono_font(pixels):return _font(MONO_FONTS,pixels)

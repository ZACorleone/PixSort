"""Qt logical pixels follow the system DPI scale, including on mixed-DPI displays."""
from PySide6.QtGui import QFont

# Windows chat body text uses the system UI face and a Simplified Chinese fallback.
CHAT_FONTS=('Segoe UI','Microsoft YaHei UI','Microsoft YaHei','微软雅黑','Segoe UI Symbol')

def css_families(names):
    return ','.join('"'+name+'"' for name in names)

def text_font(pixels):
    font=QFont()
    font.setFamilies(CHAT_FONTS)
    font.setPixelSize(pixels)
    font.setWeight(QFont.Normal)
    return font

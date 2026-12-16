"""One bounded thumbnail decoder; all QPixmap operations stay on the GUI thread."""
from PySide6.QtCore import QThread,Qt
from PySide6.QtGui import QImage
import engine

class ThumbReader(QThread):
    def run(self):
        self.image=None
        _,_,path,_,limit=self.task
        try:
            edge=min(640,max(300,round(limit.width()*1.25)))
            im=engine.read(path,edge)
            if self.isInterruptionRequested():return
            img=QImage(im.tobytes(),im.width,im.height,im.width*3,QImage.Format_RGB888)
            if img.width()>limit.width() or img.height()>limit.height():
                self.image=img.scaled(limit,Qt.KeepAspectRatio,Qt.SmoothTransformation)
            else:self.image=img.copy()
        except Exception:
            self.image=None

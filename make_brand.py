"""Build the Windows icon and the brand exports without using the photo library."""
import os,struct
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import QBuffer,QByteArray,QIODevice
from PySide6.QtWidgets import QApplication
from brand import SIZES,symbol

def ico():
    offset=6+16*len(SIZES)
    directory=struct.pack('<HHH',0,1,len(SIZES))
    frames=[]
    for size in SIZES:
        data=QByteArray();buffer=QBuffer(data)
        buffer.open(QIODevice.WriteOnly)
        if not symbol(size).save(buffer,'PNG'):raise OSError('PNG encode failed')
        buffer.close()
        directory+=struct.pack('<BBBBHHII',size%256,size%256,0,0,1,32,len(data),offset)
        offset+=len(data);frames.append(bytes(data))
    return directory+b''.join(frames)


if __name__=='__main__':
    q=QApplication([])
    Path(__file__).with_name('pixsort.ico').write_bytes(ico())

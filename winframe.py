"""Keep the Windows resize frame and let the workspace header occupy the caption."""
import ctypes
from ctypes import wintypes
import sys
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtWidgets import QApplication, QPushButton

user32 = None
if sys.platform == 'win32':
    user32 = ctypes.WinDLL('user32')
    for proc in (user32.DefWindowProcW, user32.SendMessageW):
        proc.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        proc.restype = wintypes.LPARAM
    user32.ScreenToClient.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.POINT))
    user32.ClientToScreen.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.POINT))
    user32.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    user32.IsZoomed.argtypes = (wintypes.HWND,)

WM_NCCALCSIZE, WM_NCHITTEST = 0x83, 0x84
WM_NCMOUSEMOVE, WM_NCLBUTTONDOWN, WM_NCLBUTTONDBLCLK = 0xa0, 0xa1, 0xa3
WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_NCMOUSELEAVE = 0x200, 0x201, 0x2a2
HTCLIENT, HTCAPTION, HTMAXBUTTON = 1, 2, 9
HTTOP, HTTOPLEFT, HTTOPRIGHT = 12, 13, 14


def client_point(msg):
    # WM_NCHITTEST uses signed screen coordinates, including on secondary monitors.
    pt = wintypes.POINT(ctypes.c_short(msg.lParam).value, ctypes.c_short(msg.lParam >> 16).value)
    user32.ScreenToClient(msg.hWnd, ctypes.byref(pt))
    return pt


class WorkspaceWindow:
    """Shared by the main widget and the single/comparison dialogs."""
    unified = False

    def __init__(self, *args):
        super().__init__(*args)
        hints = QApplication.styleHints()
        self.unified = (QApplication.platformName() == 'windows' and
                        hints.accessibility().contrastPreference()
                        != Qt.ContrastPreference.HighContrast)
        if self.unified:
            self.setWindowFlag(Qt.WindowMinMaxButtonsHint)

    def changeEvent(self, event):
        super().changeEvent(event)
        if self.unified and event.type() == QEvent.WindowStateChange and hasattr(self, 'bar'):
            self.bar.sync_controls()

    def nativeEvent(self, kind, message):
        if not self.unified:
            return super().nativeEvent(kind, message)
        msg = wintypes.MSG.from_address(int(message))
        code = msg.message
        if code == WM_NCCALCSIZE and msg.wParam:
            # Let Windows calculate the side and bottom insets. A maximized
            # window also extends one resize border above the work area.
            rect = wintypes.RECT.from_address(msg.lParam)
            x, y = rect.left, rect.top
            user32.DefWindowProcW(msg.hWnd, code, msg.wParam, msg.lParam)
            rect.top = y + (rect.left - x if user32.IsZoomed(msg.hWnd) else 0)
            return True, 0
        if not hasattr(self, 'bar') or not self.bar.isVisible() or self.isFullScreen():
            return super().nativeEvent(kind, message)
        if code == WM_NCHITTEST:
            pt = client_point(msg)
            scale = self.devicePixelRatioF()
            x, y = int(pt.x // scale), int(pt.y // scale)
            if 0 <= x < self.width() and 0 <= y < self.bar.height():
                if y < 5 and not user32.IsZoomed(msg.hWnd):
                    if x < 8:
                        return True, HTTOPLEFT
                    if x >= self.width() - 8:
                        return True, HTTOPRIGHT
                    return True, HTTOP
                child = self.childAt(QPoint(x, y))
                if hasattr(self.bar, 'maximize') and child is self.bar.maximize:
                    return True, HTMAXBUTTON  # Windows 11 snap layouts
                if isinstance(child, QPushButton) or child is self.bar.views:
                    return True, HTCLIENT
                return True, HTCAPTION
        elif hasattr(self.bar, 'maximize') and code in (WM_NCLBUTTONDOWN, WM_NCLBUTTONDBLCLK) and msg.wParam == HTMAXBUTTON:
            # Give the Qt button normal mouse capture, including drag-out cancellation.
            pt = client_point(msg)
            user32.SendMessageW(msg.hWnd, WM_LBUTTONDOWN, 1, (pt.y << 16) | (pt.x & 0xffff))
            return True, 0
        elif hasattr(self.bar, 'maximize') and code in (WM_NCMOUSEMOVE, WM_MOUSEMOVE, WM_NCMOUSELEAVE):
            hover = code == WM_NCMOUSEMOVE and msg.wParam == HTMAXBUTTON
            button = self.bar.maximize
            if button.underMouse() != hover:
                button.setAttribute(Qt.WA_UnderMouse, hover)
                button.update()
        return super().nativeEvent(kind, message)

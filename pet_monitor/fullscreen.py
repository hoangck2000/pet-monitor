"""Phát hiện app toàn màn hình (game, video, trình chiếu) để thú cưng tự ẩn.

Cửa sổ đang dùng (foreground) được coi là toàn màn hình khi khung của nó phủ kín màn hình chứa nó
và nó không ở trạng thái phóng to thường (maximize), trừ khi khung khớp đúng màn hình.
Bỏ qua: desktop (Progman / WorkerW), taskbar, và cửa sổ của chính Pet Monitor.
"""
import ctypes
import os
from ctypes import wintypes

user32 = ctypes.windll.user32
IGNORE_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}
MONITOR_DEFAULTTONEAREST = 2


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD)]


def window_class(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def foreground_fullscreen():
    """True nếu cửa sổ đang dùng là một app khác đang toàn màn hình."""
    return fullscreen_monitor() is not None


def fullscreen_monitor():
    """Khung (left, top, right, bottom) của màn hình đang có app khác chiếm toàn màn hình, hoặc None."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd or window_class(hwnd) in IGNORE_CLASSES:
        return None
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == os.getpid():
        return None
    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    mon = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if not mon or not user32.GetMonitorInfoW(mon, ctypes.byref(info)):
        return None
    m = info.rcMonitor
    covers = rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom
    if not covers:
        return None
    exact = (rect.left, rect.top, rect.right, rect.bottom) == (m.left, m.top, m.right, m.bottom)
    # Cửa sổ phóng to (maximize) có viền ẩn tràn ra ngoài màn hình vài điểm ảnh: không phải toàn màn hình.
    return (m.left, m.top, m.right, m.bottom) if exact or not user32.IsZoomed(hwnd) else None

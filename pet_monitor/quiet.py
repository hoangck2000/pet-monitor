"""Không làm phiền: quyết định lúc nào thú cưng im lặng hoặc ẩn.

Ba nguồn (bật / tắt riêng trong Cài đặt > Chung > Không làm phiền):
- Đang gõ phím (quiet_typing): bỏ qua câu nói vu vơ, rút ngắn bong bóng đang hiện. Câu quan trọng vẫn nói.
  Nhận biết như tính năng "gõ phím theo bạn": GetLastInputInfo đổi mà chuột đứng yên = có phím.
- Windows đang Không làm phiền / trình chiếu (quiet_dnd): đọc trạng thái Focus / Do not disturb của Windows
  (WNF, không chính thức; máy không hỗ trợ thì coi như tắt) và SHQueryUserNotificationState.
- Theo giờ (quiet_hours, quiet_from -> quiet_to, qua nửa đêm được).
Hai nguồn sau làm theo quiet_mode: "silent" (vẫn đi lại, không nói, hoãn nhắc nghỉ) hoặc "hide" (ẩn hẳn).
"""
import ctypes
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
WNF_QUIET_HOURS = 0x0D83063EA3BF1C75  # WNF_SHEL_QUIETHOURS_ACTIVE_PROFILE_CHANGED: 0 tắt, 1 ưu tiên, 2 chỉ báo thức
QUNS_BUSY, QUNS_PRESENTATION, QUNS_QUIET_TIME = 2, 4, 6


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def last_input():
    """Thời điểm thao tác cuối (ms); None khi Windows không trả được (phiên không có người dùng, dịch vụ)."""
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    if not user32.GetLastInputInfo(ctypes.byref(li)):
        return None
    return li.dwTime


def cursor():
    p = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def windows_dnd():
    """True khi Windows đang Không làm phiền / Focus, hoặc đang trình chiếu."""
    try:
        ntdll = ctypes.WinDLL("ntdll")
        state, change = ctypes.c_uint64(WNF_QUIET_HOURS), ctypes.c_ulong()
        buf, size = ctypes.c_uint32(0), ctypes.c_ulong(4)
        if ntdll.NtQueryWnfStateData(ctypes.byref(state), None, None, ctypes.byref(change), ctypes.byref(buf),
                                     ctypes.byref(size)) == 0 and buf.value > 0:
            return True
    except (OSError, AttributeError):
        pass
    try:
        q = ctypes.c_int()
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(q)) == 0:
            # QUNS_QUIET_TIME (giờ đầu sau khi tạo tài khoản mới) không phải người dùng bật: bỏ qua
            return q.value == QUNS_PRESENTATION
    except (OSError, AttributeError):
        pass
    return False


def parse_hm(text, default):
    """'22:30' -> 1350 (phút trong ngày); sai định dạng -> default."""
    try:
        h, m = str(text).strip().split(":")
        h, m = int(h), int(m)
        if 0 <= h < 24 and 0 <= m < 60:
            return h * 60 + m
    except ValueError:
        pass
    return default


def in_hours(now_min, start, end):
    """now_min có nằm trong [start, end) không; end < start là qua nửa đêm (22:00 -> 07:00)."""
    if start == end:
        return False
    return start <= now_min < end if start < end else (now_min >= start or now_min < end)


class Quiet:
    def __init__(self, settings):
        self.settings = settings
        self.last, self.cur = last_input(), cursor()
        self.keys = []            # 1 nhịp (100 ms) có phím / 0 không, 3 giây gần nhất
        self.typing_until = 0.0
        self.dnd = False
        self.level = None         # None, "silent", "hide"
        self.reason = None        # "dnd" / "hours" (để test và hiển thị)

    @property
    def typing(self):
        return bool(self.settings.get("general.quiet_typing")) and time.time() < self.typing_until

    def tick(self, ticks):
        """Gọi mỗi nhịp logic (10 lần/giây)."""
        now_in, cur = last_input(), cursor()
        key = now_in is not None and self.last is not None and now_in != self.last and cur == self.cur
        self.keys = (self.keys + [1 if key else 0])[-30:]
        self.last, self.cur = now_in, cur
        if sum(self.keys[-20:]) >= 4:  # >= 4 nhịp có phím trong 2 giây: đang gõ; im thêm 4 giây sau phím cuối
            self.typing_until = time.time() + 4
        if ticks % 10 == 0:
            self.refresh()

    def refresh(self, now=None):
        g = self.settings.get
        self.dnd = bool(g("general.quiet_dnd")) and windows_dnd()
        t = time.localtime(now if now is not None else time.time())
        hours = bool(g("general.quiet_hours")) and in_hours(
            t.tm_hour * 60 + t.tm_min, parse_hm(g("general.quiet_from"), 22 * 60), parse_hm(g("general.quiet_to"), 7 * 60))
        self.reason = "dnd" if self.dnd else "hours" if hours else None
        mode = g("general.quiet_mode") if g("general.quiet_mode") in ("silent", "hide") else "silent"
        self.level = mode if self.reason else None

    def allows(self, important=False):
        """Có được nói câu này không."""
        if important:
            return self.level != "hide"
        return self.level is None and not self.typing

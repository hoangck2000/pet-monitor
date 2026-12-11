"""Nhật ký lỗi: %APPDATA%\\PetMonitor\\logs\\pet-monitor.log

- setup(): chuyển stderr (và stdout khi chạy pythonw / exe không có console) vào file log, mỗi dòng có giờ.
  File quá 1 MB thì đổi tên thành pet-monitor-<ngày giờ>.log (không xóa) rồi ghi file mới.
- Lỗi không bắt được (luồng chính, luồng phụ, callback Tk) đều ghi traceback vào log.
- exception(where): ghi traceback lỗi hiện tại; cùng một lỗi ở cùng chỗ chỉ ghi 3 lần đầu để log không phình.
"""
import sys
import threading
import time
import traceback

from store import HOME_DIR

LOG_DIR = HOME_DIR / "logs"
LOG_FILE = LOG_DIR / "pet-monitor.log"
MAX_BYTES = 1_000_000
_seen = {}


class _Stamped:
    """Luồng ghi: thêm giờ ở đầu mỗi dòng; ghi cả ra console gốc nếu có."""

    def __init__(self, fh, echo=None):
        self.fh, self.echo, self.bol = fh, echo, True

    def write(self, s):
        if not s:
            return 0
        out = []
        for part in s.splitlines(keepends=True):
            if self.bol:
                out.append(time.strftime("%Y-%m-%d %H:%M:%S "))
            out.append(part)
            self.bol = part.endswith("\n")
        try:
            self.fh.write("".join(out))
        except (OSError, ValueError):
            pass
        if self.echo is not None:
            try:
                self.echo.write(s)
            except Exception:
                pass
        return len(s)

    def flush(self):
        for f in (self.fh, self.echo):
            try:
                f and f.flush()
            except Exception:
                pass


def setup():
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_BYTES:
            LOG_FILE.rename(LOG_DIR / f"pet-monitor-{time.strftime('%Y%m%d-%H%M%S')}.log")
        fh = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    except OSError:
        return
    sys.stderr = _Stamped(fh, sys.__stderr__)
    if sys.stdout is None:
        sys.stdout = _Stamped(fh)
    sys.excepthook = lambda t, e, tb: _write("lỗi không bắt được", t, e, tb)
    threading.excepthook = lambda a: _write(f"lỗi ở luồng {a.thread.name if a.thread else '?'}",
                                            a.exc_type, a.exc_value, a.exc_traceback)
    print(f"[pet-monitor] start pid={__import__('os').getpid()}", file=sys.stderr)


def _write(where, etype, evalue, tb):
    key = (where, etype.__name__ if etype else "", str(evalue)[:120])
    _seen[key] = _seen.get(key, 0) + 1
    if _seen[key] > 3:
        return
    lines = "".join(traceback.format_exception(etype, evalue, tb))
    print(f"[pet-monitor] {where}:\n{lines.rstrip()}", file=sys.stderr)


def exception(where):
    """Ghi traceback của lỗi đang xử lý (gọi trong khối except)."""
    _write(where, *sys.exc_info())

"""Kiểm tra bản mới trên GitHub Releases.

- Tối đa một lần mỗi ngày, chạy ở luồng phụ (không làm đứng app), tắt được ở Cài đặt > Chung.
- Chỉ gửi một yêu cầu GET tới api.github.com, không gửi thông tin gì về máy hay người dùng.
- Có bản mới: con chính báo một lần cho mỗi phiên bản, menu khay có mục "Tải bản x.y.z".
Ghi nhớ ở %APPDATA%\\PetMonitor\\update.json: lần kiểm tra cuối, bản mới nhất, bản đã báo.
"""
import json
import threading
import time
import urllib.request
import webbrowser

from store import APP_VERSION, HOME_DIR, read_json, write_json

REPO = "hoangck2000/pet-monitor"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES = f"https://github.com/{REPO}/releases/latest"
STATE = HOME_DIR / "update.json"
EVERY = 24 * 3600


def parse(v):
    """'v1.2.0' -> (1, 2, 0); chuỗi lạ -> (0,)."""
    try:
        return tuple(int(x) for x in str(v).strip().lstrip("vV").split("-")[0].split(".")[:3])
    except ValueError:
        return (0,)


def newer(remote, local=APP_VERSION):
    return parse(remote) > parse(local)


def fetch(timeout=10):
    """(phiên bản, link trang Release) của bản mới nhất, hoặc None khi lỗi mạng."""
    req = urllib.request.Request(API, headers={"User-Agent": f"PetMonitor/{APP_VERSION}",
                                               "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        return str(data.get("tag_name", "")).lstrip("vV"), data.get("html_url") or RELEASES
    except Exception as e:  # không có mạng, bị chặn, GitHub lỗi: thử lại ngày mai
        print(f"[pet-monitor] update check: {e!r}", flush=True)
        return None


class Updater:
    def __init__(self, stage):
        self.stage = stage
        st = read_json(STATE)
        self.state = st if isinstance(st, dict) else {}
        self.busy = False
        self.result = None  # luồng phụ trả về đây; luồng Tk đọc trong poll()

    @property
    def available(self):
        v = self.state.get("latest")
        return v if v and newer(v) else None

    def poll(self):
        """Gọi định kỳ từ luồng Tk."""
        if self.result is not None:
            res, self.result = self.result, None
            if res:
                self.state["latest"], self.state["url"] = res
            self.state["checked_at"] = time.time()
            write_json(STATE, self.state)
            self.announce()
        if self.busy or not self.stage.settings.get("general.update_check"):
            return
        if time.time() - float(self.state.get("checked_at", 0)) >= EVERY:
            self.check()

    def check(self):
        self.busy = True

        def run():
            try:
                self.result = fetch() or False
            finally:
                self.busy = False
        threading.Thread(target=run, name="update-check", daemon=True).start()

    def announce(self):
        v = self.available
        if not v:
            return
        self.stage.tray.relabel()
        if self.state.get("announced") != v and self.stage.pets:
            self.state["announced"] = v
            write_json(STATE, self.state)
            import i18n
            self.stage.pets[0].say(i18n.tr("Có Pet Monitor {v} mới! Bấm icon ở khay để tải.").replace("{v}", v), 120, important=True)

    def open_page(self):
        webbrowser.open(self.state.get("url") or RELEASES)

"""Tự chạy cùng Windows: shortcut "Pet Monitor.lnk" trong thư mục Startup.

- Bật: tạo shortcut trỏ tới PetMonitor.exe (bản đóng gói) hoặc pythonw + PetMonitor.pyw.
- Tắt: chuyển shortcut sang %APPDATA%\\PetMonitor\\backup\\startup (không xóa).
- Shortcut mèo cũ "Meo Mua (Claude).lnk" cũng được chuyển sang đó, để không chạy hai app.
Không để file đổi đuôi (.old, .disabled) lại trong Startup: Windows mở MỌI file trong thư mục này lúc đăng nhập,
file đuôi lạ sẽ hiện hộp thoại "Bạn muốn mở bằng gì?" mỗi lần bật máy.
"""
import os
import shutil
import subprocess
import time
import sys
from pathlib import Path

STARTUP = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
PROGRAMS = STARTUP.parent
LINK = STARTUP / "Pet Monitor.lnk"
OLD = STARTUP / "Meo Mua (Claude).lnk"
BACKUP = Path(os.environ.get("APPDATA", "")) / "PetMonitor" / "backup" / "startup"
# file do bản cũ của chính app này để lại trong Startup
LEFTOVERS = [STARTUP / "Pet Monitor.lnk.disabled", STARTUP / "Meo Mua (Claude).lnk.old"]


def backup_path(name):
    dest = BACKUP / name
    if dest.exists():
        dest = BACKUP / f"{time.strftime('%Y%m%d-%H%M%S')} {name}"
    return dest


def target():
    """(exe, đối số, thư mục) để chạy app."""
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable)
        return str(exe), "", str(exe.parent)
    script = Path(__file__).resolve().parents[1] / "PetMonitor.pyw"
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return str(pyw if pyw.exists() else sys.executable), f'"{script}"', str(script.parent)


def make_shortcut(path, exe, args, cwd):
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:PM_LINK);"
          "$s.TargetPath=$env:PM_EXE;$s.Arguments=$env:PM_ARGS;$s.WorkingDirectory=$env:PM_CWD;"
          "$s.Description='Pet Monitor';$s.Save()")
    env = {**os.environ, "PM_LINK": str(path), "PM_EXE": exe, "PM_ARGS": args, "PM_CWD": cwd}
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                   creationflags=0x08000000, check=False, timeout=20)  # CREATE_NO_WINDOW


def sync(enabled, dry_run=False):
    """Đưa thư mục Startup về đúng trạng thái. dry_run=True: chỉ trả về danh sách việc sẽ làm."""
    plan = [("move", f, backup_path(f.name)) for f in LEFTOVERS + [OLD] if f.exists()]
    if enabled:
        plan.append(("shortcut", LINK))  # luôn ghi lại cho đúng đường dẫn hiện tại
        plan.append(("shortcut", PROGRAMS / "Pet Monitor.lnk"))  # Start Menu
    elif LINK.exists():
        plan.append(("move", LINK, backup_path(LINK.name)))
    if dry_run:
        return plan
    for step in plan:
        try:
            if step[0] == "move":
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.move(str(step[1]), str(step[2]))
            else:
                make_shortcut(step[1], *target())
        except Exception as e:
            print(f"[pet-monitor] autostart: {step[0]} {step[1]}: {e!r}", file=sys.stderr)
    return plan

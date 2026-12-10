"""Tự chạy cùng Windows: shortcut "Pet Monitor.lnk" trong thư mục Startup.

- Bật: tạo (hoặc lấy lại từ bản đã tắt) shortcut trỏ tới PetMonitor.exe (bản đóng gói) hoặc pythonw + PetMonitor.pyw.
- Tắt: đổi tên shortcut thành "Pet Monitor.lnk.disabled" (không xóa).
- Shortcut mèo cũ "Meo Mua (Claude).lnk" được đổi tên thành *.old (một lần), để không chạy hai app.
Chỉ đụng tới file trong thư mục Startup của người dùng hiện tại.
"""
import os
import subprocess
import sys
from pathlib import Path

STARTUP = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
PROGRAMS = STARTUP.parent
LINK = STARTUP / "Pet Monitor.lnk"
OFF = STARTUP / "Pet Monitor.lnk.disabled"
OLD = STARTUP / "Meo Mua (Claude).lnk"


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
    plan = []
    if OLD.exists():
        plan.append(("rename", OLD, OLD.with_suffix(".lnk.old")))
    if enabled:
        if OFF.exists() and not LINK.exists():
            plan.append(("rename", OFF, LINK))
        plan.append(("shortcut", LINK))  # luôn ghi lại cho đúng đường dẫn hiện tại
        plan.append(("shortcut", PROGRAMS / "Pet Monitor.lnk"))  # Start Menu
    elif LINK.exists():
        plan.append(("rename", LINK, OFF))
    if dry_run:
        return plan
    for step in plan:
        try:
            if step[0] == "rename":
                if step[2].exists():
                    continue
                step[1].rename(step[2])
            else:
                make_shortcut(step[1], *target())
        except Exception as e:
            print(f"[pet-monitor] autostart: {step[0]} {step[1]}: {e!r}", file=sys.stderr)
    return plan

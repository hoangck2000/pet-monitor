"""Chạy mọi bài test của Pet Monitor:  python tests/run_all.py

Mỗi file test chạy trong một tiến trình riêng, dùng thư mục dữ liệu tạm (không đụng cài đặt, shortcut Startup hay
~/.claude/settings.json thật). Các test mở cửa sổ thật trong vài giây. Đặt biến môi trường CI=1 để bỏ qua phép
đo FPS và phần đổi cửa sổ nền trước (máy ảo CI không đo được ổn định).
Thoát với mã 1 nếu có bài lỗi.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ["test_app.py", "test_quiet.py", "test_more.py", "test_dnd.py"]


def main():
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    total_ok = total_bad = 0
    failed = []
    for f in FILES:
        print(f"=== {f}", flush=True)
        try:
            r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / f)], env=env, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=300)
        except subprocess.TimeoutExpired as e:  # treo: in phần đã chạy để biết dừng ở đâu
            out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            print(out[-3000:])
            print(f"!!! {f} quá 300 giây, dừng")
            failed.append(f)
            continue
        lines = [ln for ln in r.stdout.splitlines() if re.match(r"(ĐẠT|LỖI|BỎ QUA|---)", ln)]
        print("\n".join(lines))
        m = re.search(r"--- (\d+) đạt, (\d+) lỗi", r.stdout)
        if m:
            total_ok += int(m.group(1))
            total_bad += int(m.group(2))
        if r.returncode != 0 or not m:
            failed.append(f)
            if not m:  # test chết giữa chừng: in phần cuối stderr để biết lý do
                print("\n".join(r.stderr.splitlines()[-25:]))
    print(f"=== tổng: {total_ok} đạt, {total_bad} lỗi" + (f"; file lỗi: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

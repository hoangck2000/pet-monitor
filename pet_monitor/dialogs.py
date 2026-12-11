"""Hộp thoại theo tông cửa sổ Cài đặt (thay cho hộp thoại Tk xám mặc định).

- ask_text(parent, title, message, initial="", hint="")  -> chuỗi, hoặc None khi hủy
- confirm(parent, title, message, yes, no, danger=False) -> True / False
- show(...)  hộp thoại chung; on_done=None thì chờ (modal) và trả về kết quả, có on_done thì gọi lại khi đóng.

Bàn phím: Tab chuyển nút, Enter = nút chính (nút cuối), Esc / nút X = hủy.
"""
import tkinter as tk

from PIL import ImageTk

from i18n import ui
from settings_ui import ACCENT, BORDER, CARD, FONT, INK, MUTED, SEMI, Button
from tray import pet_icon


def scale_of(widget):
    try:
        return max(1.0, widget.winfo_fpixels("1i") / 96)
    except tk.TclError:
        return 1.0


def show(parent, title, heading, message="", hint="", buttons=(), entry=None, on_done=None):
    """buttons: [(nhãn, giá trị, kiểu)] (kiểu: ghost / primary / danger); nút đầu là hủy, nút cuối là mặc định.
    entry: chuỗi ban đầu thì có ô nhập. Kết quả: (giá trị nút, chữ trong ô nhập hoặc None)."""
    k = scale_of(parent)
    w = tk.Toplevel(parent)
    w.withdraw()
    w.title(title or "Pet Monitor")
    w.configure(bg=CARD)
    w.resizable(False, False)
    w.attributes("-topmost", True)
    try:
        w.icon = [ImageTk.PhotoImage(pet_icon(n), master=w) for n in (16, 32)]
        w.iconphoto(False, *w.icon)
    except tk.TclError:
        pass
    result = []
    var = tk.StringVar(master=w, value=entry or "")

    def finish(value):
        if result:
            return
        result.append((value, var.get().strip() if entry is not None else None))
        try:
            w.grab_release()
        except tk.TclError:
            pass
        w.destroy()
        if on_done:
            on_done(*result[0])

    cancel = buttons[0][1] if buttons else None
    w.protocol("WM_DELETE_WINDOW", lambda: finish(cancel))
    body = tk.Frame(w, bg=CARD, padx=round(24 * k), pady=round(20 * k))
    body.pack(fill="both", expand=True)
    w.logo = ImageTk.PhotoImage(pet_icon(round(48 * k)), master=w)
    tk.Label(body, image=w.logo, bg=CARD).pack(side="left", anchor="n", padx=(0, round(16 * k)))
    col = tk.Frame(body, bg=CARD)
    col.pack(side="left", fill="both")
    wrap = round(320 * k)
    tk.Label(col, text=heading, bg=CARD, fg=INK, font=(SEMI, 13), justify="left", wraplength=wrap).pack(anchor="w")
    if message:
        tk.Label(col, text=message, bg=CARD, fg=INK, font=(FONT, 10), justify="left",
                 wraplength=wrap).pack(anchor="w", pady=(round(6 * k), 0))
    box = None
    if entry is not None:
        box = tk.Entry(col, textvariable=var, width=30, font=(FONT, 11), relief="flat", bg="#fbf8f3", fg=INK,
                       insertbackground=INK, highlightthickness=2, highlightbackground=BORDER, highlightcolor=ACCENT)
        box.pack(anchor="w", fill="x", pady=(round(10 * k), 0), ipady=round(4 * k))
    if hint:
        tk.Label(col, text=hint, bg=CARD, fg=MUTED, font=(FONT, 9), justify="left",
                 wraplength=wrap).pack(anchor="w", pady=(round(6 * k), 0))
    bar = tk.Frame(col, bg=CARD)
    bar.pack(anchor="e", pady=(round(16 * k), 0))
    btns = []
    for n, (label, value, kind) in enumerate(buttons):
        b = Button(bar, label, lambda v=value: finish(v), kind)
        b.pack(side="left", padx=(0 if n == 0 else round(8 * k), 0))
        btns.append(b)
    default = buttons[-1][1] if buttons else None
    w.bind("<Return>", lambda _e: finish(default) if w.focus_get() not in btns else None)
    w.bind("<Escape>", lambda _e: finish(cancel))
    w.update_idletasks()
    sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
    w.geometry(f"+{(sw - w.winfo_reqwidth()) // 2}+{(sh - w.winfo_reqheight()) // 3}")
    w.deiconify()
    w.lift()
    w.focus_force()
    if box is not None:
        box.focus_set()
        box.select_range(0, "end")
    elif btns:
        btns[-1].focus_set()
    if on_done is not None:
        return w
    try:
        w.grab_set()
    except tk.TclError:
        pass
    w.wait_window()
    return result[0] if result else (cancel, None)


def ask_text(parent, title, message, initial="", hint=""):
    value, text = show(parent, title, title, message, hint,
                       [(ui("cancel"), False, "ghost"), (ui("ok"), True, "primary")], entry=initial)
    return text if value else None


def confirm(parent, title, message, yes, no=None, danger=False):
    value, _ = show(parent, title, title, message, "",
                    [(no or ui("cancel"), False, "ghost"), (yes, True, "danger" if danger else "primary")])
    return bool(value)

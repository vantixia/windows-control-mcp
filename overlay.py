"""Claude's own visible cursor: a small arrow labelled "Claude" drawn in a
topmost, click-through, never-activated window.

It is excluded from screen capture (WDA_EXCLUDEFROMCAPTURE), so the user sees it
but Claude's own screenshots do not. Tk runs on its own thread; other threads only
talk to it through a queue.
"""
from __future__ import annotations

import ctypes
import queue
import threading
import time

import killswitch

ORANGE, GREY, KEY = "#D97757", "#8A8A8A", "#FF00FE"  # KEY = transparent colour
W, H = 96, 34
IDLE_HIDE_S = 15.0
GLIDE_STEPS, GLIDE_MS = 8, 14
TICK_MS = 40
WDA_EXCLUDEFROMCAPTURE = 0x11

user32 = ctypes.windll.user32


class ClaudeCursor:
    def __init__(self, state: killswitch.ControlState = killswitch.STATE):
        self._q: queue.Queue = queue.Queue()
        self._state = state
        self.ready = threading.Event()
        self.hwnd = 0
        self.capture_excluded = False
        threading.Thread(target=self._run, name="claude-cursor", daemon=True).start()

    # ---- called from any thread
    def move_to(self, x: int, y: int) -> None:
        self._q.put((int(x), int(y)))

    # ---- Tk thread
    def _run(self) -> None:
        import tkinter as tk
        import win32con
        import win32gui

        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-transparentcolor", KEY)
        root.attributes("-alpha", 0.0)
        root.configure(bg=KEY)
        canvas = tk.Canvas(root, width=W, height=H, bg=KEY, highlightthickness=0)
        canvas.pack()
        # Arrow tip at (1,1) = the action point.
        arrow = canvas.create_polygon(1, 1, 1, 22, 6, 17, 10, 26, 14, 24, 10, 15, 17, 15,
                                      fill=ORANGE, outline="white", width=1.5)
        label_bg = canvas.create_rectangle(19, 17, 70, 32, fill=ORANGE, outline="")
        canvas.create_text(44, 24, text="Claude", fill="white", font=("Segoe UI", 8, "bold"))
        root.geometry(f"{W}x{H}+0+0")
        root.update_idletasks()

        self.hwnd = int(root.wm_frame(), 16)
        ex = win32gui.GetWindowLong(self.hwnd, win32con.GWL_EXSTYLE)
        ex |= (win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_TOOLWINDOW
               | 0x08000000)  # WS_EX_NOACTIVATE
        win32gui.SetWindowLong(self.hwnd, win32con.GWL_EXSTYLE, ex)
        self.capture_excluded = bool(user32.SetWindowDisplayAffinity(self.hwnd, WDA_EXCLUDEFROMCAPTURE))
        self.ready.set()

        pos = {"x": 0, "y": 0, "last": 0.0, "shown": False, "paused": None}

        def show(visible: bool):
            if visible != pos["shown"]:
                root.attributes("-alpha", 1.0 if visible else 0.0)
                pos["shown"] = visible

        def place(x, y):
            root.geometry(f"+{x}+{y}")
            pos["x"], pos["y"] = x, y

        def glide(tx, ty, step=1):
            sx, sy = pos["x"], pos["y"]
            if not pos["shown"] or step >= GLIDE_STEPS:
                place(tx, ty)
                return
            f = step / GLIDE_STEPS
            place(round(sx + (tx - sx) * f), round(sy + (ty - sy) * f))
            root.after(GLIDE_MS, glide, tx, ty, step + 1)

        def tick():
            target = None
            try:
                while True:
                    target = self._q.get_nowait()
            except queue.Empty:
                pass
            if target:
                glide(*target)
                pos["last"] = time.time()
                show(True)
                root.lift()
            paused = self._state.is_paused()
            if paused != pos["paused"]:
                colour = GREY if paused else ORANGE
                canvas.itemconfigure(arrow, fill=colour)
                canvas.itemconfigure(label_bg, fill=colour)
                pos["paused"] = paused
            if pos["shown"] and time.time() - pos["last"] > IDLE_HIDE_S:
                show(False)
            root.after(TICK_MS, tick)

        root.after(TICK_MS, tick)
        root.mainloop()

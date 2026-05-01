"""
Tool: SuperbAI approve
Category: Workflow Automation
Description: A component of the SuperbAI approve tool.
"""

import tkinter as tk
from tkinter import messagebox
import threading
import time
import pyautogui
import keyboard
import sys
import ctypes

# ── Multi-monitor fix: tell Windows this process is DPI-aware ───────────────
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)   # per-monitor DPI aware
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# ── Config ───────────────────────────────────────────────────────────────────
HOTKEY_TOGGLE   = "F8"    # start / stop the clicker
HOTKEY_P1       = "F9"    # snap Point 1 at current mouse position
HOTKEY_P2       = "F10"   # snap Point 2 at current mouse position
CLICK_DELAY_1   = 1.0     # seconds between click-1 → click-2
CLICK_DELAY_2   = 5.0     # seconds between click-2 → click-1 (next loop)

pyautogui.FAILSAFE = True  # move mouse to top-left corner to emergency stop
pyautogui.PAUSE   = 0.0

# ── Colours ──────────────────────────────────────────────────────────────────
BG     = "#1a1a2e"
CARD   = "#16213e"
ACCENT = "#0f3460"
PINK   = "#e94560"
TEXT   = "#eaeaea"
MUTED  = "#8892a4"
GREEN  = "#4ade80"
RED    = "#f87171"
YELLOW = "#fbbf24"


class AutoClickerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Auto Clicker")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.95)

        self.point1: tuple | None = None
        self.point2: tuple | None = None
        self.running = False
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

        self._build_ui()
        self._register_hotkeys()

        # Position window on primary screen, near top-right
        self.root.update_idletasks()
        w = self.root.winfo_width()
        sw = self.root.winfo_screenwidth()
        self.root.geometry(f"+{sw - w - 30}+40")

    # ── UI ───────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self.root.configure(bg=BG)

        # ── Header ──
        hdr = tk.Frame(self.root, bg=ACCENT, pady=10)
        hdr.pack(fill="x")
        tk.Label(hdr, text="🖱  Auto Clicker",
                 font=("Segoe UI", 14, "bold"), bg=ACCENT, fg=TEXT).pack()
        tk.Label(hdr,
                 text=f"{HOTKEY_TOGGLE} = Start/Stop   {HOTKEY_P1} = Set Pt 1   {HOTKEY_P2} = Set Pt 2",
                 font=("Segoe UI", 7, "bold"), bg=ACCENT, fg=MUTED).pack(pady=(2, 0))

        # ── Instructions ──
        info = tk.Frame(self.root, bg="#0d1b2a", pady=6)
        info.pack(fill="x", padx=0)
        tk.Label(info,
                 text="  📌  Hover mouse over a spot on ANY screen,\n"
                      "  then press F9 (Point 1) or F10 (Point 2).",
                 font=("Segoe UI", 8), bg="#0d1b2a", fg=YELLOW,
                 justify="left").pack(anchor="w", padx=10)

        # ── Point rows ──
        self._make_point_row(1)
        tk.Label(self.root,
                 text=f"     ⬇  wait {CLICK_DELAY_1:.0f} s",
                 font=("Segoe UI", 8), bg=BG, fg=MUTED).pack(anchor="w", padx=16)
        self._make_point_row(2)
        tk.Label(self.root,
                 text=f"     ⬇  wait {CLICK_DELAY_2:.0f} s  →  repeat",
                 font=("Segoe UI", 8), bg=BG, fg=MUTED).pack(anchor="w", padx=16)

        # ── Status ──
        sep = tk.Frame(self.root, bg=ACCENT, height=1)
        sep.pack(fill="x", pady=(10, 0))

        self.lbl_status = tk.Label(self.root, text="● Stopped",
                                   font=("Segoe UI", 10, "bold"), bg=BG, fg=RED)
        self.lbl_status.pack(pady=(8, 2))

        self.lbl_cycle = tk.Label(self.root, text="Cycles: 0",
                                  font=("Segoe UI", 8), bg=BG, fg=MUTED)
        self.lbl_cycle.pack()

        # ── Toggle button ──
        self.btn_toggle = tk.Button(
            self.root,
            text=f"▶  Start  ({HOTKEY_TOGGLE})",
            font=("Segoe UI", 11, "bold"),
            bg=GREEN, fg="#111", bd=0, cursor="hand2",
            activebackground="#22c55e", activeforeground="#111",
            pady=10, padx=20,
            command=self._toggle,
        )
        self.btn_toggle.pack(fill="x", padx=12, pady=(8, 12))

        # Emergency stop note
        tk.Label(self.root, text="⚡ Move mouse to top-left corner to emergency stop",
                 font=("Segoe UI", 7), bg=BG, fg=MUTED).pack(pady=(0, 6))

    def _make_point_row(self, num: int):
        frame = tk.Frame(self.root, bg=CARD)
        frame.pack(fill="x", padx=12, pady=(8 if num == 1 else 2, 2))

        icon = "①" if num == 1 else "②"
        key  = HOTKEY_P1 if num == 1 else HOTKEY_P2

        left = tk.Frame(frame, bg=CARD)
        left.pack(side="left", padx=10, pady=8, fill="x", expand=True)

        tk.Label(left, text=f"  Point {num}  [{key}]",
                 font=("Segoe UI", 9, "bold"), bg=CARD, fg=MUTED).pack(anchor="w")

        lbl = tk.Label(left, text=f"{icon}  Not set",
                       font=("Segoe UI", 10), bg=CARD, fg=RED)
        lbl.pack(anchor="w")

        # Manual "set now" button (reads mouse position immediately)
        btn = tk.Button(
            frame,
            text=f"📍 {key}",
            font=("Segoe UI", 9),
            bg=ACCENT, fg=TEXT, bd=0, cursor="hand2",
            activebackground=PINK, activeforeground=TEXT,
            padx=8, pady=6,
            command=lambda n=num: self._snap_point(n),
        )
        btn.pack(side="right", padx=10, pady=8)
        btn.bind("<Enter>", lambda e, b=btn: b.config(bg=PINK))
        btn.bind("<Leave>", lambda e, b=btn: b.config(bg=ACCENT))

        if num == 1:
            self.lbl_p1 = lbl
            self.btn_p1 = btn
        else:
            self.lbl_p2 = lbl
            self.btn_p2 = btn

    # ── Capture logic (hotkey: no window interaction, works on any screen) ───
    def _snap_point(self, num: int):
        """Record mouse position RIGHT NOW — no minimize, works on any monitor."""
        if self.running:
            return

        # Use ctypes to get the TRUE raw cursor pos (handles DPI scaling correctly)
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        x, y = pt.x, pt.y

        icon = "①" if num == 1 else "②"
        if num == 1:
            self.point1 = (x, y)
            self.lbl_p1.config(text=f"{icon}  ({x}, {y})", fg=GREEN)
        else:
            self.point2 = (x, y)
            self.lbl_p2.config(text=f"{icon}  ({x}, {y})", fg=GREEN)

        # Flash the button to confirm
        btn = self.btn_p1 if num == 1 else self.btn_p2
        btn.config(bg=GREEN, fg="#111")
        self.root.after(600, lambda: btn.config(bg=ACCENT, fg=TEXT))

    # ── Toggle ───────────────────────────────────────────────────────────────
    def _toggle(self):
        if self.running:
            self._stop()
        else:
            self._start()

    def _start(self):
        if not self.point1 or not self.point2:
            messagebox.showwarning("Auto Clicker",
                                   "Set both points first!\n\n"
                                   f"Hover over Point 1 and press {HOTKEY_P1},\n"
                                   f"hover over Point 2 and press {HOTKEY_P2}.")
            return
        self._stop_event.clear()
        self.running = True
        self._cycle = 0
        self.btn_toggle.config(
            text=f"■  Stop  ({HOTKEY_TOGGLE})",
            bg=RED, activebackground="#ef4444",
        )
        self.lbl_status.config(text="● Running", fg=GREEN)
        self._thread = threading.Thread(target=self._click_loop, daemon=True)
        self._thread.start()

    def _stop(self):
        self.running = False
        self._stop_event.set()
        self.btn_toggle.config(
            text=f"▶  Start  ({HOTKEY_TOGGLE})",
            bg=GREEN, activebackground="#22c55e",
        )
        self.lbl_status.config(text="● Stopped", fg=RED)

    # ── Click loop ───────────────────────────────────────────────────────────
    def _click_loop(self):
        cycle = 0
        while not self._stop_event.is_set():
            try:
                pyautogui.click(self.point1[0], self.point1[1])
            except pyautogui.FailSafeException:
                break

            if self._stop_event.wait(CLICK_DELAY_1):
                break

            try:
                pyautogui.click(self.point2[0], self.point2[1])
            except pyautogui.FailSafeException:
                break

            cycle += 1
            self.root.after(0, lambda c=cycle: self.lbl_cycle.config(text=f"Cycles: {c}"))

            if self._stop_event.wait(CLICK_DELAY_2):
                break

        self.root.after(0, self._stop)

    # ── Hotkeys ──────────────────────────────────────────────────────────────
    def _register_hotkeys(self):
        keyboard.add_hotkey(HOTKEY_TOGGLE, lambda: self.root.after(0, self._toggle))
        keyboard.add_hotkey(HOTKEY_P1,     lambda: self.root.after(0, self._snap_point, 1))
        keyboard.add_hotkey(HOTKEY_P2,     lambda: self.root.after(0, self._snap_point, 2))

    # ── Cleanup ──────────────────────────────────────────────────────────────
    def on_close(self):
        self._stop()
        keyboard.unhook_all()
        self.root.destroy()
        sys.exit(0)


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoClickerApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()

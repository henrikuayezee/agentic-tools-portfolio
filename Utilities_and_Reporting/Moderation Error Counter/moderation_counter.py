"""
Tool: Moderation Error Counter
Category: Utilities and Reporting
Description: A component of the Moderation Error Counter tool.
"""

import tkinter as tk
from tkinter import messagebox
import pyperclip
from datetime import datetime
import csv, os, sys

# ── Base directory (works as .py and compiled .exe) ──────────────────────────
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CSV_PATH = os.path.join(BASE_DIR, "moderation_log.csv")
CSV_HEADERS = [
    "Start Timestamp", "End Timestamp",
    "License Plate", "Total Frames",
    "Missing Annotations (Omissions)", "Wrong Labels",
    "Consistency Errors", "Extra Annotations (Duplicates)",
    "Inaccurate BB (Loose/Tight)", "Other", "Total Errors",
]

# ── Themes ────────────────────────────────────────────────────────────────────
THEMES = {
    "Dark Navy": dict(
        BG_DARK="#1a1a2e", BG_CARD="#16213e", BG_HEADER="#0f3460",
        ACCENT="#e94560", ACCENT_HOVER="#ff6b6b",
        TEXT_LIGHT="#eaeaea", TEXT_MUTED="#a0a0b0",
        BTN_BG="#0f3460", BTN_ACTIVE="#e94560",
        SUCCESS_BG="#1b4332", SUCCESS_FG="#52b788",
    ),
    "Slate Dark": dict(
        BG_DARK="#0d1117", BG_CARD="#161b22", BG_HEADER="#21262d",
        ACCENT="#58a6ff", ACCENT_HOVER="#79b8ff",
        TEXT_LIGHT="#c9d1d9", TEXT_MUTED="#6e7681",
        BTN_BG="#21262d", BTN_ACTIVE="#388bfd",
        SUCCESS_BG="#0d4429", SUCCESS_FG="#3fb950",
    ),
    "Dark Ember": dict(
        BG_DARK="#1c1410", BG_CARD="#231b13", BG_HEADER="#3d2408",
        ACCENT="#f97316", ACCENT_HOVER="#fb923c",
        TEXT_LIGHT="#fef3c7", TEXT_MUTED="#92400e",
        BTN_BG="#3d2408", BTN_ACTIVE="#ea6a0a",
        SUCCESS_BG="#14532d", SUCCESS_FG="#86efac",
    ),
}

T = dict(THEMES["Dark Navy"])   # active theme — mutated in place

CATEGORIES = [
    ("Missing Annotations", "Omissions"),
    ("Wrong Labels",        ""),
    ("Consistency Errors",  ""),
    ("Extra Annotations",   "Duplicates"),
    ("Inaccurate BB",       "Loose/Tight"),
    ("Other",               ""),
]

FT = ("Segoe UI", 11, "bold")
FL = ("Segoe UI", 9)
FB = ("Segoe UI", 9, "bold")
FP = ("Segoe UI", 10, "bold")
FS = ("Segoe UI", 8)
FC = ("Segoe UI", 13, "bold")


# ══════════════════════════════════════════════════════════════════════════════
#  Settings Window
# ══════════════════════════════════════════════════════════════════════════════
class SettingsWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Settings")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.configure(bg=T["BG_DARK"])
        self._parent = parent

        w, h = 300, 230
        px, py = parent.winfo_x(), parent.winfo_y()
        pw = parent.winfo_width()
        x = px + pw + 6
        if x + w > self.winfo_screenwidth():
            x = px - w - 6
        self.geometry(f"{w}x{h}+{x}+{py}")
        self._build()

    def _build(self):
        tk.Frame(self, bg=T["BG_HEADER"], pady=8).pack(fill="x")
        tk.Label(self.winfo_children()[-1], text="⚙  Settings",
                 font=FT, bg=T["BG_HEADER"], fg=T["TEXT_LIGHT"]).pack()

        body = tk.Frame(self, bg=T["BG_DARK"], padx=14)
        body.pack(fill="both", expand=True, pady=8)

        # Opacity
        tk.Label(body, text="Window Opacity", font=FB,
                 bg=T["BG_DARK"], fg=T["TEXT_MUTED"], anchor="w").pack(fill="x", pady=(4, 0))
        self._alpha_var = tk.DoubleVar(value=self._parent.attributes("-alpha"))
        tk.Scale(body, from_=0.3, to=1.0, resolution=0.05, orient="horizontal",
                 variable=self._alpha_var, bg=T["BG_DARK"], fg=T["TEXT_LIGHT"],
                 troughcolor=T["BG_CARD"], highlightthickness=0,
                 activebackground=T["ACCENT"],
                 command=lambda v: self._parent.attributes("-alpha", float(v))
                 ).pack(fill="x")

        # Theme
        tk.Label(body, text="Theme", font=FB,
                 bg=T["BG_DARK"], fg=T["TEXT_MUTED"], anchor="w").pack(fill="x", pady=(10, 4))
        row = tk.Frame(body, bg=T["BG_DARK"])
        row.pack(fill="x")
        for name, theme in THEMES.items():
            tk.Button(row, text=name, font=FS,
                      bg=theme["BG_HEADER"], fg=theme["TEXT_LIGHT"],
                      activebackground=theme["ACCENT"], activeforeground="white",
                      relief="flat", cursor="hand2", padx=6, pady=5,
                      command=lambda n=name: self._apply(n)
                      ).pack(side="left", expand=True, fill="x", padx=2)

        # Reset opacity
        tk.Button(body, text="Reset Opacity to 100%", font=FS,
                  bg=T["BG_CARD"], fg=T["TEXT_MUTED"], relief="flat", cursor="hand2",
                  pady=4,
                  command=lambda: [self._alpha_var.set(1.0),
                                   self._parent.attributes("-alpha", 1.0)]
                  ).pack(fill="x", pady=(12, 0))

    def _apply(self, name):
        T.update(THEMES[name])
        self._parent._rebuild()
        self.destroy()


# ══════════════════════════════════════════════════════════════════════════════
#  Summary Window
# ══════════════════════════════════════════════════════════════════════════════
class SummaryWindow(tk.Toplevel):
    def __init__(self, parent, plate, total_frames,
                 counts, start_ts, end_ts, auto_save_msg=""):
        super().__init__(parent)
        self.title("Session Summary")
        self.configure(bg=T["BG_DARK"])
        self.resizable(True, False)
        self.attributes("-topmost", True)
        self.minsize(580, 240)

        self._plate = plate
        self._total_frames = total_frames
        self._counts = counts
        self._start_ts = start_ts
        self._end_ts = end_ts

        w, h = 700, 260
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

        self._build(auto_save_msg)

    def _build(self, auto_save_msg):
        total = sum(self._counts)

        # ── Header ──
        hdr = tk.Frame(self, bg=T["BG_HEADER"], pady=5)
        hdr.pack(fill="x")
        tk.Label(hdr, text="📋  Session Summary", font=("Segoe UI", 9, "bold"),
                 bg=T["BG_HEADER"], fg=T["TEXT_LIGHT"]).pack()

        meta = tk.Frame(hdr, bg=T["BG_HEADER"])
        meta.pack()
        for txt in [f"🚗 {self._plate}",
                    f"🎞 {self._total_frames} frames"]:
            tk.Label(meta, text=txt, font=("Segoe UI", 8, "bold"),
                     bg=T["BG_HEADER"], fg=T["ACCENT"], padx=8).pack(side="left")

        tk.Label(hdr,
                 text=f"▶ Start: {self._start_ts}    ■ End: {self._end_ts}",
                 font=("Segoe UI", 7), bg=T["BG_HEADER"], fg=T["TEXT_MUTED"]).pack()

        # ── Table — no scroll, equal columns ──
        col_labels = []
        for name, sub in CATEGORIES:
            col_labels.append(f"{name}\n({sub})" if sub else name)
        col_labels.append("Total\nErrors")
        all_counts = list(self._counts) + [total]

        tbl = tk.Frame(self, bg=T["BG_DARK"])
        tbl.pack(fill="both", expand=True, padx=6, pady=(5, 2))
        for c in range(len(col_labels)):
            tbl.columnconfigure(c, weight=1, uniform="col")

        for c, (header, cnt) in enumerate(zip(col_labels, all_counts)):
            is_total = (c == len(col_labels) - 1)
            hdr_bg = T["BTN_ACTIVE"] if is_total else T["BG_HEADER"]
            cnt_bg = "#2d1f2f" if is_total else (T["BG_DARK"] if c % 2 == 0 else T["BG_CARD"])
            cnt_fg = T["ACCENT"] if cnt > 0 else T["TEXT_MUTED"]

            tk.Label(tbl, text=header, font=("Segoe UI", 7, "bold"),
                     bg=hdr_bg, fg=T["TEXT_LIGHT"],
                     anchor="center", padx=2, pady=3,
                     wraplength=90, justify="center"
                     ).grid(row=0, column=c, padx=1, pady=1, sticky="nsew")

            tk.Label(tbl, text=str(cnt), font=("Segoe UI", 12, "bold"),
                     bg=cnt_bg, fg=cnt_fg,
                     anchor="center", padx=2, pady=5
                     ).grid(row=1, column=c, padx=1, pady=1, sticky="nsew")

        # ── Status ──
        self._status = tk.Label(self, text=auto_save_msg, font=FS,
                                bg=T["BG_DARK"],
                                fg=T["SUCCESS_FG"] if "✔" in auto_save_msg else T["ACCENT"])
        self._status.pack(pady=(2, 0))

        # ── Buttons ──
        btn_row = tk.Frame(self, bg=T["BG_DARK"], pady=4)
        btn_row.pack(fill="x", padx=8, pady=(0, 4))

        for txt, bg, fg, cmd in [
            ("📋  Copy", T["BTN_BG"], T["TEXT_LIGHT"], lambda: self._copy(total)),
            ("💾  Re-save", T["SUCCESS_BG"], T["SUCCESS_FG"], lambda: self._save(total)),
            ("🔄  New Review", T["ACCENT"], "white", self._new_review),
        ]:
            tk.Button(btn_row, text=txt, font=FB, bg=bg, fg=fg,
                      activebackground=T["ACCENT"], activeforeground="white",
                      relief="flat", cursor="hand2", padx=8, pady=4,
                      command=cmd
                      ).pack(side="left", expand=True, fill="x", padx=2)

    def _copy(self, total):
        headers = "\t".join(CSV_HEADERS)
        vals = "\t".join([self._start_ts, self._end_ts, self._plate,
                          str(self._total_frames)]
                         + [str(c) for c in self._counts] + [str(total)])
        pyperclip.copy(headers + "\n" + vals)
        self._status.configure(text="✔  Copied — paste into Google Sheets!", fg=T["SUCCESS_FG"])
        self.after(3000, lambda: self._status.configure(text=""))

    def _save(self, total):
        exists = os.path.isfile(CSV_PATH)
        try:
            with open(CSV_PATH, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if not exists:
                    w.writerow(CSV_HEADERS)
                w.writerow([self._start_ts, self._end_ts, self._plate,
                            self._total_frames]
                           + list(self._counts) + [total])
            self._status.configure(
                text=f"✔  Saved to {os.path.basename(CSV_PATH)}", fg=T["SUCCESS_FG"])
        except Exception as e:
            self._status.configure(text=f"✖  {e}", fg=T["ACCENT"])
        self.after(4000, lambda: self._status.configure(text=""))

    def _new_review(self):
        self.master._reset()
        self.destroy()


# ══════════════════════════════════════════════════════════════════════════════
#  Main App
# ══════════════════════════════════════════════════════════════════════════════
class ModerationApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Moderation Error Counter")
        self.configure(bg=T["BG_DARK"])
        self.resizable(True, True)
        self.minsize(290, 560)

        w, h = 320, 610
        x = self.winfo_screenwidth() - w - 20
        self.geometry(f"{w}x{h}+{x}+20")

        self._counts      = [0] * len(CATEGORIES)
        self._phase       = "plate"
        self._start_ts    = None
        self._plate_var   = tk.StringVar()
        self._frames_var  = tk.StringVar()
        self._count_labels = []
        self._cat_buttons  = []
        self._settings_win = None
        self._drag_x = self._drag_y = 0

        self._build_ui()

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self.configure(bg=T["BG_DARK"])
        self.bind("<Button-1>",  self._start_drag)
        self.bind("<B1-Motion>", self._do_drag)

        # Title bar
        tb = tk.Frame(self, bg=T["BG_HEADER"], cursor="fleur")
        tb.pack(fill="x")
        tb.bind("<Button-1>",  self._start_drag)
        tb.bind("<B1-Motion>", self._do_drag)
        tk.Label(tb, text="🔍  Moderation Counter",
                 font=FT, bg=T["BG_HEADER"], fg=T["TEXT_LIGHT"],
                 pady=7, padx=10).pack(side="left")
        self._pin_btn = tk.Button(tb, text="📌", font=FS,
                                  bg=T["BG_HEADER"], fg=T["TEXT_MUTED"],
                                  relief="flat", cursor="hand2",
                                  command=self._toggle_topmost)
        self._pin_btn.pack(side="right", padx=(0, 4))
        tk.Button(tb, text="⚙", font=FS,
                  bg=T["BG_HEADER"], fg=T["TEXT_MUTED"],
                  relief="flat", cursor="hand2",
                  command=self._open_settings).pack(side="right")

        # Details input frame
        self._details_frame = tk.Frame(self, bg=T["BG_CARD"], padx=12, pady=8)
        self._details_frame.pack(fill="x", padx=8, pady=(8, 4))

        self._entries = {}
        fields = [
            ("License Plate Number", self._plate_var),
            ("Total Frame Count",    self._frames_var),
        ]
        for label, var in fields:
            tk.Label(self._details_frame, text=label,
                     font=("Segoe UI", 8, "bold"),
                     bg=T["BG_CARD"], fg=T["TEXT_MUTED"], anchor="w").pack(fill="x")
            e = tk.Entry(self._details_frame, textvariable=var,
                         font=FP, bg=T["BG_DARK"], fg=T["TEXT_LIGHT"],
                         insertbackground=T["ACCENT"], relief="flat", justify="center")
            e.pack(fill="x", ipady=5, pady=(2, 6))
            self._entries[label] = e

        # Enter on last field triggers start
        list(self._entries.values())[-1].bind("<Return>", lambda e: self._start_review())

        tk.Button(self._details_frame, text="▶  Start Review",
                  font=FB, bg=T["ACCENT"], fg="white",
                  activebackground=T["ACCENT_HOVER"], relief="flat",
                  cursor="hand2", pady=5,
                  command=self._start_review).pack(fill="x")

        # Active scan info label
        self._active_lbl = tk.Label(self, text="", font=("Segoe UI", 8, "bold"),
                                    bg=T["BG_DARK"], fg=T["ACCENT"], wraplength=280)

        # Section divider
        self._section_lbl = tk.Label(self, text="── Error Categories ──",
                                     font=FS, bg=T["BG_DARK"], fg=T["TEXT_MUTED"])

        # Category buttons
        self._cat_frame = tk.Frame(self, bg=T["BG_DARK"])
        self._count_labels = []
        self._cat_buttons  = []

        for i, (name, sub) in enumerate(CATEGORIES):
            row = tk.Frame(self._cat_frame, bg=T["BG_CARD"], pady=2, padx=8)
            row.pack(fill="x", pady=2, padx=8)

            left = tk.Frame(row, bg=T["BG_CARD"])
            left.pack(side="left", fill="x", expand=True)
            tk.Label(left, text=name, font=FB,
                     bg=T["BG_CARD"], fg=T["TEXT_LIGHT"], anchor="w").pack(anchor="w")
            if sub:
                tk.Label(left, text=sub, font=FS,
                         bg=T["BG_CARD"], fg=T["TEXT_MUTED"], anchor="w").pack(anchor="w")

            right = tk.Frame(row, bg=T["BG_CARD"])
            right.pack(side="right")

            lbl = tk.Label(right, text="0", font=FC,
                           bg=T["BG_CARD"], fg=T["TEXT_MUTED"], width=3, anchor="center")
            lbl.pack(side="left", padx=(0, 3))
            self._count_labels.append(lbl)

            tk.Button(right, text="↩", font=FS,
                      bg=T["BG_DARK"], fg=T["TEXT_MUTED"], relief="flat", cursor="hand2",
                      command=lambda idx=i: self._decrement(idx)
                      ).pack(side="left", padx=(0, 2))

            btn = tk.Button(right, text="  +  ", font=("Segoe UI", 11, "bold"),
                            bg=T["BTN_BG"], fg=T["TEXT_LIGHT"],
                            activebackground=T["BTN_ACTIVE"], activeforeground="white",
                            relief="flat", cursor="hand2", padx=6, pady=3,
                            command=lambda idx=i: self._increment(idx))
            btn.pack(side="left")
            self._cat_buttons.append(btn)

        # Done button
        self._done_btn = tk.Button(self, text="✔  Done — View Summary",
                                   font=FB, bg=T["SUCCESS_BG"], fg=T["SUCCESS_FG"],
                                   activebackground="#2d6a4f", activeforeground="white",
                                   relief="flat", cursor="hand2", padx=14, pady=8,
                                   command=self._show_summary)

        # Footer
        tk.Label(self, text="Drag title bar  •  📌 pin  •  ⚙ settings",
                 font=FS, bg=T["BG_DARK"], fg=T["TEXT_MUTED"]
                 ).pack(side="bottom", pady=4)

        self._set_phase(self._phase)

    # ── Rebuild (theme change) ────────────────────────────────────────────────
    def _rebuild(self):
        phase   = self._phase
        plate   = self._plate_var.get()
        frames  = self._frames_var.get()
        counts  = self._counts[:]
        start   = self._start_ts

        for w in self.winfo_children():
            w.destroy()

        self._count_labels = []
        self._cat_buttons  = []
        self._plate_var.set(plate)
        self._frames_var.set(frames)
        self._counts   = counts
        self._start_ts = start
        self._build_ui()

        if phase == "review":
            self._set_phase("review")
            for i, cnt in enumerate(counts):
                self._count_labels[i].configure(
                    text=str(cnt),
                    fg=T["ACCENT"] if cnt > 0 else T["TEXT_MUTED"])

    # ── Phase ─────────────────────────────────────────────────────────────────
    def _set_phase(self, phase):
        self._phase = phase
        if phase == "plate":
            self._active_lbl.pack_forget()
            self._section_lbl.pack_forget()
            self._cat_frame.pack_forget()
            self._done_btn.pack_forget()
            self._details_frame.pack(fill="x", padx=8, pady=(8, 4))
            list(self._entries.values())[0].focus_set()
        else:
            self._details_frame.pack_forget()
            self._active_lbl.configure(
                text=(f"🚗 {self._plate_var.get().upper()}   "
                      f"🎞 {self._frames_var.get()} frames"))
            self._active_lbl.pack(pady=(8, 2))
            self._section_lbl.pack(pady=(0, 2))
            self._cat_frame.pack(fill="x")
            self._done_btn.pack(fill="x", padx=8, pady=(6, 4))

    # ── Actions ───────────────────────────────────────────────────────────────
    def _start_review(self):
        plate   = self._plate_var.get().strip()
        frames  = self._frames_var.get().strip()

        if not plate:
            messagebox.showwarning("Missing Info", "Please enter a License Plate.", parent=self)
            return
        if not frames.isdigit():
            messagebox.showwarning("Missing Info", "Total Frame Count must be a whole number.", parent=self)
            return

        self._start_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._counts   = [0] * len(CATEGORIES)
        for lbl in self._count_labels:
            lbl.configure(text="0", fg=T["TEXT_MUTED"])
        self._set_phase("review")

    def _increment(self, idx):
        self._counts[idx] += 1
        lbl = self._count_labels[idx]
        lbl.configure(text=str(self._counts[idx]), fg=T["ACCENT"])
        lbl.configure(bg=T["BTN_ACTIVE"])
        self.after(120, lambda: lbl.configure(bg=T["BG_CARD"]))

    def _decrement(self, idx):
        if self._counts[idx] > 0:
            self._counts[idx] -= 1
            self._count_labels[idx].configure(
                text=str(self._counts[idx]),
                fg=T["ACCENT"] if self._counts[idx] > 0 else T["TEXT_MUTED"])

    def _show_summary(self):
        plate   = self._plate_var.get().strip().upper()
        frames  = self._frames_var.get().strip()
        counts  = self._counts[:]
        total   = sum(counts)
        end_ts  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Auto-save
        exists = os.path.isfile(CSV_PATH)
        try:
            with open(CSV_PATH, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if not exists:
                    w.writerow(CSV_HEADERS)
                w.writerow([self._start_ts, end_ts, plate,
                            frames] + counts + [total])
            auto_msg = f"✔  Auto-saved to {os.path.basename(CSV_PATH)}"
        except Exception as e:
            auto_msg = f"✖  Auto-save failed: {e}"

        SummaryWindow(self, plate, frames, counts,
                      self._start_ts, end_ts, auto_save_msg=auto_msg)

    def _reset(self):
        self._plate_var.set("")
        self._frames_var.set("")
        self._counts   = [0] * len(CATEGORIES)
        self._start_ts = None
        for lbl in self._count_labels:
            lbl.configure(text="0", fg=T["TEXT_MUTED"])
        self._set_phase("plate")

    # ── Settings ──────────────────────────────────────────────────────────────
    def _open_settings(self):
        if self._settings_win and self._settings_win.winfo_exists():
            self._settings_win.lift()
            return
        self._settings_win = SettingsWindow(self)

    # ── Drag ──────────────────────────────────────────────────────────────────
    def _start_drag(self, event):
        self._drag_x = event.x_root - self.winfo_x()
        self._drag_y = event.y_root - self.winfo_y()

    def _do_drag(self, event):
        self.geometry(f"+{event.x_root - self._drag_x}+{event.y_root - self._drag_y}")

    # ── Pin ───────────────────────────────────────────────────────────────────
    def _toggle_topmost(self):
        cur = self.attributes("-topmost")
        self.attributes("-topmost", not cur)
        self._pin_btn.configure(fg=T["ACCENT"] if not cur else T["TEXT_MUTED"])


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = ModerationApp()
    app.mainloop()

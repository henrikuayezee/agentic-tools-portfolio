"""
Tool: Certificate Generator
Category: Workflow Automation
Description: A component of the Certificate Generator tool.
"""

from tkinter import (
    Tk, Canvas, Button, filedialog, simpledialog,
    colorchooser, Text, messagebox, Frame, Scrollbar,
    VERTICAL, HORIZONTAL, RIGHT, LEFT, BOTH, Y, X, BOTTOM, StringVar, Label, OptionMenu
)
from tkinter.ttk import Progressbar
from pdf2image import convert_from_path
from PIL import Image, ImageTk
import fitz  # PyMuPDF
import os, re, threading, queue, io

# ---------- UI root ----------
root = Tk()
root.title("Certificate Generator")
root.geometry("1400x800")

# ---------- State ----------
template_path = None
template_preview = None
page_size_pts = (842, 595)
preview_size = (800, 600)
text_position = (100, 100)
font_size = 48
font_color = "#000000"
names_list = []

current_name_var = StringVar(root, value="")
ui_controls = {}
progress_q: "queue.Queue[tuple]" = queue.Queue()

# Built-in PDF font options (Base-14)
FONT_OPTIONS = {
    "Helvetica": "helv",
    "Helvetica Bold": "helv-bold",
    "Helvetica Italic": "helv-italic",
    "Helvetica Bold Italic": "helv-bolditalic",
    "Times": "times-roman",
    "Times Bold": "times-bold",
    "Times Italic": "times-italic",
    "Times Bold Italic": "times-bolditalic",
    "Courier": "courier",
    "Courier Bold": "courier-bold",
    "Courier Italic": "courier-italic",
    "Courier Bold Italic": "courier-bolditalic",
}
selected_font_label = StringVar(root, value="Helvetica")  # UI label
selected_font_internal = StringVar(root, value=FONT_OPTIONS["Helvetica"])  # PyMuPDF name

# ---------- Helpers ----------
def sanitize_filename(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*]', "", name).strip()
    return name or "certificate"

def set_controls_enabled(enabled: bool):
    state = "normal" if enabled else "disabled"
    for w in ui_controls.values():
        try: w.configure(state=state)
        except Exception: pass

def build_preview_image(pdf_path: str):
    try:
        img = convert_from_path(pdf_path, first_page=1, last_page=1)[0]
        return img
    except Exception:
        pass
    try:
        with fitz.open(pdf_path) as doc:
            page = doc[0]
            mat = fitz.Matrix(2.0, 2.0)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            data = pix.tobytes("png")
            return Image.open(io.BytesIO(data))
    except Exception:
        pass
    try:
        with fitz.open(pdf_path) as doc:
            r = doc[0].rect
            w, h = int(r.width), int(r.height)
    except Exception:
        w, h = 842, 595
    max_w, max_h = 1000, 700
    scale = min(max_w / w, max_h / h)
    W, H = max(1, int(w * scale)), max(1, int(h * scale))
    return Image.new("RGB", (W, H), "white")

# ---------- Actions ----------
def upload_pdf():
    global template_path, template_preview, page_size_pts, preview_size
    template_path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
    if not template_path:
        return
    try:
        with fitz.open(template_path) as doc:
            r = doc[0].rect
            page_size_pts = (r.width, r.height)
    except Exception as e:
        messagebox.showerror("PDF Error", f"Could not read PDF size.\n\n{e}")
        return
    img = build_preview_image(template_path)
    img.thumbnail((1000, 700))
    preview_size = img.size
    template_preview = ImageTk.PhotoImage(img)
    canvas.delete("all")
    canvas.config(scrollregion=(0, 0, img.width, img.height))
    canvas.create_image(0, 0, anchor="nw", image=template_preview)
    redraw_text()

def redraw_text():
    canvas.delete("name_text")
    x, y = text_position
    canvas.create_text(x, y, text="[Sample Name]", font=("Arial", font_size),
                       fill=font_color, tags="name_text")

def on_drag(event):
    global text_position
    text_position = (event.x, event.y)
    redraw_text()

def load_names_from_textbox():
    global names_list
    names_input = names_text.get("1.0", "end").strip()
    names_list = [n.strip() for n in names_input.splitlines() if n.strip()]
    messagebox.showinfo("Names Loaded", f"{len(names_list)} names loaded from textbox.")

def load_names_from_file():
    global names_list
    p = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt")])
    if not p:
        return
    with open(p, "r", encoding="utf-8") as f:
        names_list = [line.strip() for line in f if line.strip()]
    names_text.delete("1.0", "end")
    names_text.insert("1.0", "\n".join(names_list))
    messagebox.showinfo("Loaded", f"{len(names_list)} names loaded from file.")

def set_font_size():
    global font_size
    s = simpledialog.askinteger("Font Size", "Enter font size:", initialvalue=font_size,
                                minvalue=8, maxvalue=400)
    if s:
        font_size = s
        redraw_text()

def set_font_color():
    global font_color
    c = colorchooser.askcolor(title="Pick Font Color")[1]
    if c:
        font_color = c
        redraw_text()

def on_font_change(choice):
    # Map UI label -> internal font name
    selected_font_internal.set(FONT_OPTIONS[choice])

# ---------- Generation (threaded, vector template) ----------
def start_generation():
    if not template_path or not names_list:
        messagebox.showerror("Error", "Upload a template and load names first.")
        return
    out_dir = filedialog.askdirectory(title="Select Folder to Save Certificates")
    if not out_dir:
        return
    set_controls_enabled(False)
    ui_controls["generate"].configure(state="disabled", text="Working...")
    params = {
        "out_dir": out_dir,
        "page_pts": page_size_pts,
        "preview_px": preview_size,
        "pos_px": text_position,
        "font_size_preview": font_size,
        "color_hex": font_color,
        "names": names_list[:],
        "tpl": template_path,
        "fontname": selected_font_internal.get(),
    }
    threading.Thread(target=worker_generate, args=(params,), daemon=True).start()

def worker_generate(p):
    try:
        out_dir = p["out_dir"]
        page_w, page_h = p["page_pts"]
        prev_w, prev_h = p["preview_px"]
        pos_x, pos_y = p["pos_px"]
        font_size_preview = p["font_size_preview"]
        color_hex = p["color_hex"]
        names = p["names"]
        tpl_path = p["tpl"]
        fontname = p["fontname"]

        # Map preview coords & font size to PDF points
        scale_x = page_w / prev_w
        scale_y = page_h / prev_h
        cx = pos_x * scale_x
        cy = pos_y * scale_y
        font_size_pts = max(1, int(font_size_preview * scale_y))

        # Color 0..1 RGB
        color_hex = color_hex.lstrip("#")
        r = int(color_hex[0:2], 16) / 255.0
        g = int(color_hex[2:4], 16) / 255.0
        b = int(color_hex[4:6], 16) / 255.0
        color_tuple = (r, g, b)

        progress_q.put(("start", len(names)))

        tpl_doc = fitz.open(tpl_path)
        for idx, raw_name in enumerate(names, start=1):
            name = raw_name.strip()
            progress_q.put(("step", idx, name))

            out_doc = fitz.open()
            out_page = out_doc.new_page(width=page_w, height=page_h)

            # Keep template vector-sharp
            out_page.show_pdf_page(out_page.rect, tpl_doc, 0)

            # Measure width and center using selected built-in font
            text_len = fitz.get_text_length(name, fontname=fontname, fontsize=font_size_pts)
            draw_x = cx - (text_len / 2.0)
            draw_y = cy + (font_size_pts * 0.35)  # baseline -> visual center

            out_page.insert_text(
                (draw_x, draw_y),
                name,
                fontsize=font_size_pts,
                fontname=fontname,
                color=color_tuple,
            )

            pdf_path = os.path.join(out_dir, f"{sanitize_filename(name)}.pdf")
            out_doc.save(pdf_path)
            out_doc.close()

        tpl_doc.close()
        progress_q.put(("done", out_dir))
    except Exception as e:
        progress_q.put(("error", str(e)))

def poll_queue():
    try:
        while True:
            kind, *rest = progress_q.get_nowait()
            if kind == "start":
                total = rest[0]
                progress["maximum"] = total
                progress["value"] = 0
                current_name_var.set("")
            elif kind == "step":
                idx, name = rest
                progress["value"] = idx
                current_name_var.set(f"Exporting: {name} ({idx}/{int(progress['maximum'])})")
            elif kind == "done":
                out_dir = rest[0]
                current_name_var.set("Done")
                messagebox.showinfo("Done", f"{int(progress['maximum'])} certificates saved in:\n{out_dir}")
                ui_controls["generate"].configure(text="Generate Certificates")
                set_controls_enabled(True)
            elif kind == "error":
                err = rest[0]
                current_name_var.set("Error")
                messagebox.showerror("Generation Error", err)
                ui_controls["generate"].configure(text="Generate Certificates")
                set_controls_enabled(True)
    except queue.Empty:
        pass
    finally:
        root.after(100, poll_queue)

# ---------- Layout ----------
main_frame = Frame(root); main_frame.pack(fill=BOTH, expand=True)

# Left: preview
canvas_frame = Frame(main_frame); canvas_frame.pack(side=LEFT, fill=BOTH, expand=True)
canvas = Canvas(canvas_frame, bg="white"); canvas.pack(side=LEFT, fill=BOTH, expand=True)
canvas.bind("<B1-Motion>", on_drag)
v_scroll = Scrollbar(canvas_frame, orient=VERTICAL, command=canvas.yview); v_scroll.pack(side=RIGHT, fill=Y)
canvas.config(yscrollcommand=v_scroll.set)
h_scroll = Scrollbar(root, orient=HORIZONTAL, command=canvas.xview); h_scroll.pack(side=BOTTOM, fill=X)
canvas.config(xscrollcommand=h_scroll.set)

# Right: controls
controls_frame = Frame(main_frame, width=340); controls_frame.pack(side=RIGHT, fill=Y)
ui_controls["upload"]   = Button(controls_frame, text="Upload PDF Template", command=upload_pdf); ui_controls["upload"].pack(pady=4, fill=X)
ui_controls["fontsize"] = Button(controls_frame, text="Set Font Size", command=set_font_size); ui_controls["fontsize"].pack(pady=4, fill=X)
ui_controls["fontcolor"]= Button(controls_frame, text="Set Font Color", command=set_font_color); ui_controls["fontcolor"].pack(pady=4, fill=X)

# Font selector
Label(controls_frame, text="PDF Font").pack(pady=(6, 2), anchor="w")
font_menu = OptionMenu(controls_frame, selected_font_label, *FONT_OPTIONS.keys(), command=on_font_change)
font_menu.pack(pady=2, fill=X)

names_text = Text(controls_frame, height=20, width=38); names_text.pack(pady=6)
ui_controls["load_tb"] = Button(controls_frame, text="Load Names from Textbox", command=load_names_from_textbox); ui_controls["load_tb"].pack(pady=2, fill=X)
ui_controls["load_tx"] = Button(controls_frame, text="Load Names from TXT File", command=load_names_from_file); ui_controls["load_tx"].pack(pady=2, fill=X)

Label(controls_frame, textvariable=current_name_var, anchor="w").pack(pady=(8, 2), fill=X)
progress = Progressbar(controls_frame, mode="determinate"); progress.pack(pady=2, fill=X)
ui_controls["generate"] = Button(controls_frame, text="Generate Certificates", command=start_generation); ui_controls["generate"].pack(pady=8, fill=X)

# start queue polling
root.after(100, poll_queue)
root.mainloop()

"""
Tool: Certificate Generator
Category: Workflow Automation
Description: A component of the Certificate Generator tool.
"""

from tkinter import (
    Tk, Canvas, Button, filedialog, simpledialog,
    colorchooser, Text, messagebox, Frame, Scrollbar,
    VERTICAL, HORIZONTAL, RIGHT, LEFT, BOTH, Y, X, BOTTOM, 
    StringVar, Label, OptionMenu, Toplevel, Menu, Checkbutton, 
    BooleanVar, Entry
)
from tkinter.ttk import Progressbar
from pdf2image import convert_from_path
from PIL import Image, ImageTk
import fitz  # PyMuPDF
import os, re, threading, queue, io, json
from typing import Dict, List, Tuple, Optional, Any
import tempfile
from datetime import datetime

class Config:
    """Configuration management for the certificate generator."""
    
    def __init__(self):
        self.font_size = 48
        self.font_color = "#000000"
        self.selected_font = "Helvetica"
        self.default_output_dir = ""
        self.recent_files = []
        self.max_recent_files = 5
        self.window_geometry = "1400x800"
        self.auto_save_config = True
        
    def save(self, filename: str = "cert_config.json") -> None:
        """Save configuration to JSON file."""
        try:
            config_data = {
                'font_size': self.font_size,
                'font_color': self.font_color,
                'selected_font': self.selected_font,
                'default_output_dir': self.default_output_dir,
                'recent_files': self.recent_files,
                'window_geometry': self.window_geometry,
                'auto_save_config': self.auto_save_config
            }
            with open(filename, 'w') as f:
                json.dump(config_data, f, indent=2)
        except Exception as e:
            print(f"Could not save config: {e}")
    
    def load(self, filename: str = "cert_config.json") -> None:
        """Load configuration from JSON file."""
        try:
            if os.path.exists(filename):
                with open(filename, 'r') as f:
                    data = json.load(f)
                    self.font_size = data.get('font_size', self.font_size)
                    self.font_color = data.get('font_color', self.font_color)
                    self.selected_font = data.get('selected_font', self.selected_font)
                    self.default_output_dir = data.get('default_output_dir', self.default_output_dir)
                    self.recent_files = data.get('recent_files', self.recent_files)
                    self.window_geometry = data.get('window_geometry', self.window_geometry)
                    self.auto_save_config = data.get('auto_save_config', self.auto_save_config)
        except Exception as e:
            print(f"Could not load config: {e}")
    
    def add_recent_file(self, filepath: str) -> None:
        """Add a file to recent files list."""
        if filepath in self.recent_files:
            self.recent_files.remove(filepath)
        self.recent_files.insert(0, filepath)
        self.recent_files = self.recent_files[:self.max_recent_files]
        
        # Remove non-existent files
        self.recent_files = [f for f in self.recent_files if os.path.exists(f)]

class CertificateGenerator:
    """Main certificate generator application."""
    
    def __init__(self):
        # Initialize configuration
        self.config = Config()
        self.config.load()
        
        # Initialize state
        self.template_path: Optional[str] = None
        self.template_preview: Optional[ImageTk.PhotoImage] = None
        self.page_size_pts: Tuple[float, float] = (842, 595)
        self.preview_size: Tuple[int, int] = (800, 600)
        self.text_position: Tuple[int, int] = (100, 100)
        self.names_list: List[str] = []
        self.temp_files: List[str] = []
        self.generation_cancelled = threading.Event()
        self.progress_window: Optional[Toplevel] = None
        
        # Built-in PDF font options (Base-14) - Updated for better compatibility
        self.FONT_OPTIONS = {
            "Helvetica": "helvetica",
            "Helvetica Bold": "helvetica-bold", 
            "Helvetica Italic": "helvetica-oblique",
            "Helvetica Bold Italic": "helvetica-boldoblique",
            "Times": "times-roman",
            "Times Bold": "times-bold",
            "Times Italic": "times-italic", 
            "Times Bold Italic": "times-bolditalic",
            "Courier": "courier",
            "Courier Bold": "courier-bold",
            "Courier Italic": "courier-oblique",
            "Courier Bold Italic": "courier-boldoblique",
        }
        
        # Initialize UI
        self.root = Tk()
        self.root.title("Enhanced Certificate Generator")
        self.root.geometry(self.config.window_geometry)
        
        # Variables
        self.current_name_var = StringVar(self.root, value="")
        self.selected_font_label = StringVar(self.root, value=self.config.selected_font)
        self.selected_font_internal = StringVar(self.root, value=self.FONT_OPTIONS[self.config.selected_font])
        self.show_guidelines_var = BooleanVar(self.root, value=True)
        self.format_var = StringVar(value="original")  # Ensure it's properly initialized
        
        # UI controls dictionary
        self.ui_controls: Dict[str, Any] = {}
        
        # Queue for thread communication
        self.progress_q: queue.Queue = queue.Queue()
        
        # Initialize UI components
        self.setup_ui()
        self.setup_menu()
        self.setup_bindings()
        
        # Apply configuration
        self.apply_config()
        
        # Start queue polling
        self.root.after(100, self.poll_queue)
    
    # ===== UTILITY METHODS =====
    
    def sanitize_filename(self, name: str) -> str:
        """Sanitize filename by removing invalid characters."""
        name = re.sub(r'[<>:"/\\|?*]', "", name).strip()
        return name or "certificate"
    
    def format_name(self, name: str) -> str:
        """Format name according to selected format option."""
        format_type = self.format_var.get()
        if format_type == "title":
            return name.title()
        elif format_type == "upper":
            return name.upper()
        return name  # original
    
    def set_controls_enabled(self, enabled: bool) -> None:
        """Enable or disable UI controls."""
        state = "normal" if enabled else "disabled"
        for widget in self.ui_controls.values():
            try:
                widget.configure(state=state)
            except Exception:
                pass
    
    def cleanup_temp_files(self) -> None:
        """Clean up temporary files created during processing."""
        for temp_file in self.temp_files:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
            except Exception:
                pass
        self.temp_files.clear()
    
    # ===== FONT HANDLING METHODS =====
    
    def validate_font_compatibility(self) -> bool:
        """Test if the selected font works with PyMuPDF."""
        try:
            test_doc = fitz.open()
            test_page = test_doc.new_page()
            fontname = self.selected_font_internal.get()
            test_page.insert_text((100, 100), "Test Text", fontsize=12, fontname=fontname, color=(0, 0, 0))
            test_doc.close()
            return True
        except Exception as e:
            print(f"Font compatibility test failed: {e}")
            return False
    
    def get_safe_font(self) -> str:
        """Get a font that's guaranteed to work with PyMuPDF."""
        current_font = self.selected_font_internal.get()
        
        # Test current font first
        try:
            test_doc = fitz.open()
            test_page = test_doc.new_page()
            test_page.insert_text((100, 100), "Test", fontsize=12, fontname=current_font)
            test_doc.close()
            return current_font
        except:
            pass
        
        # Try fallback fonts in order of preference
        fallback_fonts = ["helvetica", "times-roman", "courier"]
        
        for font in fallback_fonts:
            try:
                test_doc = fitz.open()
                test_page = test_doc.new_page()
                test_page.insert_text((100, 100), "Test", fontsize=12, fontname=font)
                test_doc.close()
                return font
            except:
                continue
        
        return "helvetica"
    
    def test_fonts_compatibility(self) -> None:
        """Test all available fonts and show compatibility report."""
        compatible_fonts = []
        incompatible_fonts = []
        
        for font_label, font_internal in self.FONT_OPTIONS.items():
            try:
                test_doc = fitz.open()
                test_page = test_doc.new_page()
                test_page.insert_text((100, 100), "Test", fontsize=12, fontname=font_internal)
                test_doc.close()
                compatible_fonts.append(font_label)
            except Exception as e:
                incompatible_fonts.append(f"{font_label}: {str(e)}")
        
        report = "Font Compatibility Report:\n\n"
        report += f"Compatible fonts ({len(compatible_fonts)}):\n"
        report += "\n".join(f"✓ {font}" for font in compatible_fonts)
        
        if incompatible_fonts:
            report += f"\n\nIncompatible fonts ({len(incompatible_fonts)}):\n"
            report += "\n".join(f"✗ {font}" for font in incompatible_fonts)
        
        messagebox.showinfo("Font Compatibility", report)
    
    # ===== IMAGE HANDLING METHODS =====
    
    def build_preview_image(self, pdf_path: str) -> Image.Image:
        """Build preview image from PDF template."""
        try:
            img = convert_from_path(pdf_path, first_page=1, last_page=1, dpi=150)[0]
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
        
        img = Image.new("RGB", (W, H), "white")
        return img
    
    # ===== PREVIEW METHODS =====
    
    def redraw_text_with_name(self, name: str) -> None:
        """Redraw text preview with a specific name."""
        self.canvas.delete("name_text", "guidelines")
        
        if not self.template_preview:
            return
        
        x, y = self.text_position
        
        # Draw guidelines if enabled
        if self.show_guidelines_var.get():
            # Crosshair
            self.canvas.create_line(x-30, y, x+30, y, fill="red", width=2, tags="guidelines")
            self.canvas.create_line(x, y-30, x, y+30, fill="red", width=2, tags="guidelines")
            
            # Center lines for entire canvas
            canvas_width = self.preview_size[0]
            canvas_height = self.preview_size[1]
            
            # Vertical center line
            self.canvas.create_line(canvas_width//2, 0, canvas_width//2, canvas_height, 
                                  fill="lightblue", width=1, dash=(5, 5), tags="guidelines")
            # Horizontal center line
            self.canvas.create_line(0, canvas_height//2, canvas_width, canvas_height//2, 
                                  fill="lightblue", width=1, dash=(5, 5), tags="guidelines")
        
        # Show specific name or sample text
        preview_font_size = max(8, self.config.font_size // 3)
        
        self.canvas.create_text(x, y, text=name, 
                              font=("Arial", preview_font_size), 
                              fill=self.config.font_color, tags="name_text")
        
        # Update position label
        self.position_label.config(text=f"Position: ({x}, {y})")
    
    def redraw_text(self) -> None:
        """Redraw text preview and guidelines on canvas."""
        current_text = self.current_name_var.get()
        if current_text.startswith("Preview: "):
            sample_name = current_text[9:]
        else:
            sample_name = "[Sample Name]"
        
        self.redraw_text_with_name(sample_name)
    
    def preview_selected_name(self) -> None:
        """Preview the currently selected name in the text area."""
        try:
            cursor_pos = self.names_text.index("insert")
            line_start = cursor_pos.split('.')[0] + '.0'
            line_end = cursor_pos.split('.')[0] + '.end'
            selected_line = self.names_text.get(line_start, line_end).strip()
            
            if not selected_line:
                all_text = self.names_text.get("1.0", "end").strip()
                if all_text:
                    selected_line = all_text.split('\n')[0].strip()
            
            if selected_line:
                formatted_name = self.format_name(selected_line)
                self.current_name_var.set(f"Preview: {formatted_name}")
                self.redraw_text_with_name(formatted_name)
            else:
                messagebox.showinfo("Preview", "No name to preview. Add names to the text area first.")
                
        except Exception as e:
            messagebox.showerror("Preview Error", f"Failed to preview name: {str(e)}")
    
    def generate_sample_pdf(self) -> None:
        """Generate a sample PDF certificate with the first name for testing."""
        if not self.template_path:
            messagebox.showerror("Error", "Please upload a PDF template first.")
            return
        
        # Get sample name
        sample_name = "Sample Certificate"
        all_text = self.names_text.get("1.0", "end").strip()
        if all_text:
            first_line = all_text.split('\n')[0].strip()
            if first_line:
                sample_name = self.format_name(first_line)
        
        # Ask for save location
        save_path = filedialog.asksaveasfilename(
            title="Save Sample Certificate",
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            initialvalue=f"sample_{self.sanitize_filename(sample_name)}.pdf"
        )
        
        if not save_path:
            return
        
        try:
            self.current_name_var.set("Generating sample...")
            
            # Calculate positioning
            page_w, page_h = self.page_size_pts
            prev_w, prev_h = self.preview_size
            pos_x, pos_y = self.text_position
            
            scale_x = page_w / prev_w
            scale_y = page_h / prev_h
            cx = pos_x * scale_x
            cy = pos_y * scale_y
            font_size_pts = max(1, int(self.config.font_size * scale_y))
            
            # Convert color
            color_hex = self.config.font_color.lstrip("#")
            try:
                r = int(color_hex[0:2], 16) / 255.0
                g = int(color_hex[2:4], 16) / 255.0
                b = int(color_hex[4:6], 16) / 255.0
                color_tuple = (r, g, b)
            except:
                color_tuple = (0, 0, 0)
            
            # Get safe font
            safe_font = self.get_safe_font()
            
            # Create certificate
            with fitz.open(self.template_path) as tpl_doc:
                out_doc = fitz.open()
                out_page = out_doc.new_page(width=page_w, height=page_h)
                
                # Copy template
                out_page.show_pdf_page(out_page.rect, tpl_doc, 0)
                
                # Add text
                try:
                    text_len = fitz.get_text_length(sample_name, fontname=safe_font, fontsize=font_size_pts)
                    draw_x = cx - (text_len / 2.0)
                except:
                    draw_x = cx - (len(sample_name) * font_size_pts * 0.3)
                
                draw_y = cy + (font_size_pts * 0.35)
                
                out_page.insert_text(
                    (draw_x, draw_y),
                    sample_name,
                    fontsize=font_size_pts,
                    fontname=safe_font,
                    color=color_tuple,
                )
                
                # Save
                out_doc.save(save_path)
                out_doc.close()
            
            self.current_name_var.set("Sample generated!")
            
            # Ask if user wants to open the file
            result = messagebox.askyesno(
                "Sample Generated", 
                f"Sample certificate saved to:\n{save_path}\n\nWould you like to open it?"
            )
            
            if result:
                try:
                    import subprocess
                    import platform
                    
                    if platform.system() == "Windows":
                        os.startfile(save_path)
                    elif platform.system() == "Darwin":
                        subprocess.run(["open", save_path])
                    else:
                        subprocess.run(["xdg-open", save_path])
                except Exception:
                    messagebox.showinfo("Sample Generated", f"Sample saved to:\n{save_path}")
            
        except Exception as e:
            messagebox.showerror("Sample Generation Error", f"Failed to generate sample: {str(e)}")
            self.current_name_var.set("Sample generation failed")
    
    # ===== UI SETUP METHODS =====
    
    def setup_ui(self) -> None:
        """Initialize the main UI components."""
        # Main layout
        self.main_frame = Frame(self.root)
        self.main_frame.pack(fill=BOTH, expand=True)
        
        # Left side: Canvas with preview
        self.setup_canvas()
        
        # Right side: Controls
        self.setup_controls()
    
    def setup_canvas(self) -> None:
        """Setup the canvas area for template preview."""
        canvas_frame = Frame(self.main_frame)
        canvas_frame.pack(side=LEFT, fill=BOTH, expand=True)
        
        # Canvas with scrollbars
        self.canvas = Canvas(canvas_frame, bg="white")
        self.canvas.pack(side=LEFT, fill=BOTH, expand=True)
        
        # Scrollbars
        v_scroll = Scrollbar(canvas_frame, orient=VERTICAL, command=self.canvas.yview)
        v_scroll.pack(side=RIGHT, fill=Y)
        self.canvas.config(yscrollcommand=v_scroll.set)
        
        h_scroll = Scrollbar(self.root, orient=HORIZONTAL, command=self.canvas.xview)
        h_scroll.pack(side=BOTTOM, fill=X)
        self.canvas.config(xscrollcommand=h_scroll.set)
        
        # Canvas bindings
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<MouseWheel>", self.on_mousewheel)
    
    def setup_controls(self) -> None:
        """Setup the control panel on the right side."""
        controls_frame = Frame(self.main_frame, width=360)
        controls_frame.pack(side=RIGHT, fill=Y, padx=5, pady=5)
        controls_frame.pack_propagate(False)
        
        # File operations
        file_frame = Frame(controls_frame)
        file_frame.pack(fill=X, pady=5)
        
        self.ui_controls["upload"] = Button(file_frame, text="Upload PDF Template", 
                                          command=self.upload_pdf)
        self.ui_controls["upload"].pack(fill=X, pady=2)
        
        # Font settings
        font_frame = Frame(controls_frame)
        font_frame.pack(fill=X, pady=5)
        
        Label(font_frame, text="Font Settings", font=("Arial", 10, "bold")).pack(anchor="w")
        
        self.ui_controls["fontsize"] = Button(font_frame, text=f"Font Size: {self.config.font_size}", 
                                            command=self.set_font_size)
        self.ui_controls["fontsize"].pack(fill=X, pady=2)
        
        self.ui_controls["fontcolor"] = Button(font_frame, text="Font Color", 
                                             command=self.set_font_color, 
                                             bg=self.config.font_color)
        self.ui_controls["fontcolor"].pack(fill=X, pady=2)
        
        # Font selector
        Label(font_frame, text="PDF Font:").pack(anchor="w", pady=(5, 0))
        font_menu = OptionMenu(font_frame, self.selected_font_label, 
                              *self.FONT_OPTIONS.keys(), command=self.on_font_change)
        font_menu.pack(fill=X, pady=2)
        
        # Position settings
        position_frame = Frame(controls_frame)
        position_frame.pack(fill=X, pady=5)
        
        Label(position_frame, text="Position Settings", font=("Arial", 10, "bold")).pack(anchor="w")
        
        pos_info_frame = Frame(position_frame)
        pos_info_frame.pack(fill=X)
        
        self.position_label = Label(pos_info_frame, text=f"Position: {self.text_position}")
        self.position_label.pack(anchor="w")
        
        Button(position_frame, text="Reset Position", command=self.reset_position).pack(fill=X, pady=2)
        
        # Guidelines checkbox
        Checkbutton(position_frame, text="Show Guidelines", 
                   variable=self.show_guidelines_var, command=self.redraw_text).pack(anchor="w")
        
        # Names input
        names_frame = Frame(controls_frame)
        names_frame.pack(fill=BOTH, expand=True, pady=5)
        
        Label(names_frame, text="Names Input", font=("Arial", 10, "bold")).pack(anchor="w")
        
        # Preview controls
        preview_controls = Frame(names_frame)
        preview_controls.pack(fill=X, pady=2)
        
        Button(preview_controls, text="Preview Selected Name", 
               command=self.preview_selected_name).pack(side=LEFT, padx=(0, 5))
        Button(preview_controls, text="Generate Sample PDF", 
               command=self.generate_sample_pdf).pack(side=LEFT)
        
        # Names text area with scrollbar
        text_frame = Frame(names_frame)
        text_frame.pack(fill=BOTH, expand=True)
        
        self.names_text = Text(text_frame, height=15, width=38, wrap="word")
        text_scroll = Scrollbar(text_frame, orient=VERTICAL, command=self.names_text.yview)
        self.names_text.config(yscrollcommand=text_scroll.set)
        
        self.names_text.pack(side=LEFT, fill=BOTH, expand=True)
        text_scroll.pack(side=RIGHT, fill=Y)
        
        # Names buttons
        names_btn_frame = Frame(names_frame)
        names_btn_frame.pack(fill=X, pady=5)
        
        self.ui_controls["load_tb"] = Button(names_btn_frame, text="Load Names from Textbox", 
                                           command=self.load_names_from_textbox)
        self.ui_controls["load_tb"].pack(fill=X, pady=1)
        
        self.ui_controls["load_tx"] = Button(names_btn_frame, text="Load Names from File", 
                                           command=self.load_names_from_file)
        self.ui_controls["load_tx"].pack(fill=X, pady=1)
        
        self.ui_controls["clear_names"] = Button(names_btn_frame, text="Clear Names", 
                                               command=self.clear_names)
        self.ui_controls["clear_names"].pack(fill=X, pady=1)
        
        # Name formatting options - Use proper Radio buttons
        format_frame = Frame(names_frame)
        format_frame.pack(fill=X, pady=2)
        
        Label(format_frame, text="Name Format:").pack(anchor="w")
        
        from tkinter import Radiobutton
        
        Radiobutton(format_frame, text="Original", variable=self.format_var, 
                   value="original").pack(anchor="w")
        Radiobutton(format_frame, text="Title Case", variable=self.format_var, 
                   value="title").pack(anchor="w")
        Radiobutton(format_frame, text="UPPER CASE", variable=self.format_var, 
                   value="upper").pack(anchor="w")
        
        # Progress and generation - Make sure this appears at the bottom
        progress_frame = Frame(controls_frame)
        progress_frame.pack(fill=X, pady=10, side=BOTTOM)  # Force to bottom
        
        self.status_label = Label(progress_frame, textvariable=self.current_name_var, anchor="w")
        self.status_label.pack(fill=X, pady=2)
        
        self.progress = Progressbar(progress_frame, mode="determinate")
        self.progress.pack(fill=X, pady=2)
        
        # Make the generate button very prominent and ensure it's visible
        self.ui_controls["generate"] = Button(progress_frame, 
                                            text="🎓 GENERATE ALL CERTIFICATES", 
                                            command=self.start_generation, 
                                            font=("Arial", 14, "bold"),
                                            bg="#4CAF50", fg="white",
                                            height=3,
                                            relief="raised",
                                            bd=3)
        self.ui_controls["generate"].pack(fill=X, pady=15, ipady=10)
    
    def setup_menu(self) -> None:
        """Setup the menu bar."""
        menubar = Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open Template (Ctrl+O)", command=self.upload_pdf)
        file_menu.add_separator()
        
        # Recent files submenu
        self.recent_menu = Menu(file_menu, tearoff=0)
        file_menu.add_cascade(label="Recent Files", menu=self.recent_menu)
        self.update_recent_menu()
        
        file_menu.add_separator()
        file_menu.add_command(label="Save Configuration", command=self.save_config)
        file_menu.add_command(label="Load Configuration", command=self.load_config)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing)
        
        # Edit menu
        edit_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Clear Names", command=self.clear_names)
        edit_menu.add_command(label="Reset Position", command=self.reset_position)
        edit_menu.add_separator()
        edit_menu.add_command(label="Preview Selected Name", command=self.preview_selected_name)
        edit_menu.add_command(label="Generate Sample PDF", command=self.generate_sample_pdf)
        
        # Tools menu
        tools_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Generate Certificates (Ctrl+G)", command=self.start_generation)
        tools_menu.add_command(label="Validate Names", command=self.validate_names)
        tools_menu.add_separator()
        tools_menu.add_command(label="Test Font Compatibility", command=self.test_fonts_compatibility)
        
        # Help menu
        help_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
        help_menu.add_command(label="Keyboard Shortcuts", command=self.show_shortcuts)
    
    def setup_bindings(self) -> None:
        """Setup keyboard shortcuts."""
        self.root.bind('<Control-o>', lambda e: self.upload_pdf())
        self.root.bind('<Control-g>', lambda e: self.start_generation())
        self.root.bind('<Control-s>', lambda e: self.save_config())
        self.root.bind('<Escape>', lambda e: self.cancel_generation())
        self.root.bind('<F5>', lambda e: self.redraw_text())
        
        # Window close event
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def apply_config(self) -> None:
        """Apply loaded configuration to UI."""
        # Update font settings
        self.selected_font_label.set(self.config.selected_font)
        self.selected_font_internal.set(self.FONT_OPTIONS[self.config.selected_font])
        
        # Update UI elements
        if "fontsize" in self.ui_controls:
            self.ui_controls["fontsize"].config(text=f"Font Size: {self.config.font_size}")
        if "fontcolor" in self.ui_controls:
            self.ui_controls["fontcolor"].config(bg=self.config.font_color)
    
    # ===== EVENT HANDLERS =====
    
    def on_drag(self, event) -> None:
        """Handle text position dragging."""
        self.text_position = (event.x, event.y)
        self.redraw_text()
    
    def on_click(self, event) -> None:
        """Handle canvas click to set text position."""
        self.text_position = (event.x, event.y)
        self.redraw_text()
    
    def on_mousewheel(self, event) -> None:
        """Handle mouse wheel scrolling."""
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def on_font_change(self, choice: str) -> None:
        """Handle font selection change."""
        self.selected_font_internal.set(self.FONT_OPTIONS[choice])
        self.config.selected_font = choice
        
        if self.config.auto_save_config:
            self.config.save()
    
    # ===== FILE OPERATIONS =====
    
    def upload_pdf(self) -> None:
        """Upload and load PDF template with enhanced error handling."""
        file_path = filedialog.askopenfilename(
            title="Select PDF Template",
            filetypes=[("PDF Files", "*.pdf"), ("All Files", "*.*")]
        )
        if not file_path:
            return
        
        try:
            # Validate PDF
            with fitz.open(file_path) as doc:
                if len(doc) == 0:
                    raise ValueError("PDF has no pages")
                
                page_rect = doc[0].rect
                if page_rect.width <= 0 or page_rect.height <= 0:
                    raise ValueError("Invalid page dimensions")
                
                self.page_size_pts = (page_rect.width, page_rect.height)
            
            # Update state
            self.template_path = file_path
            self.config.add_recent_file(file_path)
            self.update_recent_menu()
            
            # Build preview
            img = self.build_preview_image(file_path)
            img.thumbnail((1000, 700), Image.Resampling.LANCZOS)
            self.preview_size = img.size
            self.template_preview = ImageTk.PhotoImage(img)
            
            # Update canvas
            self.canvas.delete("all")
            self.canvas.config(scrollregion=(0, 0, img.width, img.height))
            self.canvas.create_image(0, 0, anchor="nw", image=self.template_preview)
            
            # Reset position to center
            self.text_position = (img.width // 2, img.height // 2)
            self.redraw_text()
            
            # Update status
            self.current_name_var.set(f"Template loaded: {os.path.basename(file_path)}")
            
            # Auto-save config
            if self.config.auto_save_config:
                self.config.save()
                
        except fitz.FileDataError:
            messagebox.showerror("Error", "Invalid or corrupted PDF file")
        except PermissionError:
            messagebox.showerror("Error", "Permission denied. File may be open in another application.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load PDF: {str(e)}")
    
    def load_recent_file(self, file_path: str) -> None:
        """Load a recent file."""
        if os.path.exists(file_path):
            self.template_path = file_path
            try:
                # Load the file same as upload_pdf but without file dialog
                with fitz.open(file_path) as doc:
                    page_rect = doc[0].rect
                    self.page_size_pts = (page_rect.width, page_rect.height)
                
                img = self.build_preview_image(file_path)
                img.thumbnail((1000, 700), Image.Resampling.LANCZOS)
                self.preview_size = img.size
                self.template_preview = ImageTk.PhotoImage(img)
                
                self.canvas.delete("all")
                self.canvas.config(scrollregion=(0, 0, img.width, img.height))
                self.canvas.create_image(0, 0, anchor="nw", image=self.template_preview)
                
                self.text_position = (img.width // 2, img.height // 2)
                self.redraw_text()
                
                self.current_name_var.set(f"Template loaded: {os.path.basename(file_path)}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load recent file: {str(e)}")
        else:
            messagebox.showerror("Error", "File no longer exists")
            self.config.recent_files.remove(file_path)
            self.update_recent_menu()
    
    def update_recent_menu(self) -> None:
        """Update the recent files menu."""
        self.recent_menu.delete(0, 'end')
        
        if not self.config.recent_files:
            self.recent_menu.add_command(label="(No recent files)", state="disabled")
            return
        
        for file_path in self.config.recent_files:
            if os.path.exists(file_path):
                filename = os.path.basename(file_path)
                self.recent_menu.add_command(
                    label=filename, 
                    command=lambda path=file_path: self.load_recent_file(path)
                )
    
    # ===== NAME MANAGEMENT =====
    
    def load_names_from_textbox(self) -> None:
        """Load names from the textbox with validation."""
        names_input = self.names_text.get("1.0", "end").strip()
        if not names_input:
            messagebox.showwarning("Warning", "Please enter at least one name")
            return
        
        self.names_list = []
        warnings = []
        
        for line_num, line in enumerate(names_input.splitlines(), 1):
            name = line.strip()
            if name:
                if len(name) > 100:
                    warnings.append(f"Line {line_num}: Name too long (max 100 chars)")
                    continue
                
                formatted_name = self.format_name(name)
                self.names_list.append(formatted_name)
        
        if warnings:
            messagebox.showwarning("Warnings", "\n".join(warnings))
        
        if not self.names_list:
            messagebox.showwarning("Warning", "No valid names found")
            return
        
        messagebox.showinfo("Names Loaded", f"{len(self.names_list)} names loaded from textbox")
        self.current_name_var.set(f"{len(self.names_list)} names ready")
    
    def load_names_from_file(self) -> None:
        """Load names from a text file with encoding detection."""
        file_path = filedialog.askopenfilename(
            title="Select Names File",
            filetypes=[("Text Files", "*.txt"), ("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if not file_path:
            return
        
        try:
            # Try different encodings
            encodings = ['utf-8', 'utf-8-sig', 'latin1', 'cp1252']
            content = None
            
            for encoding in encodings:
                try:
                    with open(file_path, "r", encoding=encoding) as f:
                        content = f.read()
                    break
                except UnicodeDecodeError:
                    continue
            
            if content is None:
                raise ValueError("Could not decode file with any common encoding")
            
            # Parse content
            if file_path.lower().endswith('.csv'):
                lines = [line.split(',')[0].strip().strip('"') for line in content.splitlines()]
            else:
                lines = [line.strip() for line in content.splitlines()]
            
            self.names_list = []
            for line in lines:
                if line:
                    formatted_name = self.format_name(line)
                    self.names_list.append(formatted_name)
            
            # Update textbox
            self.names_text.delete("1.0", "end")
            self.names_text.insert("1.0", "\n".join(self.names_list))
            
            messagebox.showinfo("Success", f"{len(self.names_list)} names loaded from file")
            self.current_name_var.set(f"{len(self.names_list)} names ready")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load names file: {str(e)}")
    
    def clear_names(self) -> None:
        """Clear all names from the list and textbox."""
        self.names_text.delete("1.0", "end")
        self.names_list.clear()
        self.current_name_var.set("Names cleared")
    
    def validate_names(self) -> None:
        """Validate the current names list."""
        if not self.names_list:
            messagebox.showinfo("Validation", "No names to validate")
            return
        
        issues = []
        duplicates = set()
        seen = set()
        
        for i, name in enumerate(self.names_list, 1):
            # Check for duplicates
            if name.lower() in seen:
                duplicates.add(name)
            else:
                seen.add(name.lower())
            
            # Check for very short names
            if len(name) < 2:
                issues.append(f"Line {i}: Very short name '{name}'")
            
            # Check for suspicious characters
            if any(char in name for char in ['<', '>', '|', '*', '?']):
                issues.append(f"Line {i}: Suspicious characters in '{name}'")
        
        report = f"Validation Report:\n"
        report += f"Total names: {len(self.names_list)}\n"
        
        if duplicates:
            report += f"Duplicates found: {', '.join(sorted(duplicates))}\n"
        
        if issues:
            report += f"Issues:\n" + "\n".join(issues)
        else:
            report += "No issues found!"
        
        messagebox.showinfo("Name Validation", report)
    
    # ===== SETTINGS =====
    
    def set_font_size(self) -> None:
        """Set font size with validation."""
        new_size = simpledialog.askinteger(
            "Font Size", 
            "Enter font size:", 
            initialvalue=self.config.font_size,
            minvalue=8, 
            maxvalue=400
        )
        if new_size:
            self.config.font_size = new_size
            self.ui_controls["fontsize"].config(text=f"Font Size: {new_size}")
            self.redraw_text()
            
            if self.config.auto_save_config:
                self.config.save()
    
    def set_font_color(self) -> None:
        """Set font color with color picker."""
        color = colorchooser.askcolor(
            title="Pick Font Color",
            initialcolor=self.config.font_color
        )[1]
        if color:
            self.config.font_color = color
            self.ui_controls["fontcolor"].config(bg=color)
            self.redraw_text()
            
            if self.config.auto_save_config:
                self.config.save()
    
    def reset_position(self) -> None:
        """Reset text position to center."""
        if self.preview_size:
            self.text_position = (self.preview_size[0] // 2, self.preview_size[1] // 2)
            self.redraw_text()
    
    # ===== CONFIGURATION =====
    
    def save_config(self) -> None:
        """Save current configuration."""
        try:
            self.config.window_geometry = self.root.geometry()
            self.config.save()
            messagebox.showinfo("Success", "Configuration saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save configuration: {str(e)}")
    
    def load_config(self) -> None:
        """Load configuration from file."""
        config_file = filedialog.askopenfilename(
            title="Load Configuration",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        if config_file:
            try:
                self.config.load(config_file)
                self.apply_config()
                messagebox.showinfo("Success", "Configuration loaded successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load configuration: {str(e)}")
    
    # ===== GENERATION =====
    
    def create_progress_window(self) -> Tuple[Toplevel, threading.Event]:
        """Create a dedicated progress dialog with cancel option."""
        self.progress_window = Toplevel(self.root)
        self.progress_window.title("Generating Certificates")
        self.progress_window.geometry("450x200")
        self.progress_window.transient(self.root)
        self.progress_window.grab_set()
        self.progress_window.resizable(False, False)
        
        # Center the window
        self.progress_window.update_idletasks()
        x = (self.progress_window.winfo_screenwidth() // 2) - (450 // 2)
        y = (self.progress_window.winfo_screenheight() // 2) - (200 // 2)
        self.progress_window.geometry(f"450x200+{x}+{y}")
        
        # Progress content
        Label(self.progress_window, text="Generating Certificates...", 
              font=("Arial", 12, "bold")).pack(pady=10)
        
        self.progress_label = Label(self.progress_window, text="Preparing...")
        self.progress_label.pack(pady=5)
        
        self.progress_bar = Progressbar(self.progress_window, mode="determinate")
        self.progress_bar.pack(pady=10, padx=20, fill=X)
        
        # Cancel functionality
        self.generation_cancelled = threading.Event()
        
        def cancel_generation():
            self.generation_cancelled.set()
            self.progress_window.destroy()
            self.current_name_var.set("Generation cancelled")
            self.ui_controls["generate"].configure(text="Generate Certificates")
            self.set_controls_enabled(True)
        
        cancel_btn = Button(self.progress_window, text="Cancel", command=cancel_generation)
        cancel_btn.pack(pady=10)
        
        # Handle window close
        self.progress_window.protocol("WM_DELETE_WINDOW", cancel_generation)
        
        return self.progress_window, self.generation_cancelled
    
    def start_generation(self) -> None:
        """Start certificate generation process with enhanced validation."""
        # Validation
        if not self.template_path:
            messagebox.showerror("Error", "Please upload a PDF template first.")
            return
        
        if not os.path.exists(self.template_path):
            messagebox.showerror("Error", "Template file no longer exists.")
            return
        
        if not self.names_list:
            messagebox.showerror("Error", "Please load names first.")
            return
        
        # Check if output directory exists or get from user
        output_dir = self.config.default_output_dir
        if not output_dir or not os.path.exists(output_dir):
            output_dir = filedialog.askdirectory(title="Select Folder to Save Certificates")
            if not output_dir:
                return
        
        # Confirm generation
        if len(self.names_list) > 50:
            result = messagebox.askyesno(
                "Confirm Generation", 
                f"You are about to generate {len(self.names_list)} certificates. Continue?"
            )
            if not result:
                return
        
        # Disable controls and create progress window
        self.set_controls_enabled(False)
        self.ui_controls["generate"].configure(state="disabled", text="Working...")
        
        progress_window, cancelled_event = self.create_progress_window()
        
        # Prepare generation parameters with font validation
        safe_font = self.get_safe_font()
        if safe_font != self.selected_font_internal.get():
            messagebox.showwarning(
                "Font Warning", 
                f"Selected font may be incompatible. Using {safe_font} instead."
            )
        
        params = {
            "out_dir": output_dir,
            "page_pts": self.page_size_pts,
            "preview_px": self.preview_size,
            "pos_px": self.text_position,
            "font_size_preview": self.config.font_size,
            "color_hex": self.config.font_color,
            "names": self.names_list[:],
            "tpl": self.template_path,
            "fontname": safe_font,
            "cancelled": cancelled_event,
        }
        
        # Start generation thread
        threading.Thread(target=self.worker_generate, args=(params,), daemon=True).start()
    
    def worker_generate(self, params: Dict[str, Any]) -> None:
        """Generate certificates in a separate thread with improved error handling."""
        try:
            # Extract parameters
            out_dir = params["out_dir"]
            page_w, page_h = params["page_pts"]
            prev_w, prev_h = params["preview_px"]
            pos_x, pos_y = params["pos_px"]
            font_size_preview = params["font_size_preview"]
            color_hex = params["color_hex"]
            names = params["names"]
            tpl_path = params["tpl"]
            fontname = params["fontname"]
            cancelled = params["cancelled"]
            
            # Calculate scaling
            scale_x = page_w / prev_w
            scale_y = page_h / prev_h
            cx = pos_x * scale_x
            cy = pos_y * scale_y
            font_size_pts = max(1, int(font_size_preview * scale_y))
            
            # Convert color to RGB tuple (0-1 range)
            color_hex = color_hex.lstrip("#")
            try:
                r = int(color_hex[0:2], 16) / 255.0
                g = int(color_hex[2:4], 16) / 255.0
                b = int(color_hex[4:6], 16) / 255.0
                color_tuple = (r, g, b)
            except (ValueError, IndexError):
                color_tuple = (0, 0, 0)
            
            # Start progress tracking
            self.progress_q.put(("start", len(names)))
            
            # Open template document
            try:
                tpl_doc = fitz.open(tpl_path)
            except Exception as e:
                self.progress_q.put(("error", f"Failed to open template: {str(e)}"))
                return
            
            successful_count = 0
            failed_names = []
            
            # Generate certificates
            for idx, raw_name in enumerate(names, start=1):
                # Check for cancellation
                if cancelled.is_set():
                    self.progress_q.put(("cancelled",))
                    return
                
                name = raw_name.strip()
                self.progress_q.put(("step", idx, name))
                
                try:
                    # Create new document
                    out_doc = fitz.open()
                    out_page = out_doc.new_page(width=page_w, height=page_h)
                    
                    # Copy template content (keeps vector quality)
                    out_page.show_pdf_page(out_page.rect, tpl_doc, 0)
                    
                    # Calculate text positioning with better centering and font fallback
                    try:
                        text_len = fitz.get_text_length(name, fontname=fontname, fontsize=font_size_pts)
                        draw_x = cx - (text_len / 2.0)
                    except:
                        try:
                            text_len = fitz.get_text_length(name, fontname="helvetica", fontsize=font_size_pts)
                            draw_x = cx - (text_len / 2.0)
                            fontname = "helvetica"
                        except:
                            draw_x = cx - (len(name) * font_size_pts * 0.3)
                    
                    draw_y = cy + (font_size_pts * 0.35)
                    
                    # Insert text with font fallback
                    try:
                        out_page.insert_text(
                            (draw_x, draw_y),
                            name,
                            fontsize=font_size_pts,
                            fontname=fontname,
                            color=color_tuple,
                        )
                    except Exception as font_error:
                        try:
                            out_page.insert_text(
                                (draw_x, draw_y),
                                name,
                                fontsize=font_size_pts,
                                fontname="helvetica",
                                color=color_tuple,
                            )
                        except:
                            out_page.insert_text(
                                (draw_x, draw_y),
                                name,
                                fontsize=font_size_pts,
                                fontname="times-roman",
                                color=color_tuple,
                            )
                    
                    # Save certificate
                    filename = self.sanitize_filename(name)
                    pdf_path = os.path.join(out_dir, f"{filename}.pdf")
                    
                    # Handle duplicate filenames
                    counter = 1
                    original_path = pdf_path
                    while os.path.exists(pdf_path):
                        base_name = os.path.splitext(original_path)[0]
                        pdf_path = f"{base_name}_{counter}.pdf"
                        counter += 1
                    
                    out_doc.save(pdf_path)
                    out_doc.close()
                    successful_count += 1
                    
                except Exception as e:
                    failed_names.append(f"{name}: {str(e)}")
                    continue
            
            tpl_doc.close()
            
            # Report results
            if failed_names:
                self.progress_q.put(("partial_done", out_dir, successful_count, failed_names))
            else:
                self.progress_q.put(("done", out_dir, successful_count))
                
        except Exception as e:
            self.progress_q.put(("error", f"Generation failed: {str(e)}"))
    
    def cancel_generation(self) -> None:
        """Cancel ongoing generation."""
        if hasattr(self, 'generation_cancelled'):
            self.generation_cancelled.set()
    
    def poll_queue(self) -> None:
        """Poll the progress queue for updates from worker thread."""
        try:
            while True:
                message = self.progress_q.get_nowait()
                kind = message[0]
                
                if kind == "start":
                    total = message[1]
                    if hasattr(self, 'progress_bar'):
                        self.progress_bar["maximum"] = total
                        self.progress_bar["value"] = 0
                    self.progress["maximum"] = total
                    self.progress["value"] = 0
                    self.current_name_var.set("Starting generation...")
                    
                elif kind == "step":
                    idx, name = message[1], message[2]
                    if hasattr(self, 'progress_bar'):
                        self.progress_bar["value"] = idx
                        self.progress_label.config(text=f"Processing: {name} ({idx}/{int(self.progress_bar['maximum'])})")
                    self.progress["value"] = idx
                    self.current_name_var.set(f"Processing: {name} ({idx}/{int(self.progress['maximum'])})")
                    
                elif kind == "done":
                    out_dir, count = message[1], message[2]
                    self.finish_generation()
                    messagebox.showinfo("Success", f"{count} certificates generated successfully!\n\nSaved to: {out_dir}")
                    
                elif kind == "partial_done":
                    out_dir, success_count, failed_names = message[1], message[2], message[3]
                    self.finish_generation()
                    
                    error_msg = f"{success_count} certificates generated successfully.\n\n"
                    error_msg += f"{len(failed_names)} failed:\n" + "\n".join(failed_names[:10])
                    if len(failed_names) > 10:
                        error_msg += f"\n... and {len(failed_names) - 10} more"
                    error_msg += f"\n\nSaved to: {out_dir}"
                    
                    messagebox.showwarning("Partial Success", error_msg)
                    
                elif kind == "cancelled":
                    self.finish_generation()
                    messagebox.showinfo("Cancelled", "Certificate generation was cancelled.")
                    
                elif kind == "error":
                    error_msg = message[1]
                    self.finish_generation()
                    messagebox.showerror("Generation Error", error_msg)
                    
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.poll_queue)
    
    def finish_generation(self) -> None:
        """Clean up after generation completion."""
        if hasattr(self, 'progress_window') and self.progress_window:
            try:
                self.progress_window.destroy()
            except:
                pass
            self.progress_window = None
        
        self.current_name_var.set("Ready")
        self.ui_controls["generate"].configure(text="Generate Certificates")
        self.set_controls_enabled(True)
    
    # ===== DIALOGS =====
    
    def show_about(self) -> None:
        """Show about dialog."""
        about_text = """Enhanced Certificate Generator v2.0

A powerful tool for generating personalized certificates from PDF templates.

Features:
• Vector-quality PDF output
• Drag-and-drop text positioning
• Multiple font options
• Batch processing
• Recent files support
• Configuration management
• Progress tracking with cancel option

Created with Python and tkinter
Uses PyMuPDF for PDF processing"""
        
        messagebox.showinfo("About", about_text)
    
    def show_shortcuts(self) -> None:
        """Show keyboard shortcuts dialog."""
        shortcuts_text = """Keyboard Shortcuts:

Ctrl+O    Open PDF Template
Ctrl+G    Generate Certificates
Ctrl+S    Save Configuration
Escape    Cancel Generation
F5        Refresh Preview

Mouse Controls:
Click     Set text position
Drag      Move text position
Scroll    Navigate canvas"""
        
        messagebox.showinfo("Keyboard Shortcuts", shortcuts_text)
    
    def on_closing(self) -> None:
        """Handle application closing."""
        try:
            # Save window geometry
            self.config.window_geometry = self.root.geometry()
            
            # Auto-save configuration
            if self.config.auto_save_config:
                self.config.save()
            
            # Clean up temp files
            self.cleanup_temp_files()
            
            # Cancel any ongoing generation
            if hasattr(self, 'generation_cancelled'):
                self.generation_cancelled.set()
            
        except Exception:
            pass
        finally:
            self.root.destroy()
    
    def run(self) -> None:
        """Start the application main loop."""
        self.root.mainloop()


def main():
    """Main entry point for the application."""
    try:
        app = CertificateGenerator()
        app.run()
    except Exception as e:
        print(f"Failed to start application: {e}")
        messagebox.showerror("Startup Error", f"Failed to start application: {e}")


if __name__ == "__main__":
    main()
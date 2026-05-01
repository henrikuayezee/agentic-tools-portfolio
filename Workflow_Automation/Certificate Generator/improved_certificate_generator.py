"""
Enhanced Certificate Generator v3.0
Improved architecture with better separation of concerns, error handling, and modern Python features.
"""

import asyncio
import logging
import threading
import queue
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
from enum import Enum, auto
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any, Union, Callable
import tempfile
import json
import re
import io
from datetime import datetime

# GUI imports
from tkinter import (
    Tk, Canvas, Button, filedialog, simpledialog,
    colorchooser, Text, messagebox, Frame, Scrollbar,
    VERTICAL, HORIZONTAL, RIGHT, LEFT, BOTH, Y, X, BOTTOM,
    StringVar, Label, OptionMenu, Toplevel, Menu, Checkbutton,
    BooleanVar, Entry, Radiobutton
)
from tkinter.ttk import Progressbar

# PDF and image processing
from pdf2image import convert_from_path
from PIL import Image, ImageTk
import fitz  # PyMuPDF

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('certificate_generator.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class NameFormat(Enum):
    """Name formatting options."""
    ORIGINAL = "original"
    TITLE_CASE = "title"
    UPPER_CASE = "upper"
    ALL_CAPS = "all_caps"  # New ALL CAPS option


class FontFamily(Enum):
    """Available font families with their PyMuPDF names."""
    HELVETICA = ("Helvetica", "helvetica")
    HELVETICA_BOLD = ("Helvetica Bold", "helvetica-bold")
    HELVETICA_ITALIC = ("Helvetica Italic", "helvetica-oblique")
    HELVETICA_BOLD_ITALIC = ("Helvetica Bold Italic", "helvetica-boldoblique")
    TIMES = ("Times", "times-roman")
    TIMES_BOLD = ("Times Bold", "times-bold")
    TIMES_ITALIC = ("Times Italic", "times-italic")
    TIMES_BOLD_ITALIC = ("Times Bold Italic", "times-bolditalic")
    COURIER = ("Courier", "courier")
    COURIER_BOLD = ("Courier Bold", "courier-bold")
    COURIER_ITALIC = ("Courier Italic", "courier-oblique")
    COURIER_BOLD_ITALIC = ("Courier Bold Italic", "courier-boldoblique")

    @property
    def display_name(self) -> str:
        return self.value[0]

    @property
    def pdf_name(self) -> str:
        return self.value[1]


@dataclass
class GenerationProgress:
    """Progress tracking for certificate generation."""
    current_index: int = 0
    total_count: int = 0
    current_name: str = ""
    successful_count: int = 0
    failed_names: List[str] = field(default_factory=list)
    cancelled: bool = False
    completed: bool = False


@dataclass
class AppConfig:
    """Application configuration with validation."""
    font_size: int = 48
    font_color: str = "#000000"
    selected_font: FontFamily = FontFamily.HELVETICA
    default_output_dir: str = ""
    recent_files: List[str] = field(default_factory=list)
    max_recent_files: int = 5
    window_geometry: str = "1400x800"
    auto_save_config: bool = True
    name_format: NameFormat = NameFormat.ORIGINAL
    show_guidelines: bool = True

    def __post_init__(self):
        """Validate configuration values after initialization."""
        self.font_size = max(8, min(400, self.font_size))
        if not re.match(r'^#[0-9A-Fa-f]{6}$', self.font_color):
            self.font_color = "#000000"
        # Validate recent files exist
        self.recent_files = [f for f in self.recent_files if Path(f).exists()][:self.max_recent_files]


class ConfigService:
    """Service for managing application configuration."""

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path("cert_config.json")
        self.config = AppConfig()

    def load(self) -> AppConfig:
        """Load configuration from file with error handling."""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # Convert font name back to enum
                font_name = data.get('selected_font', 'HELVETICA')
                if isinstance(font_name, str) and hasattr(FontFamily, font_name):
                    data['selected_font'] = getattr(FontFamily, font_name)
                else:
                    data['selected_font'] = FontFamily.HELVETICA

                # Convert name format back to enum
                format_name = data.get('name_format', 'ORIGINAL')
                if isinstance(format_name, str) and hasattr(NameFormat, format_name):
                    data['name_format'] = getattr(NameFormat, format_name)
                else:
                    data['name_format'] = NameFormat.ORIGINAL

                self.config = AppConfig(**{k: v for k, v in data.items() if hasattr(AppConfig, k)})
                logger.info(f"Configuration loaded from {self.config_path}")
        except Exception as e:
            logger.warning(f"Could not load config: {e}. Using defaults.")

        return self.config

    def save(self) -> None:
        """Save configuration to file."""
        try:
            data = asdict(self.config)
            # Convert enums to their names for JSON serialization
            data['selected_font'] = self.config.selected_font.name
            data['name_format'] = self.config.name_format.name

            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
            raise

    def add_recent_file(self, filepath: Path) -> None:
        """Add a file to recent files list."""
        filepath_str = str(filepath)
        if filepath_str in self.config.recent_files:
            self.config.recent_files.remove(filepath_str)
        self.config.recent_files.insert(0, filepath_str)
        self.config.recent_files = self.config.recent_files[:self.config.max_recent_files]

        # Remove non-existent files
        self.config.recent_files = [f for f in self.config.recent_files if Path(f).exists()]


class NameService:
    """Service for handling name processing and formatting."""

    @staticmethod
    def format_name(name: str, format_type: NameFormat) -> str:
        """Format name according to specified format."""
        name = name.strip()
        if format_type == NameFormat.TITLE_CASE:
            return name.title()
        elif format_type == NameFormat.UPPER_CASE:
            return name.upper()
        elif format_type == NameFormat.ALL_CAPS:
            return name.upper()  # Same as UPPER_CASE but semantically different
        return name  # ORIGINAL

    @staticmethod
    def sanitize_filename(name: str) -> str:
        """Sanitize filename by removing invalid characters."""
        name = re.sub(r'[<>:"/\\|?*]', "", name).strip()
        return name or "certificate"

    @staticmethod
    def validate_names(names: List[str]) -> Tuple[List[str], List[str]]:
        """Validate names and return valid names and warnings."""
        valid_names = []
        warnings = []

        for i, name in enumerate(names, 1):
            name = name.strip()
            if not name:
                continue

            if len(name) > 100:
                warnings.append(f"Line {i}: Name too long (max 100 chars): {name[:20]}...")
                continue

            if len(name) < 2:
                warnings.append(f"Line {i}: Very short name: '{name}'")

            if any(char in name for char in ['<', '>', '|', '*', '?']):
                warnings.append(f"Line {i}: Suspicious characters in: '{name}'")

            valid_names.append(name)

        return valid_names, warnings

    @staticmethod
    def load_from_file(filepath: Path) -> List[str]:
        """Load names from file with encoding detection."""
        encodings = ['utf-8', 'utf-8-sig', 'latin1', 'cp1252']

        for encoding in encodings:
            try:
                content = filepath.read_text(encoding=encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("Could not decode file with any common encoding")

        # Parse content based on file extension
        if filepath.suffix.lower() == '.csv':
            lines = [line.split(',')[0].strip().strip('"') for line in content.splitlines()]
        else:
            lines = [line.strip() for line in content.splitlines()]

        return [line for line in lines if line]


class PDFService:
    """Service for PDF processing and certificate generation."""

    def __init__(self):
        self.temp_files: List[Path] = []

    @contextmanager
    def temp_file_manager(self):
        """Context manager for temporary file cleanup."""
        try:
            yield
        finally:
            self.cleanup_temp_files()

    def cleanup_temp_files(self) -> None:
        """Clean up temporary files."""
        for temp_file in self.temp_files:
            try:
                if temp_file.exists():
                    temp_file.unlink()
            except Exception as e:
                logger.warning(f"Could not remove temp file {temp_file}: {e}")
        self.temp_files.clear()

    def validate_pdf(self, pdf_path: Path) -> Tuple[float, float]:
        """Validate PDF and return page dimensions."""
        try:
            with fitz.open(pdf_path) as doc:
                if len(doc) == 0:
                    raise ValueError("PDF has no pages")

                page_rect = doc[0].rect
                if page_rect.width <= 0 or page_rect.height <= 0:
                    raise ValueError("Invalid page dimensions")

                return page_rect.width, page_rect.height
        except fitz.FileDataError:
            raise ValueError("Invalid or corrupted PDF file")
        except PermissionError:
            raise ValueError("Permission denied. File may be open in another application")

    def build_preview_image(self, pdf_path: Path, max_size: Tuple[int, int] = (1000, 700)) -> Image.Image:
        """Build preview image from PDF template."""
        try:
            # Try pdf2image first for better quality
            images = convert_from_path(pdf_path, first_page=1, last_page=1, dpi=150)
            img = images[0]
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            return img
        except Exception:
            logger.warning("pdf2image failed, falling back to PyMuPDF")

        try:
            # Fallback to PyMuPDF
            with fitz.open(pdf_path) as doc:
                page = doc[0]
                mat = fitz.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=mat, alpha=False)
                data = pix.tobytes("png")
                img = Image.open(io.BytesIO(data))
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                return img
        except Exception:
            logger.warning("PyMuPDF preview failed, creating placeholder")

        # Create placeholder image
        try:
            with fitz.open(pdf_path) as doc:
                rect = doc[0].rect
                w, h = int(rect.width), int(rect.height)
        except Exception:
            w, h = 842, 595

        scale = min(max_size[0] / w, max_size[1] / h)
        final_w, final_h = max(1, int(w * scale)), max(1, int(h * scale))

        return Image.new("RGB", (final_w, final_h), "white")

    def test_font_compatibility(self, font: FontFamily) -> bool:
        """Test if a font works with PyMuPDF."""
        try:
            test_doc = fitz.open()
            test_page = test_doc.new_page()
            test_page.insert_text((100, 100), "Test Text", fontsize=12, fontname=font.pdf_name, color=(0, 0, 0))
            test_doc.close()
            return True
        except Exception as e:
            logger.debug(f"Font {font.display_name} compatibility test failed: {e}")
            return False

    def get_safe_font(self, preferred_font: FontFamily) -> FontFamily:
        """Get a font that's guaranteed to work with PyMuPDF."""
        if self.test_font_compatibility(preferred_font):
            return preferred_font

        # Try fallback fonts
        fallback_fonts = [FontFamily.HELVETICA, FontFamily.TIMES, FontFamily.COURIER]
        for font in fallback_fonts:
            if self.test_font_compatibility(font):
                return font

        return FontFamily.HELVETICA  # Last resort

    def generate_certificate(self,
                           template_path: Path,
                           name: str,
                           output_path: Path,
                           font: FontFamily,
                           font_size: int,
                           color: Tuple[float, float, float],
                           position: Tuple[float, float],
                           page_size: Tuple[float, float]) -> None:
        """Generate a single certificate."""
        try:
            with fitz.open(template_path) as tpl_doc:
                out_doc = fitz.open()
                out_page = out_doc.new_page(width=page_size[0], height=page_size[1])

                # Copy template content
                out_page.show_pdf_page(out_page.rect, tpl_doc, 0)

                # Calculate text positioning
                safe_font = self.get_safe_font(font)
                try:
                    text_len = fitz.get_text_length(name, fontname=safe_font.pdf_name, fontsize=font_size)
                    draw_x = position[0] - (text_len / 2.0)
                except Exception:
                    draw_x = position[0] - (len(name) * font_size * 0.3)

                draw_y = position[1] + (font_size * 0.35)

                # Insert text with font fallback
                try:
                    out_page.insert_text(
                        (draw_x, draw_y),
                        name,
                        fontsize=font_size,
                        fontname=safe_font.pdf_name,
                        color=color,
                    )
                except Exception:
                    # Ultimate fallback
                    out_page.insert_text(
                        (draw_x, draw_y),
                        name,
                        fontsize=font_size,
                        fontname=FontFamily.HELVETICA.pdf_name,
                        color=color,
                    )

                # Save certificate
                out_doc.save(output_path)
                out_doc.close()

        except Exception as e:
            logger.error(f"Failed to generate certificate for {name}: {e}")
            raise


class CertificateGeneratorUI:
    """Main UI class with improved separation of concerns."""

    def __init__(self):
        # Initialize services
        self.config_service = ConfigService()
        self.name_service = NameService()
        self.pdf_service = PDFService()

        # Load configuration
        self.config = self.config_service.load()

        # Initialize state
        self.template_path: Optional[Path] = None
        self.template_preview: Optional[ImageTk.PhotoImage] = None
        self.page_size_pts: Tuple[float, float] = (842, 595)
        self.preview_size: Tuple[int, int] = (800, 600)
        self.text_position: Tuple[int, int] = (100, 100)
        self.names_list: List[str] = []
        self.generation_cancelled = threading.Event()
        self.progress_window: Optional[Toplevel] = None

        # Queue for thread communication
        self.progress_q: queue.Queue = queue.Queue()

        # Initialize UI
        self.root = Tk()
        self.root.title("Enhanced Certificate Generator v3.0")
        self.root.geometry(self.config.window_geometry)

        # Variables
        self.current_name_var = StringVar(self.root, value="")
        self.selected_font_var = StringVar(self.root, value=self.config.selected_font.display_name)
        self.show_guidelines_var = BooleanVar(self.root, value=self.config.show_guidelines)
        self.format_var = StringVar(value=self.config.name_format.value)

        # UI controls dictionary
        self.ui_controls: Dict[str, Any] = {}

        # Setup UI
        self.setup_ui()
        self.setup_menu()
        self.setup_bindings()
        self.apply_config()

        # Start queue polling
        self.root.after(100, self.poll_queue)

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
        font_options = [font.display_name for font in FontFamily]
        font_menu = OptionMenu(font_frame, self.selected_font_var,
                              *font_options, command=self.on_font_change)
        font_menu.pack(fill=X, pady=2)

        # Position settings
        position_frame = Frame(controls_frame)
        position_frame.pack(fill=X, pady=5)

        Label(position_frame, text="Position Settings", font=("Arial", 10, "bold")).pack(anchor="w")

        self.position_label = Label(position_frame, text=f"Position: {self.text_position}")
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

        self.names_text = Text(text_frame, height=12, width=38, wrap="word")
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

        # Name formatting options with ALL CAPS
        format_frame = Frame(names_frame)
        format_frame.pack(fill=X, pady=2)

        Label(format_frame, text="Name Format:").pack(anchor="w")

        Radiobutton(format_frame, text="Original", variable=self.format_var,
                   value=NameFormat.ORIGINAL.value, command=self.on_format_change).pack(anchor="w")
        Radiobutton(format_frame, text="Title Case", variable=self.format_var,
                   value=NameFormat.TITLE_CASE.value, command=self.on_format_change).pack(anchor="w")
        Radiobutton(format_frame, text="UPPER CASE", variable=self.format_var,
                   value=NameFormat.UPPER_CASE.value, command=self.on_format_change).pack(anchor="w")
        Radiobutton(format_frame, text="ALL CAPS", variable=self.format_var,
                   value=NameFormat.ALL_CAPS.value, command=self.on_format_change).pack(anchor="w")

        # Progress and generation
        progress_frame = Frame(controls_frame)
        progress_frame.pack(fill=X, pady=10, side=BOTTOM)

        self.status_label = Label(progress_frame, textvariable=self.current_name_var, anchor="w")
        self.status_label.pack(fill=X, pady=2)

        self.progress = Progressbar(progress_frame, mode="determinate")
        self.progress.pack(fill=X, pady=2)

        # Generate button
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
        self.selected_font_var.set(self.config.selected_font.display_name)
        self.format_var.set(self.config.name_format.value)
        self.show_guidelines_var.set(self.config.show_guidelines)

        # Update UI elements
        if "fontsize" in self.ui_controls:
            self.ui_controls["fontsize"].config(text=f"Font Size: {self.config.font_size}")
        if "fontcolor" in self.ui_controls:
            self.ui_controls["fontcolor"].config(bg=self.config.font_color)

    # Event handlers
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
        for font in FontFamily:
            if font.display_name == choice:
                self.config.selected_font = font
                break

        if self.config.auto_save_config:
            self.config_service.save()

    def on_format_change(self) -> None:
        """Handle name format change."""
        format_value = self.format_var.get()
        for fmt in NameFormat:
            if fmt.value == format_value:
                self.config.name_format = fmt
                break

        # Update preview with new format
        self.redraw_text()

        if self.config.auto_save_config:
            self.config_service.save()

    # File operations
    def upload_pdf(self) -> None:
        """Upload and load PDF template with enhanced error handling."""
        file_path = filedialog.askopenfilename(
            title="Select PDF Template",
            filetypes=[("PDF Files", "*.pdf"), ("All Files", "*.*")]
        )
        if not file_path:
            return

        try:
            pdf_path = Path(file_path)
            page_width, page_height = self.pdf_service.validate_pdf(pdf_path)

            # Update state
            self.template_path = pdf_path
            self.page_size_pts = (page_width, page_height)
            self.config_service.add_recent_file(pdf_path)
            self.update_recent_menu()

            # Build preview
            img = self.pdf_service.build_preview_image(pdf_path)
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
            self.current_name_var.set(f"Template loaded: {pdf_path.name}")

            # Auto-save config
            if self.config.auto_save_config:
                self.config_service.save()

        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            logger.error(f"Failed to load PDF: {e}")
            messagebox.showerror("Error", f"Failed to load PDF: {str(e)}")

    def load_recent_file(self, file_path: str) -> None:
        """Load a recent file."""
        try:
            pdf_path = Path(file_path)
            if not pdf_path.exists():
                messagebox.showerror("Error", "File no longer exists")
                self.config.recent_files.remove(file_path)
                self.update_recent_menu()
                return

            page_width, page_height = self.pdf_service.validate_pdf(pdf_path)

            self.template_path = pdf_path
            self.page_size_pts = (page_width, page_height)

            img = self.pdf_service.build_preview_image(pdf_path)
            self.preview_size = img.size
            self.template_preview = ImageTk.PhotoImage(img)

            self.canvas.delete("all")
            self.canvas.config(scrollregion=(0, 0, img.width, img.height))
            self.canvas.create_image(0, 0, anchor="nw", image=self.template_preview)

            self.text_position = (img.width // 2, img.height // 2)
            self.redraw_text()

            self.current_name_var.set(f"Template loaded: {pdf_path.name}")

        except Exception as e:
            logger.error(f"Failed to load recent file: {e}")
            messagebox.showerror("Error", f"Failed to load recent file: {str(e)}")

    def update_recent_menu(self) -> None:
        """Update the recent files menu."""
        self.recent_menu.delete(0, 'end')

        if not self.config.recent_files:
            self.recent_menu.add_command(label="(No recent files)", state="disabled")
            return

        for file_path in self.config.recent_files:
            path_obj = Path(file_path)
            if path_obj.exists():
                self.recent_menu.add_command(
                    label=path_obj.name,
                    command=lambda path=file_path: self.load_recent_file(path)
                )

    # Name management
    def load_names_from_textbox(self) -> None:
        """Load names from the textbox with validation."""
        names_input = self.names_text.get("1.0", "end").strip()
        if not names_input:
            messagebox.showwarning("Warning", "Please enter at least one name")
            return

        raw_names = [line.strip() for line in names_input.splitlines() if line.strip()]
        valid_names, warnings = self.name_service.validate_names(raw_names)

        if warnings:
            messagebox.showwarning("Warnings", "\n".join(warnings))

        if not valid_names:
            messagebox.showwarning("Warning", "No valid names found")
            return

        # Store original names - formatting will be applied at generation time
        self.names_list = valid_names

        messagebox.showinfo("Names Loaded", f"{len(self.names_list)} names loaded from textbox")
        self.current_name_var.set(f"{len(self.names_list)} names ready")

    def load_names_from_file(self) -> None:
        """Load names from a text file."""
        file_path = filedialog.askopenfilename(
            title="Select Names File",
            filetypes=[("Text Files", "*.txt"), ("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if not file_path:
            return

        try:
            names = self.name_service.load_from_file(Path(file_path))
            valid_names, warnings = self.name_service.validate_names(names)

            if warnings:
                messagebox.showwarning("Warnings", "\n".join(warnings))

            # Store original names - formatting will be applied at generation time
            self.names_list = valid_names

            # Update textbox with original names
            self.names_text.delete("1.0", "end")
            self.names_text.insert("1.0", "\n".join(self.names_list))

            messagebox.showinfo("Success", f"{len(self.names_list)} names loaded from file")
            self.current_name_var.set(f"{len(self.names_list)} names ready")

        except Exception as e:
            logger.error(f"Failed to load names file: {e}")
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
            name_lower = name.lower()
            if name_lower in seen:
                duplicates.add(name)
            else:
                seen.add(name_lower)

            # Check for very short names
            if len(name) < 2:
                issues.append(f"Line {i}: Very short name '{name}'")

            # Check for suspicious characters
            if any(char in name for char in ['<', '>', '|', '*', '?']):
                issues.append(f"Line {i}: Suspicious characters in '{name}'")

        report = f"Validation Report:\n"
        report += f"Total names: {len(self.names_list)}\n"
        report += f"Format: {self.config.name_format.value.replace('_', ' ').title()}\n"

        if duplicates:
            report += f"Duplicates found: {', '.join(sorted(duplicates))}\n"

        if issues:
            report += f"Issues:\n" + "\n".join(issues)
        else:
            report += "No issues found!"

        messagebox.showinfo("Name Validation", report)

    # Settings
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
                self.config_service.save()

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
                self.config_service.save()

    def reset_position(self) -> None:
        """Reset text position to center."""
        if self.preview_size:
            self.text_position = (self.preview_size[0] // 2, self.preview_size[1] // 2)
            self.redraw_text()

    # Preview methods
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
                formatted_name = self.name_service.format_name(selected_line, self.config.name_format)
                self.current_name_var.set(f"Preview: {formatted_name}")
                self.redraw_text_with_name(formatted_name)
            else:
                messagebox.showinfo("Preview", "No name to preview. Add names to the text area first.")

        except Exception as e:
            logger.error(f"Preview error: {e}")
            messagebox.showerror("Preview Error", f"Failed to preview name: {str(e)}")

    def generate_sample_pdf(self) -> None:
        """Generate a sample PDF certificate."""
        if not self.template_path:
            messagebox.showerror("Error", "Please upload a PDF template first.")
            return

        # Get sample name
        sample_name = "Sample Certificate"
        all_text = self.names_text.get("1.0", "end").strip()
        if all_text:
            first_line = all_text.split('\n')[0].strip()
            if first_line:
                sample_name = self.name_service.format_name(first_line, self.config.name_format)

        # Ask for save location
        safe_filename = self.name_service.sanitize_filename(sample_name)
        save_path = filedialog.asksaveasfilename(
            title="Save Sample Certificate",
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            initialvalue=f"sample_{safe_filename}.pdf"
        )

        if not save_path:
            return

        try:
            self.current_name_var.set("Generating sample...")

            # Calculate positioning and scaling
            page_w, page_h = self.page_size_pts
            prev_w, prev_h = self.preview_size
            pos_x, pos_y = self.text_position

            scale_x = page_w / prev_w
            scale_y = page_h / prev_h
            actual_x = pos_x * scale_x
            actual_y = pos_y * scale_y
            font_size_pts = max(1, int(self.config.font_size * scale_y))

            # Convert color
            color_hex = self.config.font_color.lstrip("#")
            try:
                r = int(color_hex[0:2], 16) / 255.0
                g = int(color_hex[2:4], 16) / 255.0
                b = int(color_hex[4:6], 16) / 255.0
                color_tuple = (r, g, b)
            except (ValueError, IndexError):
                color_tuple = (0, 0, 0)

            # Generate the certificate
            self.pdf_service.generate_certificate(
                template_path=self.template_path,
                name=sample_name,
                output_path=Path(save_path),
                font=self.config.selected_font,
                font_size=font_size_pts,
                color=color_tuple,
                position=(actual_x, actual_y),
                page_size=self.page_size_pts
            )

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
                        import os
                        os.startfile(save_path)
                    elif platform.system() == "Darwin":
                        subprocess.run(["open", save_path])
                    else:
                        subprocess.run(["xdg-open", save_path])
                except Exception as e:
                    logger.warning(f"Could not open file: {e}")
                    messagebox.showinfo("Sample Generated", f"Sample saved to:\n{save_path}")

        except Exception as e:
            logger.error(f"Sample generation failed: {e}")
            messagebox.showerror("Sample Generation Error", f"Failed to generate sample: {str(e)}")
            self.current_name_var.set("Sample generation failed")

    def test_fonts_compatibility(self) -> None:
        """Test all available fonts and show compatibility report."""
        compatible_fonts = []
        incompatible_fonts = []

        for font in FontFamily:
            if self.pdf_service.test_font_compatibility(font):
                compatible_fonts.append(font.display_name)
            else:
                incompatible_fonts.append(font.display_name)

        report = "Font Compatibility Report:\n\n"
        report += f"Compatible fonts ({len(compatible_fonts)}):\n"
        report += "\n".join(f"✓ {font}" for font in compatible_fonts)

        if incompatible_fonts:
            report += f"\n\nIncompatible fonts ({len(incompatible_fonts)}):\n"
            report += "\n".join(f"✗ {font}" for font in incompatible_fonts)

        messagebox.showinfo("Font Compatibility", report)

    # Configuration
    def save_config(self) -> None:
        """Save current configuration."""
        try:
            self.config.window_geometry = self.root.geometry()
            self.config.show_guidelines = self.show_guidelines_var.get()
            self.config_service.save()
            messagebox.showinfo("Success", "Configuration saved successfully!")
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            messagebox.showerror("Error", f"Failed to save configuration: {str(e)}")

    def load_config(self) -> None:
        """Load configuration from file."""
        config_file = filedialog.askopenfilename(
            title="Load Configuration",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        if config_file:
            try:
                self.config_service.config_path = Path(config_file)
                self.config = self.config_service.load()
                self.apply_config()
                messagebox.showinfo("Success", "Configuration loaded successfully!")
            except Exception as e:
                logger.error(f"Failed to load configuration: {e}")
                messagebox.showerror("Error", f"Failed to load configuration: {str(e)}")

    def set_controls_enabled(self, enabled: bool) -> None:
        """Enable or disable UI controls."""
        state = "normal" if enabled else "disabled"
        for widget in self.ui_controls.values():
            try:
                widget.configure(state=state)
            except Exception:
                pass

    # Generation
    def start_generation(self) -> None:
        """Start certificate generation process."""
        # Validation
        if not self.template_path:
            messagebox.showerror("Error", "Please upload a PDF template first.")
            return

        if not self.template_path.exists():
            messagebox.showerror("Error", "Template file no longer exists.")
            return

        if not self.names_list:
            messagebox.showerror("Error", "Please load names first.")
            return

        # Get output directory
        output_dir = self.config.default_output_dir
        if not output_dir or not Path(output_dir).exists():
            output_dir = filedialog.askdirectory(title="Select Folder to Save Certificates")
            if not output_dir:
                return

        output_path = Path(output_dir)

        # Confirm generation for large batches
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

        # Prepare generation parameters
        safe_font = self.pdf_service.get_safe_font(self.config.selected_font)
        if safe_font != self.config.selected_font:
            messagebox.showwarning(
                "Font Warning",
                f"Selected font may be incompatible. Using {safe_font.display_name} instead."
            )

        # Calculate positioning and scaling
        page_w, page_h = self.page_size_pts
        prev_w, prev_h = self.preview_size
        pos_x, pos_y = self.text_position

        scale_x = page_w / prev_w
        scale_y = page_h / prev_h
        actual_x = pos_x * scale_x
        actual_y = pos_y * scale_y
        font_size_pts = max(1, int(self.config.font_size * scale_y))

        # Convert color
        color_hex = self.config.font_color.lstrip("#")
        try:
            r = int(color_hex[0:2], 16) / 255.0
            g = int(color_hex[2:4], 16) / 255.0
            b = int(color_hex[4:6], 16) / 255.0
            color_tuple = (r, g, b)
        except (ValueError, IndexError):
            color_tuple = (0, 0, 0)

        params = {
            "output_dir": output_path,
            "template_path": self.template_path,
            "names": self.names_list[:],
            "font": safe_font,
            "font_size": font_size_pts,
            "color": color_tuple,
            "position": (actual_x, actual_y),
            "page_size": self.page_size_pts,
            "name_format": self.config.name_format,
            "cancelled": cancelled_event,
        }

        # Start generation thread
        threading.Thread(target=self.worker_generate, args=(params,), daemon=True).start()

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
            self.ui_controls["generate"].configure(text="🎓 GENERATE ALL CERTIFICATES")
            self.set_controls_enabled(True)

        cancel_btn = Button(self.progress_window, text="Cancel", command=cancel_generation)
        cancel_btn.pack(pady=10)

        # Handle window close
        self.progress_window.protocol("WM_DELETE_WINDOW", cancel_generation)

        return self.progress_window, self.generation_cancelled

    def worker_generate(self, params: Dict[str, Any]) -> None:
        """Generate certificates in a separate thread."""
        try:
            output_dir = params["output_dir"]
            template_path = params["template_path"]
            names = params["names"]
            font = params["font"]
            font_size = params["font_size"]
            color = params["color"]
            position = params["position"]
            page_size = params["page_size"]
            cancelled = params["cancelled"]

            # Start progress tracking
            self.progress_q.put(("start", len(names)))

            successful_count = 0
            failed_names = []

            # Generate certificates
            for idx, raw_name in enumerate(names, start=1):
                # Check for cancellation
                if cancelled.is_set():
                    self.progress_q.put(("cancelled",))
                    return

                # Apply current name formatting
                formatted_name = self.name_service.format_name(raw_name, params["name_format"])
                self.progress_q.put(("step", idx, formatted_name))

                try:
                    # Create unique filename using the formatted name
                    safe_filename = self.name_service.sanitize_filename(formatted_name)
                    output_path = output_dir / f"{safe_filename}.pdf"

                    # Handle duplicate filenames
                    counter = 1
                    original_path = output_path
                    while output_path.exists():
                        base_name = original_path.stem
                        output_path = output_dir / f"{base_name}_{counter}.pdf"
                        counter += 1

                    # Generate certificate with formatted name
                    self.pdf_service.generate_certificate(
                        template_path=template_path,
                        name=formatted_name,
                        output_path=output_path,
                        font=font,
                        font_size=font_size,
                        color=color,
                        position=position,
                        page_size=page_size
                    )

                    successful_count += 1

                except Exception as e:
                    logger.error(f"Failed to generate certificate for {formatted_name}: {e}")
                    failed_names.append(f"{formatted_name}: {str(e)}")
                    continue

            # Report results
            if failed_names:
                self.progress_q.put(("partial_done", str(output_dir), successful_count, failed_names))
            else:
                self.progress_q.put(("done", str(output_dir), successful_count))

        except Exception as e:
            logger.error(f"Generation failed: {e}")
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
            except Exception:
                pass
            self.progress_window = None

        self.current_name_var.set("Ready")
        self.ui_controls["generate"].configure(text="🎓 GENERATE ALL CERTIFICATES")
        self.set_controls_enabled(True)

    # Dialogs
    def show_about(self) -> None:
        """Show about dialog."""
        about_text = """Enhanced Certificate Generator v3.0

A powerful tool for generating personalized certificates from PDF templates.

New Features:
• ALL CAPS name formatting option
• Improved architecture with service classes
• Better error handling and logging
• Modern Python features (dataclasses, pathlib, enums)
• Enhanced resource management

Features:
• Vector-quality PDF output
• Drag-and-drop text positioning
• Multiple font options and name formats
• Batch processing with progress tracking
• Recent files support
• Configuration management
• Font compatibility testing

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
Scroll    Navigate canvas

Name Formats:
• Original - Keep names as entered
• Title Case - Capitalize Each Word
• UPPER CASE - Convert to uppercase
• ALL CAPS - Convert to ALL CAPS (same as UPPER CASE)"""

        messagebox.showinfo("Keyboard Shortcuts", shortcuts_text)

    def on_closing(self) -> None:
        """Handle application closing."""
        try:
            # Save window geometry and settings
            self.config.window_geometry = self.root.geometry()
            self.config.show_guidelines = self.show_guidelines_var.get()

            # Auto-save configuration
            if self.config.auto_save_config:
                self.config_service.save()

            # Clean up resources
            self.pdf_service.cleanup_temp_files()

            # Cancel any ongoing generation
            if hasattr(self, 'generation_cancelled'):
                self.generation_cancelled.set()

        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
        finally:
            self.root.destroy()

    def run(self) -> None:
        """Start the application main loop."""
        logger.info("Starting Certificate Generator v3.0")
        self.root.mainloop()


def main():
    """Main entry point for the application."""
    try:
        app = CertificateGeneratorUI()
        app.run()
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        messagebox.showerror("Startup Error", f"Failed to start application: {e}")


if __name__ == "__main__":
    main()
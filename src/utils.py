import io
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt
from PIL import Image

def pil_image_to_qpixmap(pil_image):
    """Convert a PIL Image to a QPixmap."""
    if pil_image.mode == "RGB":
        r, g, b = pil_image.split()
        pil_image = Image.merge("RGB", (b, g, r))
    elif pil_image.mode == "RGBA":
        r, g, b, a = pil_image.split()
        pil_image = Image.merge("RGBA", (b, g, r, a))
    elif pil_image.mode == "L":
        pil_image = pil_image.convert("RGBA")
    
    image = QImage(pil_image.tobytes("raw", "RGBA"), pil_image.size[0], pil_image.size[1], QImage.Format.Format_RGBA8888)
    pixmap = QPixmap.fromImage(image)
    return pixmap

def scale_qpixmap(pixmap, width, height):
    """Scale a QPixmap to the specified width and height while maintaining aspect ratio."""
    return pixmap.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

def create_placeholder_thumbnail(width=100, height=150, color=(200, 200, 200)):
    """Create a simple placeholder image."""
    return Image.new('RGB', (width, height), color=color)

# def scale_qpixmap(pixmap, width, height):
#     """Scale a QPixmap to the specified width and height while maintaining aspect ratio."""
#     return pixmap.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

def format_table_text(table):
    """Format a table (list of lists) as a string."""
    return '\n'.join(['\t'.join([str(cell) if cell is not None else '' for cell in row]) for row in table])

def get_file_extension(file_path):
    """Get the file extension from a file path."""
    return file_path.split('.')[-1].lower()

def is_pdf_file(file_path):
    """Check if a file is a PDF based on its extension."""
    return get_file_extension(file_path) == 'pdf'

def create_cache_file_name(file_path):
    """Create a cache file name for a given file path."""
    return f"{file_path}.cache"

def clamp(value, min_value, max_value):
    """Clamp a value between a minimum and maximum."""
    return max(min(value, max_value), min_value)

def format_file_size(size_in_bytes):
    """Format file size in bytes to human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_in_bytes < 1024.0:
            return f"{size_in_bytes:.1f} {unit}"
        size_in_bytes /= 1024.0
    return f"{size_in_bytes:.1f} PB"

def truncate_text(text, max_length=50):
    """Truncate text to a maximum length, adding ellipsis if truncated."""
    return text[:max_length] + '...' if len(text) > max_length else text

# def create_placeholder_thumbnail(width=100, height=150, color=(200, 200, 200)):
#     return Image.new('RGB', (width, height), color=color)
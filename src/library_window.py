from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFileDialog,
                             QLabel, QPushButton, QScrollArea, QGridLayout, QPushButton, QLabel)
from PyQt6.QtGui import QIcon, QPixmap, QFont
from PyQt6.QtCore import Qt, pyqtSignal
from PIL import Image, ImageDraw
from utils import pil_image_to_qpixmap, scale_qpixmap, format_file_size, truncate_text
import os
from datetime import datetime

import logging

logger = logging.getLogger(__name__)

class BookWidget(QWidget):
    clicked = pyqtSignal(str)

    def __init__(self, title, cover_image, pages, isbn, last_accessed, file_path):
        super().__init__()
        layout = QVBoxLayout()

        cover_label = QLabel()
        pixmap = pil_image_to_qpixmap(cover_image)
        scaled_pixmap = scale_qpixmap(pixmap, 120, 160)
        cover_label.setPixmap(scaled_pixmap)
        layout.addWidget(cover_label)

        title_label = QLabel(truncate_text(title, 20))
        title_label.setWordWrap(True)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        isbn_label = QLabel(f"ISBN: {isbn}")
        isbn_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(isbn_label)

        info_label = QLabel(f"Pages: {pages}\nLast accessed: {last_accessed}")
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info_label)

        self.setLayout(layout)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.file_path = file_path

    def mousePressEvent(self, event):
        self.clicked.emit(self.file_path)

class LibraryWindow(QMainWindow):
    book_selected = pyqtSignal(str)

    def __init__(self, pdf_handler):
        super().__init__()
        self.pdf_handler = pdf_handler
        self.pdf_directory = os.path.join(os.path.dirname(__file__), "pdf")
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle('PDF Library')
        self.setGeometry(100, 100, 800, 600)

        self.create_menu_bar()

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        main_layout.addWidget(scroll_area)

        scroll_content = QWidget()
        self.grid_layout = QGridLayout(scroll_content)
        scroll_area.setWidget(scroll_content)

        self.load_books()
        
    def get_books_from_directory(self):
        books = []
        logger.debug(f"Scanning PDF directory: {self.pdf_directory}")
        for filename in os.listdir(self.pdf_directory):
            if filename.lower().endswith('.pdf'):
                file_path = os.path.join(self.pdf_directory, filename)
                book_info = self.pdf_handler.get_book_info(file_path)
                if book_info:
                    cover_image = self.pdf_handler.get_cover_thumbnail(file_path)
                    last_accessed = datetime.fromtimestamp(os.path.getatime(file_path)).strftime('%Y-%m-%d %H:%M:%S')
                    books.append({
                        'title': book_info['title'],
                        'cover_image': cover_image,
                        'pages': book_info['pages'],
                        'last_accessed': last_accessed,
                        'file_path': file_path
                    })
        logger.debug(f"Found {len(books)} books in the directory")
        return books

    def create_menu_bar(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu('File')
        file_menu.addAction('Add Book', self.add_book)
        file_menu.addAction('Remove Book', self.remove_book)

        view_menu = menubar.addMenu('View')
        view_menu.addAction('Refresh', self.refresh_library)

        settings_menu = menubar.addMenu('Settings')
        settings_menu.addAction('Library Directory', self.change_library_directory)

    def add_book(self):
        file_name, _ = QFileDialog.getOpenFileName(self, 'Open PDF', '', 'PDF Files (*.pdf)')
        if file_name:
            self.pdf_handler.add_book_to_library(file_name)
            self.refresh_library()

    def remove_book(self):
        # Implement book removal logic
        pass

    def refresh_library(self):
        self.load_books()

    def change_library_directory(self):
        # Implement changing library directory logic
        pass

    def get_books_from_directory(self):
        books = []
        # Define the PDF directory relative to the script's location
        pdf_directory = os.path.join(os.path.dirname(__file__), 'pdf')
        
        # Ensure the directory exists
        if not os.path.exists(pdf_directory):
            os.makedirs(pdf_directory)
        
        # Iterate over the files in the directory
        for filename in os.listdir(pdf_directory):
            if filename.lower().endswith('.pdf'):
                file_path = os.path.join(pdf_directory, filename)
                book_info = self.pdf_handler.get_book_info(file_path)
                if book_info:
                    cover_image = self.pdf_handler.get_cover_thumbnail(file_path)
                    last_accessed = datetime.fromtimestamp(os.path.getatime(file_path)).strftime('%Y-%m-%d %H:%M:%S')
                    books.append({
                        'title': book_info['title'],
                        'cover_image': cover_image,
                        'pages': book_info['pages'],
                        'last_accessed': last_accessed,
                        'file_path': file_path
                    })
        return books
    
    def load_books(self):
        books = self.get_books_from_directory()

        # Add button for new PDF
        add_button_widget = self.create_add_pdf_button()
        self.grid_layout.addWidget(add_button_widget, 0, 0)

        # Add existing books
        for i, book in enumerate(books):
            book_widget = BookWidget(
                title=book['title'],
                cover_image=book['cover_image'],
                pages=book['pages'],
                isbn=book.get('isbn', 'Unknown ISBN'),
                last_accessed=book['last_accessed'],
                file_path=book['file_path']
            )
            book_widget.clicked.connect(self.on_book_selected)
            row = (i + 1) // 4  # Adjust for the add button
            col = (i + 1) % 4
            self.grid_layout.addWidget(book_widget, row, col)

    def create_add_pdf_button(self):
        button_widget = QWidget()
        button_layout = QVBoxLayout(button_widget)

        # Create a placeholder image with a plus icon
        placeholder = self.create_placeholder_with_icon(120, 160)

        button_label = QLabel()
        button_label.setPixmap(placeholder)
        button_layout.addWidget(button_label)

        add_button = QPushButton("Add PDF")
        add_button.clicked.connect(self.add_new_pdf)
        add_button.setStyleSheet("background-color: #FFFFFF; color: #777777; border-radius: 15px;")
        button_layout.addWidget(add_button, alignment=Qt.AlignmentFlag.AlignCenter)

        return button_widget

    def create_placeholder_with_icon(self, width, height):
        # Create a grey rectangle
        image = Image.new('RGB', (width, height), color=(200, 200, 200))
        draw = ImageDraw.Draw(image)

        # Draw a circle with a plus icon
        circle_radius = 20
        circle_center = (width // 2, height // 2)
        draw.ellipse((circle_center[0] - circle_radius, circle_center[1] - circle_radius,
                   circle_center[0] + circle_radius, circle_center[1] + circle_radius), fill=(255, 255, 255))

        # Draw the plus icon
        plus_size = 10
        draw.line((circle_center[0] - plus_size, circle_center[1],
                   circle_center[0] + plus_size, circle_center[1]), fill=(200, 200, 200), width=2)
        draw.line((circle_center[0], circle_center[1] - plus_size,
                   circle_center[0], circle_center[1] + plus_size), fill=(200, 200, 200), width=2)

        return pil_image_to_qpixmap(image)

    def add_new_pdf(self):
        file_name, _ = QFileDialog.getOpenFileName(self, 'Open PDF', '', 'PDF Files (*.pdf)')
        if file_name:
            self.book_selected.emit(file_name)
            self.close()

    def on_book_selected(self, file_path):
        self.book_selected.emit(file_path)
        
    def create_add_pdf_button(self):
        button_widget = QWidget()
        button_layout = QVBoxLayout(button_widget)

        # Create a larger placeholder image with a plus icon
        placeholder = self.create_placeholder_with_icon(180, 240)  # Increased size

        button_label = QLabel()
        button_label.setPixmap(placeholder)
        button_layout.addWidget(button_label)

        add_button = QPushButton("Add PDF")
        add_button.clicked.connect(self.add_new_pdf)
        add_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 15px 32px;
                text-align: center;
                text-decoration: none;
                font-size: 16px;
                margin: 4px 2px;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        add_button.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        button_layout.addWidget(add_button, alignment=Qt.AlignmentFlag.AlignCenter)

        return button_widget
    
    
    def create_placeholder_with_icon(self, width, height):
        # Create a light grey rectangle
        image = Image.new('RGB', (width, height), color=(230, 230, 230))
        draw = ImageDraw.Draw(image)

        # Draw a circle with a plus icon
        circle_radius = 40  # Increased size
        circle_center = (width // 2, height // 2)
        draw.ellipse((circle_center[0] - circle_radius, circle_center[1] - circle_radius,
                      circle_center[0] + circle_radius, circle_center[1] + circle_radius), fill=(255, 255, 255))

        # Draw the plus icon
        plus_size = 25  # Increased size
        plus_width = 5  # Increased width
        draw.line((circle_center[0] - plus_size, circle_center[1],
                   circle_center[0] + plus_size, circle_center[1]), fill=(100, 100, 100), width=plus_width)
        draw.line((circle_center[0], circle_center[1] - plus_size,
                   circle_center[0], circle_center[1] + plus_size), fill=(100, 100, 100), width=plus_width)

        return pil_image_to_qpixmap(image)

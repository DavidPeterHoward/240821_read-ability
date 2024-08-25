import os
import json
import fitz
import pdfplumber
from PIL import Image
import io
import logging
from models import PDFPage, PDFContent, Book
from utils import create_placeholder_thumbnail, create_cache_file_name, is_pdf_file

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class PDFHandler:
    def __init__(self):
        self.current_book = None
        self.thumbnail_cache_dir = os.path.join(os.path.dirname(__file__), "pdf", ".pdf_reader_thumbnails")
        self.library_file = os.path.join(os.path.dirname(__file__), "pdf", ".pdf_reader_library.json")
        if not os.path.exists(self.thumbnail_cache_dir):
            os.makedirs(self.thumbnail_cache_dir)
        logger.info(f"Thumbnail cache directory: {self.thumbnail_cache_dir}")
        logger.info(f"Library file: {self.library_file}")

    def load_library(self):
        if os.path.exists(self.library_file):
            with open(self.library_file, 'r') as f:
                return json.load(f)
        return []

    def save_library(self):
        with open(self.library_file, 'w') as f:
            json.dump(self.library, f)

    def load_thumbnails(self, file_name):
        if not file_name or not os.path.exists(file_name):
            logger.warning(f"PDF file not found: {file_name}")
            return

        try:
            doc = fitz.open(file_name)
            for i, page in enumerate(self.current_book.content.pages):
                if i < len(doc):
                    thumb_path = os.path.join(self.thumbnail_cache_dir, f"{os.path.basename(file_name)}_page_{i}.png")
                    logger.debug(f"Generating thumbnail for page {i}: {thumb_path}")
                    if not os.path.exists(thumb_path):
                        pix = doc[i].get_pixmap(matrix=fitz.Matrix(2, 2))
                        pix.save(thumb_path)
                    page.thumbnail = thumb_path
                    logger.debug(f"Thumbnail saved: {thumb_path}")
                else:
                    logger.warning(f"Page {i} not found in the PDF. Using placeholder.")
                    page.thumbnail = None
            doc.close()
        except Exception as e:
            logger.error(f"Error loading thumbnails: {str(e)}", exc_info=True)
            for page in self.current_book.content.pages:
                page.thumbnail = None
                
    def get_cover_thumbnail(self, file_path):
        thumb_path = os.path.join(self.thumbnail_cache_dir, f"{os.path.basename(file_path)}_cover.png")
        logger.debug(f"Getting cover thumbnail: {thumb_path}")
        if os.path.exists(thumb_path):
            logger.debug(f"Loading existing cover thumbnail: {thumb_path}")
            return Image.open(thumb_path)

        try:
            doc = fitz.open(file_path)
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(2, 2))
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img.save(thumb_path)
            doc.close()
            logger.debug(f"Created new cover thumbnail: {thumb_path}")
            return img
        except Exception as e:
            logger.error(f"Error loading cover thumbnail: {str(e)}", exc_info=True)
            return create_placeholder_thumbnail()
        
    def load_library(self):
        if os.path.exists(self.library_file):
            with open(self.library_file, 'r') as f:
                return json.load(f)
        return []

    def save_library(self):
        with open(self.library_file, 'w') as f:
            json.dump(self.library, f)

    def add_book_to_library(self, file_path):
        book_info = self.get_book_info(file_path)
        if book_info:
            self.library.append(book_info)
            self.save_library()

    def get_books_from_library(self):
        return self.library
    
    def load_pdf(self, file_path):
        if not is_pdf_file(file_path):
            raise ValueError("The provided file is not a PDF.")

        self.current_book = Book(file_path)
        cache_file = create_cache_file_name(file_path)

        if os.path.exists(cache_file):
            self.load_from_cache(cache_file)
        else:
            self.scan_pdf(file_path)

        self.current_book.extract_toc()
        self.load_thumbnails(file_path)

        return self.current_book

    def get_book_info(self, file_path):
        try:
            doc = fitz.open(file_path)
            metadata = doc.metadata
            title = metadata.get('title', os.path.basename(file_path))
            author = metadata.get('author', 'Unknown Author')
            isbn = metadata.get('isbn', 'Unknown ISBN')  # Extract ISBN if available
            pages = doc.page_count
            return {
                'title': title,
                'author': author,
                'isbn': isbn,
                'pages': pages,
                'file_path': file_path
            }
        except Exception as e:
            print(f"Error getting book info: {e}")
            return None
        
    def load_from_cache(self, cache_file):
        with open(cache_file, 'r') as f:
            cached_data = json.load(f)
        
        self.current_book.content = PDFContent()
        for page_data in cached_data['pages']:
            page = PDFPage(page_data['text'], page_data['tables'], None)
            self.current_book.content.add_page(page)

    def scan_pdf(self, file_name):
        self.current_book.content = PDFContent()
        
        with pdfplumber.open(file_name) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                tables = page.extract_tables()
                self.current_book.content.add_page(PDFPage(text, tables, None))

        self.save_cache(file_name)

    def save_cache(self, file_name):
        cache_data = {'pages': [{'text': page.text, 'tables': page.tables} for page in self.current_book.content.pages]}
        with open(create_cache_file_name(file_name), 'w') as f:
            json.dump(cache_data, f)

    def get_page_count(self):
        return len(self.current_book.content) if self.current_book else 0

    def get_page(self, index):
        return self.current_book.content[index] if self.current_book else None

    def get_toc(self):
        return self.current_book.toc if self.current_book else []

    def close_current_book(self):
        self.current_book = None

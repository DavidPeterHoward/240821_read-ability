from PIL import Image
import pymupdf

class PDFPage:
    def __init__(self, text, tables, thumbnail):
        self.text = text
        self.tables = tables
        self.thumbnail = thumbnail
        self.text_edit = None  # This will be set by the UI

class PDFContent:
    def __init__(self):
        self.pages = []

    def add_page(self, page):
        self.pages.append(page)

    def __len__(self):
        return len(self.pages)

    def __getitem__(self, index):
        return self.pages[index]

class Book:
    def __init__(self, path):
        self.path = path
        self.content = None
        self.toc = []

    def extract_toc(self):
        try:
            pdf_document = pymupdf.open(self.path)
            self.toc = pdf_document.get_toc()
            pdf_document.close()
        except Exception as e:
            print(f"Error extracting table of contents: {str(e)}")
            self.toc = []

class Library:
    def __init__(self):
        self.books = []
        self.definitions = {}

    def add_book(self, path):
        if path not in [book.path for book in self.books]:
            self.books.append(Book(path))

    def remove_book(self, path):
        self.books = [book for book in self.books if book.path != path]

    def get_book(self, path):
        return next((book for book in self.books if book.path == path), None)

    def add_definition(self, word, definition, book_path, page):
        if word not in self.definitions:
            self.definitions[word] = []
        self.definitions[word].append({
            "definition": definition,
            "book": book_path,
            "page": page
        })

    def get_definitions(self, word):
        return self.definitions.get(word, [])
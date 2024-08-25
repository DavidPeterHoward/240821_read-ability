import sys
import os
import json
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTextEdit, QVBoxLayout, QHBoxLayout, 
                             QWidget, QPushButton, QFileDialog, QLabel, QScrollArea, QSplitter, 
                             QMenu, QDialog, QProgressDialog, QFontDialog, QColorDialog, QInputDialog,
                             QListWidget, QMessageBox, QProgressBar, QToolTip, QDockWidget, QStackedWidget)
from PyQt6.QtGui import QFont, QColor, QPixmap, QTextCharFormat, QAction, QPainter, QPainterPath
from PyQt6.QtCore import Qt, QSize, QThread, pyqtSignal, QRectF, QPointF, QPoint, QTimer
import fitz
import pdfplumber
from PIL import Image
import io
from langchain_community.llms import Ollama
from langchain.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
import nltk
from nltk.corpus import wordnet

nltk.download('wordnet')

class PDFPage:
    def __init__(self, text, tables, thumbnail):
        self.text = text
        self.tables = tables
        self.thumbnail = thumbnail
        self.text_edit = None  

class PDFContent:
    def __init__(self):
        self.pages = []

    def add_page(self, page):
        self.pages.append(page)

class Library:
    def __init__(self):
        self.books = []
        self.definitions = {}

    def add_book(self, path):
        if path not in self.books:
            self.books.append(path)

    def remove_book(self, path):
        if path in self.books:
            self.books.remove(path)

    def add_definition(self, word, definition, book, page):
        if word not in self.definitions:
            self.definitions[word] = []
        self.definitions[word].append({"definition": definition, "book": book, "page": page})

class LangchainHandler:
    def __init__(self):
        self.llm = Ollama(model="llama3.1:8b-instruct-q4_0")
        self.define_prompt = PromptTemplate(
            input_variables=["word"],
            template="Define the word '{word}'. Provide its definition, usage, synonyms, antonyms, and pronunciation guide (in the format 'word: pro-nun-ci-a-tion')."
        )
        self.define_chain = self.define_prompt | self.llm | RunnablePassthrough()

    def get_definition(self, word):
        return self.define_chain.invoke({"word": word})

class DefinitionWorker(QThread):
    finished = pyqtSignal(str, str)

    def __init__(self, langchain_handler, word):
        super().__init__()
        self.langchain_handler = langchain_handler
        self.word = word

    def run(self):
        definition = self.langchain_handler.get_definition(self.word)
        self.finished.emit(self.word, definition)

class PDFReaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.pdf_content = PDFContent()
        self.library = Library()
        self.current_book = None
        self.langchain_handler = LangchainHandler()
        self.prompts = []
        self.load_library()
        self.load_prompts()
        self.toc_font_size = 12 
        self.toc = [] 
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Enhanced PDF Reader')
        self.setGeometry(100, 100, 1200, 800)

        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)

        self.thumbnail_scroll = self.create_scroll_area()
        self.content_scroll = self.create_scroll_area()
        self.toc_widget = self.create_toc_widget()

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.thumbnail_scroll)
        self.splitter.addWidget(self.content_scroll)
        self.splitter.addWidget(self.toc_widget)

        self.main_layout.addWidget(self.splitter)

        self.create_menu_bar()

    def create_scroll_area(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        scroll.setWidget(widget)
        return scroll
    
    def toggle_thumbnail_view(self):
        if self.thumbnail_scroll.isVisible():
            self.thumbnail_scroll.hide()
            self.thumbnail_action.setText('Show Thumbnails')
        else:
            self.thumbnail_scroll.show()
            self.thumbnail_action.setText('Hide Thumbnails')

    def toggle_thumbnail_view(self):
        self.thumbnail_scroll.setVisible(self.thumbnail_action.isChecked())

    def toggle_toc_view(self):
        self.toc_widget.setVisible(self.toc_action.isChecked())

    def change_layout(self):
        layout_dialog = QDialog(self)
        layout_dialog.setWindowTitle("Change Layout")
        layout = QVBoxLayout(layout_dialog)

        layout_options = ["Thumbnails | Content | ToC", "ToC | Content | Thumbnails", "Content | ToC | Thumbnails"]
        layout_list = QListWidget()
        layout_list.addItems(layout_options)
        layout.addWidget(layout_list)

        apply_button = QPushButton("Apply")
        apply_button.clicked.connect(lambda: self.apply_layout(layout_options[layout_list.currentRow()]))
        layout.addWidget(apply_button)

        layout_dialog.exec()

    def apply_layout(self, layout_option):
        self.splitter.clear()
        if layout_option == "Thumbnails | Content | ToC":
            self.splitter.addWidget(self.thumbnail_scroll)
            self.splitter.addWidget(self.content_scroll)
            self.splitter.addWidget(self.toc_widget)
        elif layout_option == "ToC | Content | Thumbnails":
            self.splitter.addWidget(self.toc_widget)
            self.splitter.addWidget(self.content_scroll)
            self.splitter.addWidget(self.thumbnail_scroll)
        elif layout_option == "Content | ToC | Thumbnails":
            self.splitter.addWidget(self.content_scroll)
            self.splitter.addWidget(self.toc_widget)
            self.splitter.addWidget(self.thumbnail_scroll)

    def load_thumbnails(self, file_name):
        if not file_name or not os.path.exists(file_name):
            print(f"Warning: PDF file not found: {file_name}")
            return

        try:
            doc = fitz.open(file_name)
            max_width = 0
            for i, page in enumerate(self.pdf_content.pages):
                if i < len(doc):
                    thumb = doc[i].get_pixmap(matrix=fitz.Matrix(2, 2)) 
                    thumbnail = Image.frombytes("RGB", [thumb.width, thumb.height], thumb.samples)
                    page.thumbnail = thumbnail
                    max_width = max(max_width, thumb.width)
                else:
                    print(f"Warning: Page {i} not found in the PDF. Using placeholder.")
                    page.thumbnail = self.create_placeholder_thumbnail()
            doc.close()

            for page in self.pdf_content.pages:
                if page.thumbnail.width != max_width:
                    aspect_ratio = page.thumbnail.height / page.thumbnail.width
                    new_height = int(max_width * aspect_ratio)
                    page.thumbnail = page.thumbnail.resize((max_width, new_height), Image.LANCZOS)

        except Exception as e:
            print(f"Error loading thumbnails: {str(e)}")
            for page in self.pdf_content.pages:
                page.thumbnail = self.create_placeholder_thumbnail()

    def show_image_modal(self, index):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Page {index + 1}")
        layout = QVBoxLayout(dialog)
        
        image_label = QLabel()
        pixmap = self.pil_image_to_qpixmap(self.pdf_content.pages[index].thumbnail)
        image_label.setPixmap(pixmap.scaled(QSize(800, 1000), Qt.AspectRatioMode.KeepAspectRatio))
        layout.addWidget(image_label)
        
        def navigate(delta):
            nonlocal index
            index = (index + delta) % len(self.pdf_content.pages)
            pixmap = self.pil_image_to_qpixmap(self.pdf_content.pages[index].thumbnail)
            image_label.setPixmap(pixmap.scaled(QSize(800, 1000), Qt.AspectRatioMode.KeepAspectRatio))
            dialog.setWindowTitle(f"Page {index + 1}")
        
        dialog.keyPressEvent = lambda event: navigate(1 if event.key() == Qt.Key.Key_Right else -1 if event.key() == Qt.Key.Key_Left else None)
        
        dialog.exec()

    def create_toc_widget(self):
        toc_widget = QWidget()
        layout = QVBoxLayout(toc_widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        if not self.toc:
            label = QLabel("No PDF loaded or no Table of Contents available.")
            layout.addWidget(label)
        else:
            for item in self.toc:
                level, title, page = item
                button = QPushButton(f"{'  ' * (level-1)}{title} (Page {page})")
                button.setStyleSheet(f"text-align: left; font-size: {self.toc_font_size}px;")
                button.clicked.connect(lambda _, p=page: self.go_to_page(p))
                layout.addWidget(button)
        return toc_widget

    def go_to_page(self, page):
        total_height = self.content_scroll.widget().height()
        page_height = total_height / len(self.pdf_content.pages)
        scroll_position = (page - 1) * page_height
        self.content_scroll.verticalScrollBar().setValue(int(scroll_position))

    def change_toc_font_size(self):
        size, ok = QInputDialog.getInt(self, "ToC Font Size", "Enter font size for Table of Contents:", self.toc_font_size, 8, 24)
        if ok:
            self.toc_font_size = size
            self.update_toc_font_size()

    def update_toc_font_size(self):
        for button in self.toc_widget.findChildren(QPushButton):
            button.setStyleSheet(f"text-align: left; font-size: {self.toc_font_size}px;")

    def create_menu_bar(self):
        menubar = self.menuBar()
        self.add_file_menu(menubar)
        self.add_view_menu(menubar)
        self.add_library_menu(menubar)
        self.add_definitions_menu(menubar)
        self.add_prompts_menu(menubar)
        self.add_settings_menu(menubar)
        
    def add_file_menu(self, menubar):
        file_menu = menubar.addMenu('File')
        self.add_menu_action(file_menu, 'Open PDF', self.open_pdf)
        self.add_menu_action(file_menu, 'Rescan Current PDF', self.rescan_pdf)

    def add_view_menu(self, menubar):
        view_menu = menubar.addMenu('View')
        self.thumbnail_action = QAction('Show Thumbnails', self, checkable=True)
        self.thumbnail_action.setChecked(True)
        self.thumbnail_action.triggered.connect(self.toggle_thumbnail_view)
        view_menu.addAction(self.thumbnail_action)

        self.tooltip_action = QAction('Show Definition Tooltips', self, checkable=True)
        self.tooltip_action.setChecked(True)
        self.tooltip_action.triggered.connect(self.show_definition_tooltip)
        view_menu.addAction(self.tooltip_action)

        self.toc_action = QAction('Show ToC', self, checkable=True)
        self.toc_action.setChecked(True)
        self.toc_action.triggered.connect(self.toggle_toc_view)
        view_menu.addAction(self.toc_action)

        self.layout_action = QAction('Change Layout', self)
        self.layout_action.triggered.connect(self.change_layout)
        view_menu.addAction(self.layout_action)
        
    def add_library_menu(self, menubar):
        library_menu = menubar.addMenu('Library')
        self.add_menu_action(library_menu, 'View Library', self.view_library)

    def add_definitions_menu(self, menubar):
        definitions_menu = menubar.addMenu('Definitions')
        self.add_menu_action(definitions_menu, 'View Definitions', self.view_definitions)

    def add_prompts_menu(self, menubar):
        prompts_menu = menubar.addMenu('Prompts')
        self.add_menu_action(prompts_menu, 'Manage Prompts', self.manage_prompts)

    def add_settings_menu(self, menubar):
        settings_menu = menubar.addMenu('Settings')
        self.add_menu_action(settings_menu, 'Open Settings', self.open_settings_menu)
        self.add_menu_action(settings_menu, 'Change Font', self.change_global_font)
        self.add_menu_action(settings_menu, 'Change Font Size', self.change_global_font_size)
        self.add_menu_action(settings_menu, 'Change Text Color', self.change_global_text_color)
        self.add_menu_action(settings_menu, 'Change Background Color', self.change_global_background_color)
        self.add_menu_action(settings_menu, 'Change Line Width', self.change_global_line_width)
        self.add_menu_action(settings_menu, 'Change ToC Font Size', self.change_toc_font_size)

    def add_menu_action(self, menu, label, slot):
        action = QAction(label, self)
        action.triggered.connect(slot)
        menu.addAction(action)

    def load_library(self):
        if os.path.exists('library.json'):
            with open('library.json', 'r') as f:
                data = json.load(f)
                self.library.books = data.get('books', [])
                self.library.definitions = data.get('definitions', {})

    def save_library(self):
        with open('library.json', 'w') as f:
            json.dump({
                'books': self.library.books,
                'definitions': self.library.definitions
            }, f)

    def load_prompts(self):
        if os.path.exists('prompts.json'):
            with open('prompts.json', 'r') as f:
                self.prompts = json.load(f)
        else:
            self.prompts = []

    def save_prompts(self):
        with open('prompts.json', 'w') as f:
            json.dump(self.prompts, f)

    def view_library(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Library")
        layout = QVBoxLayout(dialog)

        list_widget = QListWidget()
        for book in self.library.books:
            list_widget.addItem(book)
        layout.addWidget(list_widget)

        open_button = QPushButton("Open Selected")
        open_button.clicked.connect(lambda: self.open_from_library(list_widget.currentItem().text() if list_widget.currentItem() else None))
        layout.addWidget(open_button)

        remove_button = QPushButton("Remove Selected")
        remove_button.clicked.connect(lambda: self.remove_from_library(list_widget.currentItem().text() if list_widget.currentItem() else None))
        layout.addWidget(remove_button)

        dialog.exec()

    def open_from_library(self, path):
        if path:
            self.load_pdf(path)

    def remove_from_library(self, path):
        if path:
            self.library.remove_book(path)
            self.save_library()
            self.view_library()

    def view_definitions(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Definitions")
        layout = QVBoxLayout(dialog)

        for word, definitions in self.library.definitions.items():
            for def_info in definitions:
                label = QLabel(f"<b>{word}</b>: {def_info['definition']} (Book: {def_info['book']}, Page: {def_info['page']})")
                label.setWordWrap(True)
                layout.addWidget(label)

        dialog.exec()

    def load_pdf(self, file_name):
        cache_file = f"{file_name}.cache"
        if os.path.exists(cache_file):
            self.load_from_cache(cache_file)
        else:
            self.scan_pdf(file_name)
        
        self.display_content()
        self.library.add_book(file_name)
        self.current_book = file_name
        self.save_library()
        
        self.toc = self.extract_table_of_contents(file_name)
        self.update_toc_widget()
        self.display_content()
        
    def update_toc_widget(self):
        self.splitter.replaceWidget(2, QWidget())
        self.toc_widget = self.create_toc_widget()
        self.splitter.insertWidget(2, self.toc_widget)
        
    def extract_table_of_contents(self, file_name):
        try:
            doc = fitz.open(file_name)
            toc = doc.get_toc()
            doc.close()
            return toc
        except Exception as e:
            print(f"Error extracting table of contents: {str(e)}")
            return []
        
    def display_toc(self):
        toc_widget = self.create_toc_widget()
        toc_dock = QDockWidget("Table of Contents", self)
        toc_dock.setWidget(toc_widget)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, toc_dock)

    def load_from_cache(self, cache_file):
        with open(cache_file, 'r') as f:
            cached_data = json.load(f)
        self.pdf_content = PDFContent()
        for page in cached_data['pages']:
            self.pdf_content.add_page(PDFPage(page['text'], page['tables'], None))
        
        self.current_book = cache_file.rsplit('.cache', 1)[0]
        self.load_thumbnails(self.current_book)

    def load_thumbnails(self, file_name):
        if not file_name or not os.path.exists(file_name):
            print(f"Warning: PDF file not found: {file_name}")
            return

        try:
            doc = fitz.open(file_name)
            for i, page in enumerate(self.pdf_content.pages):
                if i < len(doc):
                    thumb = doc[i].get_pixmap(matrix=fitz.Matrix(0.5, 0.5))
                    thumbnail = Image.frombytes("RGB", [thumb.width, thumb.height], thumb.samples)
                    page.thumbnail = thumbnail
                else:
                    print(f"Warning: Page {i} not found in the PDF. Using placeholder.")
                    page.thumbnail = self.create_placeholder_thumbnail()
            doc.close()
        except Exception as e:
            print(f"Error loading thumbnails: {str(e)}")
            for page in self.pdf_content.pages:
                page.thumbnail = self.create_placeholder_thumbnail()

    def create_placeholder_thumbnail(self):
        img = Image.new('RGB', (100, 150), color = (200, 200, 200))
        return img

    def scan_pdf(self, file_name):
        self.pdf_content = PDFContent()
        doc = fitz.open(file_name)
        
        with pdfplumber.open(file_name) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                tables = page.extract_tables()
                self.pdf_content.add_page(PDFPage(text, tables, None))

        doc.close()

        self.save_cache(file_name)
        self.load_thumbnails(file_name)

    def save_cache(self, file_name):
        cache_data = {'pages': [{'text': page.text, 'tables': page.tables} for page in self.pdf_content.pages]}
        with open(f"{file_name}.cache", 'w') as f:
            json.dump(cache_data, f)

    def rescan_pdf(self):
        if self.current_book:
            self.scan_pdf(self.current_book)
            self.display_content()

    def display_content(self):
        self.clear_layout(self.content_scroll.widget().layout())
        self.clear_layout(self.thumbnail_scroll.widget().layout())

        for i, page in enumerate(self.pdf_content.pages):
            self.add_thumbnail(page, i)
            self.add_page_content(page, i)

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)

    def add_thumbnail(self, page, index):
        if page.thumbnail:
            thumb_label = QLabel()
            thumb_pixmap = self.pil_image_to_qpixmap(page.thumbnail)
            thumb_label.setPixmap(thumb_pixmap.scaled(QSize(180, 240), Qt.AspectRatioMode.KeepAspectRatio))
            thumb_label.mousePressEvent = lambda event, i=index: self.show_image_modal(i)
            self.thumbnail_scroll.widget().layout().addWidget(thumb_label)

    def add_page_content(self, page, index):
        page_widget = QWidget()
        page_layout = QVBoxLayout(page_widget)
        page_layout.setSpacing(0)
        page_layout.setContentsMargins(0, 0, 0, 0)

        page_label = QLabel(f"Page {index+1}")
        page_layout.addWidget(page_label)

        text_edit = QTextEdit()
        text_edit.setPlainText(page.text)
        text_edit.setMinimumHeight(300)
        text_edit.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        text_edit.customContextMenuRequested.connect(self.show_context_menu)
        page_layout.addWidget(text_edit)
        text_edit.selectionChanged.connect(lambda: self.show_definition_tooltip(text_edit))

        page.text_edit = text_edit 

        for table in page.tables:
            table_widget = QTextEdit()
            table_text = '\n'.join(['\t'.join([str(cell) if cell is not None else '' for cell in row]) for row in table])
            table_widget.setPlainText(table_text)
            page_layout.addWidget(table_widget)

        self.content_scroll.widget().layout().addWidget(page_widget)

    def extract_table_of_contents(self, file_name):
        doc = fitz.open(file_name)
        toc = doc.get_toc()
        doc.close()
        return toc

    def create_toc_widget(self):
        toc_widget = QWidget()
        layout = QVBoxLayout(toc_widget)
        
        for item in self.toc:
            level, title, page = item
            button = QPushButton(f"{'  ' * (level-1)}{title}")
            button.clicked.connect(lambda _, p=page: self.go_to_page(p))
            layout.addWidget(button)
        
        return toc_widget

    def go_to_page(self, page):
        self.content_scroll.verticalScrollBar().setValue(page * self.content_scroll.verticalScrollBar().maximum() // len(self.pdf_content.pages))

    def pil_image_to_qpixmap(self, pil_image):
        byte_array = io.BytesIO()
        pil_image.save(byte_array, format='PNG')
        qpixmap = QPixmap()
        qpixmap.loadFromData(byte_array.getvalue())
        return qpixmap

    def show_image_modal(self, index):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Page {index + 1}")
        layout = QVBoxLayout(dialog)
        
        image_label = QLabel()
        pixmap = self.pil_image_to_qpixmap(self.pdf_content.pages[index].thumbnail)
        image_label.setPixmap(pixmap.scaled(QSize(600, 800), Qt.AspectRatioMode.KeepAspectRatio))
        layout.addWidget(image_label)
        
        def navigate(delta):
            nonlocal index
            index = (index + delta) % len(self.pdf_content.pages)
            pixmap = self.pil_image_to_qpixmap(self.pdf_content.pages[index].thumbnail)
            image_label.setPixmap(pixmap.scaled(QSize(600, 800), Qt.AspectRatioMode.KeepAspectRatio))
            dialog.setWindowTitle(f"Page {index + 1}")
        
        dialog.keyPressEvent = lambda event: navigate(1 if event.key() == Qt.Key.Key_Right else -1 if event.key() == Qt.Key.Key_Left else None)
        
        dialog.exec()

    def show_definition_tooltip(self, text_edit):
        cursor = text_edit.textCursor()
        if cursor.hasSelection() and self.tooltip_action.isChecked():
            selected_text = cursor.selectedText()
            rect = text_edit.cursorRect(cursor)
            global_pos = text_edit.mapToGlobal(rect.topLeft())

            synsets = wordnet.synsets(selected_text)
            if synsets:
                python_def = synsets[0].definition()
            else:
                python_def = "No Python dictionary definition found."

            tooltip = QLabel(python_def)
            tooltip.setStyleSheet("""
                background-color: white;
                border: 1px solid black;
                padding: 5px;
            """)
            tooltip.adjustSize()

            tooltip_pos = global_pos - QPoint(tooltip.width() // 2, tooltip.height() + 10)

            tooltip.move(tooltip_pos)
            tooltip.show()


    def show_context_menu(self, position):
        text_edit = self.sender()
        if not isinstance(text_edit, QTextEdit):
            return

        context_menu = QMenu(text_edit)
        define_action = context_menu.addAction("Define Selected Text")
        define_action.triggered.connect(lambda: self.define_text(text_edit))
        
        for prompt in self.prompts:
            action = context_menu.addAction(prompt['title'])
            action.triggered.connect(lambda _, p=prompt: self.run_custom_prompt(text_edit, p))
        
        context_menu.exec(text_edit.mapToGlobal(position))


    def define_text(self, text_edit):
        selected_text = text_edit.textCursor().selectedText()
        if selected_text:
            if selected_text in self.library.definitions:
                self.show_definition_dialog(selected_text, self.library.definitions[selected_text][0]['definition'])
                return

            synsets = wordnet.synsets(selected_text)
            if synsets:
                python_def = synsets[0].definition()
            else:
                python_def = "No Python dictionary definition found."

            self.progress_bar = QProgressBar(self)
            self.statusBar().addPermanentWidget(self.progress_bar)
            self.progress_bar.setRange(0, 0) 

            self.worker = DefinitionWorker(self.langchain_handler, selected_text)
            self.worker.finished.connect(lambda word, def_: self.on_definition_finished(word, def_, python_def))
            self.worker.start()

    def on_definition_finished(self, word, definition, python_def):
        self.statusBar().removeWidget(self.progress_bar)
        page_number = self.get_page_number(self.sender())
        full_definition = f"Python Dictionary: {python_def}\n\nLangchain Definition: {definition}"
        if page_number is not None:
            self.library.add_definition(word, full_definition, self.current_book, page_number)
            self.save_library()
        else:
            print(f"Warning: Couldn't determine page number for definition of '{word}'")
        self.show_definition_dialog(word, full_definition)

    def get_page_number(self, text_edit):
        for i, page in enumerate(self.pdf_content.pages):
            if page.text_edit == text_edit:
                return i + 1
        return None

    def show_definition_dialog(self, word, definition):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Definition: {word}")
        layout = QVBoxLayout(dialog)
        
        text_edit = QTextEdit()
        text_edit.setPlainText(definition)
        text_edit.setReadOnly(True)
        layout.addWidget(text_edit)
        
        dialog.exec()

    def run_custom_prompt(self, text_edit, prompt):
        selected_text = text_edit.textCursor().selectedText()
        if selected_text:
            result = self.langchain_handler.run_prompt(prompt['content'], selected_text)
            QMessageBox.information(self, prompt['title'], result)

    def open_pdf(self):
        file_name, _ = QFileDialog.getOpenFileName(self, 'Open PDF', '', 'PDF Files (*.pdf)')
        if file_name:
            self.load_pdf(file_name)

    def change_global_font(self):
        font, ok = QFontDialog.getFont(self.font(), self)
        if ok:
            self.update_all_text_widgets(font=font)

    def change_global_font_size(self):
        size, ok = QInputDialog.getInt(self, "Font Size", "Enter font size:", self.font().pointSize(), 1, 100)
        if ok:
            font = self.font()
            font.setPointSize(size)
            self.update_all_text_widgets(font=font)

    def change_global_text_color(self):
        color = QColorDialog.getColor(self.palette().text().color(), self)
        if color.isValid():
            self.update_all_text_widgets(text_color=color)

    def change_global_background_color(self):
        color = QColorDialog.getColor(self.palette().base().color(), self)
        if color.isValid():
            self.update_all_text_widgets(bg_color=color)

    def change_global_line_width(self):
        width, ok = QInputDialog.getInt(self, "Line Width", "Enter number of words per line:", 10, 1, 100)
        if ok:
            self.update_all_text_widgets(line_width=width)

    def update_all_text_widgets(self, font=None, text_color=None, bg_color=None, line_width=None):
        for page_widget in self.find_all_page_widgets():
            for text_edit in page_widget.findChildren(QTextEdit):
                if font:
                    text_edit.setFont(font)
                if text_color:
                    text_edit.setTextColor(text_color)
                if bg_color:
                    text_edit.setStyleSheet(f"background-color: {bg_color.name()};")
                if line_width:
                    text_edit.setLineWrapColumnOrWidth(line_width * 10)
                    text_edit.setLineWrapMode(QTextEdit.LineWrapMode.FixedPixelWidth)

    def find_all_page_widgets(self):
        return [self.content_scroll.widget().layout().itemAt(i).widget() 
                for i in range(self.content_scroll.widget().layout().count())]

    def manage_prompts(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Manage Prompts")
        layout = QVBoxLayout(dialog)
        
        prompts_list = QListWidget()
        for prompt in self.prompts:
            prompts_list.addItem(prompt['title'])
        layout.addWidget(prompts_list)
        
        add_button = QPushButton("Add Prompt")
        add_button.clicked.connect(lambda: self.add_prompt(prompts_list))
        layout.addWidget(add_button)
        
        edit_button = QPushButton("Edit Prompt")
        edit_button.clicked.connect(lambda: self.edit_prompt(prompts_list))
        layout.addWidget(edit_button)
        
        dialog.exec()

    def add_prompt(self, list_widget):
        title, ok = QInputDialog.getText(self, "Add Prompt", "Enter prompt title:")
        if ok and title:
            content, ok = QInputDialog.getMultiLineText(self, "Add Prompt", "Enter prompt content:")
            if ok and content:
                self.prompts.append({'title': title, 'content': content})
                list_widget.addItem(title)
                self.save_prompts()

    def edit_prompt(self, list_widget):
        current_item = list_widget.currentItem()
        if current_item:
            index = list_widget.row(current_item)
            title, ok = QInputDialog.getText(self, "Edit Prompt", "Enter new title:", text=self.prompts[index]['title'])
            if ok and title:
                content, ok = QInputDialog.getMultiLineText(self, "Edit Prompt", "Enter new content:", text=self.prompts[index]['content'])
                if ok and content:
                    self.prompts[index] = {'title': title, 'content': content}
                    current_item.setText(title)
                    self.save_prompts()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = PDFReaderApp()
    ex.show()
    sys.exit(app.exec())
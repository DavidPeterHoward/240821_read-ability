from PyQt6.QtWidgets import (QScrollArea, QWidget, QVBoxLayout, QLabel, QMenu,
                             QPushButton, QTextEdit, QFrame, QSplitter, QDialog, QWidget)
from PyQt6.QtGui import QPixmap, QImage, QFont, QColor, QPalette
from PyQt6.QtCore import Qt, QSize, pyqtSignal, pyqtSlot, QPoint
from PIL import Image
from utils import pil_image_to_qpixmap, scale_qpixmap
import logging

logger = logging.getLogger(__name__)

class TooltipWidget(QWidget):
    def __init__(self, word, definition, parent=None):
        super().__init__(parent, Qt.WindowType.ToolTip)
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.ToolTip)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)

        self.word_label = QLabel(word)
        self.word_label.setFont(QFont('Arial', 12, QFont.Weight.Bold))
        layout.addWidget(self.word_label)

        self.definition_label = QLabel(definition)
        self.definition_label.setFont(QFont('Arial', 10))
        self.definition_label.setWordWrap(True)
        layout.addWidget(self.definition_label)

        self.setLayout(layout)

        # Styling with CSS
        self.setStyleSheet("""
            QWidget {
                background-color: #ffffdc;
                border: 2px solid #c0c0c0;
                border-radius: 8px;
            }
            QLabel {
                color: #333;
            }
        """)

    def update_position(self, pos):
        self.move(pos)
        
class ScrollableWidget(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.content_widget = QWidget()
        self.setWidget(self.content_widget)
        self.layout = QVBoxLayout(self.content_widget)
        self.layout.setSpacing(0)
        self.layout.setContentsMargins(0, 0, 0, 0)

    def clear(self):
        while self.layout.count():
            item = self.layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)


class ThumbnailView(ScrollableWidget):
    thumbnail_clicked = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        

    def update(self, pdf_content):
        self.clear()
        for i, page in enumerate(pdf_content):
            max_width = 0
            if page.thumbnail:
                thumb_label = QLabel()
                pixmap = pil_image_to_qpixmap(page.thumbnail)
                scaled_pixmap = scale_qpixmap(pixmap, 180, 240)
                thumb_label.setPixmap(scaled_pixmap)
                thumb_label.mousePressEvent = lambda event, index=i: self.thumbnail_clicked.emit(index)
                max_width = max(max_width, pixmap.width())
                self.layout.addWidget(thumb_label)

        self.setFixedWidth(max_width + self.verticalScrollBar().width() + 10)  # Add some padding
            
class ContentView(ScrollableWidget):
    selection_changed = pyqtSignal(str)
    custom_context_menu_requested = pyqtSignal(QPoint)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        self.current_font = QFont()
        self.prompts = []

    def set_prompts(self, prompts):
        self.prompts = prompts

    def show_context_menu(self, position):
        context_menu = QMenu(self)
        for prompt in self.prompts:
            action = context_menu.addAction(prompt['title'])
            action.triggered.connect(lambda _, p=prompt: self.custom_context_menu_requested.emit(position))
        context_menu.exec(self.mapToGlobal(position))
        
    def get_content(self):
        content = []
        for i in range(self.layout.count()):
            widget = self.layout.itemAt(i).widget()
            if isinstance(widget, QWidget):
                for text_edit in widget.findChildren(QTextEdit):
                    content.append(text_edit.toPlainText())
        return content

    def set_content(self, content):
        for i, text in enumerate(content):
            if i < self.layout.count():
                widget = self.layout.itemAt(i).widget()
                if isinstance(widget, QWidget):
                    for text_edit in widget.findChildren(QTextEdit):
                        text_edit.setPlainText(text)
                        break
                    
    def update(self, pdf_content):
        self.clear()
        for i, page in enumerate(pdf_content):
            page_widget = QWidget()
            page_layout = QVBoxLayout(page_widget)
            page_layout.setSpacing(0)
            page_layout.setContentsMargins(0, 0, 0, 0)

            page_label = QLabel(f"Page {i+1}")
            page_layout.addWidget(page_label)

            text_edit = QTextEdit()
            text_edit.setPlainText(page.text)
            text_edit.setMinimumHeight(300)
            text_edit.setFont(self.current_font)
            text_edit.selectionChanged.connect(self.on_selection_changed)
            page_layout.addWidget(text_edit)

            page.text_edit = text_edit  
            
            for table in page.tables:
                table_widget = QTextEdit()
                table_text = '\n'.join(['\t'.join([str(cell) if cell is not None else '' for cell in row]) for row in table])
                table_widget.setPlainText(table_text)
                table_widget.setFont(self.current_font)
                page_layout.addWidget(table_widget)

            self.layout.addWidget(page_widget)

    def set_font(self, font):
        self.current_font = font
        for i in range(self.layout.count()):
            widget = self.layout.itemAt(i).widget()
            if isinstance(widget, QWidget):
                for text_edit in widget.findChildren(QTextEdit):
                    text_edit.setFont(font)
                    
    def set_line_width(self, width):
        logger.debug(f"Setting line width to {width}")
        for i in range(self.layout.count()):
            widget = self.layout.itemAt(i).widget()
            if isinstance(widget, QWidget):
                for text_edit in widget.findChildren(QTextEdit):
                    text_edit.setLineWrapMode(QTextEdit.LineWrapMode.FixedPixelWidth)
                    text_edit.setLineWrapColumnOrWidth(width)
        logger.debug("Line width applied to all text edits")
        
    @pyqtSlot()
    def on_selection_changed(self):
        selected_text = self.get_selected_text()
        if selected_text:
            self.selection_changed.emit(selected_text)

    def get_selected_text(self):
        for i in range(self.layout.count()):
            widget = self.layout.itemAt(i).widget()
            if isinstance(widget, QWidget):
                text_edit = widget.findChild(QTextEdit)
                if text_edit and text_edit.textCursor().hasSelection():
                    return text_edit.textCursor().selectedText()
        return ""

    def scroll_to_page(self, page_number):
        if 0 <= page_number < self.layout.count():
            widget = self.layout.itemAt(page_number).widget()
            self.ensureWidgetVisible(widget)

class TOCView(ScrollableWidget):
    toc_item_clicked = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)

    def update(self, toc):
        self.clear()
        if not toc:
            label = QLabel("No Table of Contents available.")
            self.layout.addWidget(label)
        else:
            for level, title, page in toc:
                button = QPushButton(f"{'  ' * (level-1)}{title} (Page {page})")
                button.clicked.connect(lambda _, p=page: self.toc_item_clicked.emit(p))
                self.layout.addWidget(button)

class MainView(QSplitter):
    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.thumbnail_view = ThumbnailView()
        self.content_view = ContentView()
        self.toc_view = TOCView()
        self.pdf_content = None
        self.toc = None

        self.addWidget(self.thumbnail_view)
        self.addWidget(self.content_view)
        self.addWidget(self.toc_view)

        self.content_view.verticalScrollBar().valueChanged.connect(self.sync_scroll)

    def update(self, pdf_content, toc):
        self.pdf_content = pdf_content
        self.toc = toc
        self.thumbnail_view.update(pdf_content)
        self.content_view.update(pdf_content)
        self.toc_view.update(toc)

    def clear(self):
        self.pdf_content = None
        self.toc = None
        self.thumbnail_view.clear()
        self.content_view.clear()
        self.toc_view.clear()
        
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
        
    def change_layout(self, layout_option):
        # Remove all widgets
        while self.count() > 0:
            self.widget(0).setParent(None)

        # Add widgets back in the new order
        components = layout_option.split(" | ")
        for component in components:
            if component == "Thumbnails":
                self.addWidget(self.thumbnail_view)
            elif component == "Content":
                self.addWidget(self.content_view)
            elif component == "ToC":
                self.addWidget(self.toc_view)

        # Restore content
        if self.pdf_content and self.toc:
            self.thumbnail_view.update(self.pdf_content)
            self.content_view.update(self.pdf_content)
            self.toc_view.update(self.toc)

    def sync_scroll(self, value):
        content_max = self.content_view.verticalScrollBar().maximum()
        thumb_max = self.thumbnail_view.verticalScrollBar().maximum()
        if content_max > 0:
            ratio = value / content_max
            self.thumbnail_view.verticalScrollBar().setValue(int(ratio * thumb_max))
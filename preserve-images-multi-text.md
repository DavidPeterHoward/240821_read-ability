import sys
import fitz
from PyQt5.QtWidgets import QApplication, QMainWindow, QTextEdit, QVBoxLayout, QHBoxLayout, QWidget, QPushButton, QFileDialog, QFontDialog, QColorDialog, QScrollArea, QLabel
from PyQt5.QtGui import QFont, QColor, QPixmap, QImage
from PyQt5.QtCore import Qt

class PDFReaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Enhanced PDF Reader')
        self.setGeometry(100, 100, 800, 600)

        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Create scroll area for content
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        layout.addWidget(self.scroll_area)

        # Create content widget
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.scroll_area.setWidget(self.content_widget)

        # Create button layout
        button_layout = QHBoxLayout()
        layout.addLayout(button_layout)

        # Create buttons
        open_button = QPushButton('Open PDF', self)
        open_button.clicked.connect(self.open_pdf)
        button_layout.addWidget(open_button)

        font_button = QPushButton('Change Font', self)
        font_button.clicked.connect(self.change_font)
        button_layout.addWidget(font_button)

        color_button = QPushButton('Change Color', self)
        color_button.clicked.connect(self.change_color)
        button_layout.addWidget(color_button)

        bg_color_button = QPushButton('Change Background', self)
        bg_color_button.clicked.connect(self.change_background)
        button_layout.addWidget(bg_color_button)

    def open_pdf(self):
        file_name, _ = QFileDialog.getOpenFileName(self, 'Open PDF', '', 'PDF Files (*.pdf)')
        if file_name:
            self.load_pdf(file_name)

    def load_pdf(self, file_name):
        # Clear previous content
        for i in reversed(range(self.content_layout.count())): 
            self.content_layout.itemAt(i).widget().setParent(None)

        doc = fitz.open(file_name)
        for page in doc:
            # Extract text
            text = page.get_text()
            text_edit = QTextEdit()
            text_edit.setPlainText(text)
            self.content_layout.addWidget(text_edit)

            # Extract images
            image_list = page.get_images(full=True)
            for img_index, img in enumerate(image_list):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_data = base_image["image"]
                
                q_image = QImage.fromData(image_data)
                pixmap = QPixmap.fromImage(q_image)
                
                image_label = QLabel()
                image_label.setPixmap(pixmap)
                self.content_layout.addWidget(image_label)

        doc.close()

    def change_font(self):
        font, ok = QFontDialog.getFont()
        if ok:
            for i in range(self.content_layout.count()):
                widget = self.content_layout.itemAt(i).widget()
                if isinstance(widget, QTextEdit):
                    widget.setFont(font)

    def change_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            for i in range(self.content_layout.count()):
                widget = self.content_layout.itemAt(i).widget()
                if isinstance(widget, QTextEdit):
                    widget.setTextColor(color)

    def change_background(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.content_widget.setStyleSheet(f"background-color: {color.name()};")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = PDFReaderApp()
    ex.show()
    sys.exit(app.exec_())
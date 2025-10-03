import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QFileDialog, QMessageBox, 
                            QDialog, QFontDialog, QVBoxLayout, QListWidget, QPushButton, 
                            QInputDialog, QColorDialog, QCheckBox, QHBoxLayout, QLabel, 
                            QSpinBox, QTextEdit, QMenu, QWidget)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt, QTimer
from dotenv import load_dotenv
import nltk
from nltk.corpus import wordnet
import logging

from ui_components import MainView, TooltipWidget
from pdf_handler import PDFHandler
from settings_manager import SettingsManager
from definitions_manager import DefinitionsManager
from prompts_manager import PromptsManager
from library_window import LibraryWindow

nltk.download('wordnet')


class PDFReaderApp(QMainWindow):
    def __init__(self, pdf_handler, settings_manager, definitions_manager, prompts_manager):
        super().__init__()
        load_dotenv(dotenv_path='../.env')
        self.pdf_handler = pdf_handler
        self.settings_manager = settings_manager
        self.definitions_manager = definitions_manager
        self.prompts_manager = prompts_manager
        
        self.init_ui()
        self.setup_connections()
        self.apply_settings()
        
        self.definition_timer = QTimer(self)
        self.definition_timer.setSingleShot(True)
        self.definition_timer.timeout.connect(self.show_definition)

        # Don't show the main window initially
        self.hide()

        self.show_library_window()

    def init_ui(self):
        self.setWindowTitle('Enhanced PDF Reader')
        self.setGeometry(100, 100, 1200, 800)

        self.main_view = MainView(self)
        self.setCentralWidget(self.main_view)

        self.create_menu_bar()

    def show_library_window(self):
        self.library_window = LibraryWindow(self.pdf_handler)
        self.library_window.book_selected.connect(self.load_pdf)
        self.library_window.show()
        
    def load_pdf(self, file_name):
        try:
            book = self.pdf_handler.load_pdf(file_name)
            self.main_view.update(book.content, book.toc)
            self.settings_manager.add_recent_file(file_name)
            self.update_recent_files_menu()
            
            # Close the library window and show the main window
            self.library_window.close()
            self.show()
            self.showMaximized()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open PDF: {str(e)}")
            
    def create_menu_bar(self):
        menubar = self.menuBar()
        self.add_file_menu(menubar)
        self.add_view_menu(menubar)
        self.add_settings_menu(menubar)
        self.add_definitions_menu(menubar)
        self.add_prompts_menu(menubar)
        
        # self.add_recent_files_menu(menubar)
        self.add_library_menu(menubar)

    def add_library_menu(self, menubar):
        library_menu = menubar.addMenu('Library')
        library_menu.addAction('Open Library', self.open_library)

    def open_library(self):
        self.library_window = LibraryWindow(self.pdf_handler)
        self.library_window.book_selected.connect(self.load_pdf)
        self.library_window.show()

    def add_file_menu(self, menubar):
        file_menu = menubar.addMenu('File')
        self.add_menu_action(file_menu, 'Open PDF', self.open_pdf)
        self.add_menu_action(file_menu, 'Close PDF', self.close_pdf)
        # self.add_menu_action(file_menu, 'Rescan Current PDF', self.rescan_pdf)
        file_menu.addSeparator()
        self.add_menu_action(file_menu, 'Exit', self.close)

    # def rescan_pdf(self):
    #     if self.current_book:
    #         self.scan_pdf(self.current_book)
    #         self.display_content()

    def add_view_menu(self, menubar):
        view_menu = menubar.addMenu('View')
        self.add_menu_action(view_menu, 'Change Layout', self.change_layout)

    def add_settings_menu(self, menubar):
        settings_menu = menubar.addMenu('Settings')
        self.add_menu_action(settings_menu, 'Font Settings', self.change_font_settings)
        self.add_menu_action(settings_menu, 'Color Settings', self.change_color_settings)
        self.add_menu_action(settings_menu, 'General Settings', self.change_general_settings)

    def add_definitions_menu(self, menubar):
        definitions_menu = menubar.addMenu('Definitions')
        self.add_menu_action(definitions_menu, 'View Definitions', self.view_definitions)
        self.add_menu_action(definitions_menu, 'Clear Definitions', self.clear_definitions)

    def add_prompts_menu(self, menubar):
        prompts_menu = menubar.addMenu('Prompts')
        self.add_menu_action(prompts_menu, 'Manage Prompts', self.manage_prompts)
        self.add_menu_action(prompts_menu, 'Import Prompts', self.import_prompts)
        self.add_menu_action(prompts_menu, 'Export Prompts', self.export_prompts)

    # def add_recent_files_menu(self, menubar):
    #     self.recent_files_menu = menubar.addMenu('Recent Files')
    #     self.update_recent_files_menu()

    def add_menu_action(self, menu, label, slot, checkable=False):
        action = QAction(label, self)
        action.triggered.connect(slot)
        action.setCheckable(checkable)
        menu.addAction(action)
        return action

    def setup_connections(self):
        self.main_view.content_view.selection_changed.connect(self.on_text_selected)
        self.main_view.content_view.custom_context_menu_requested.connect(self.show_context_menu)
        self.main_view.thumbnail_view.thumbnail_clicked.connect(self.go_to_page)
        self.main_view.toc_view.toc_item_clicked.connect(self.go_to_page)

    def show_library_window(self):
        self.library_window = LibraryWindow(self.pdf_handler)
        self.library_window.book_selected.connect(self.load_pdf)
        self.library_window.show()

    def open_pdf(self):
        file_name, _ = QFileDialog.getOpenFileName(self, 'Open PDF', '', 'PDF Files (*.pdf)')
        if file_name:
            self.load_pdf(file_name)

    def load_pdf(self, file_name):
        try:
            book = self.pdf_handler.load_pdf(file_name)
            self.main_view.update(book.content, book.toc)
            self.settings_manager.add_recent_file(file_name)
            # self.update_recent_files_menu()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open PDF: {str(e)}")

    # def update_recent_files_menu(self):
    #     self.recent_files_menu.clear()
    #     for file_path in self.settings_manager.get_recent_files():
    #         action = QAction(file_path, self)
    #         action.triggered.connect(lambda _, f=file_path: self.load_pdf(f))
    #         self.recent_files_menu.addAction(action)

    def on_text_selected(self, selected_text):
        if self.settings_manager.get_show_definition_tooltips():
            self.definition_timer.stop()
            if len(selected_text.strip()) > 1 and selected_text.strip().isalpha():
                self.definition_timer.start(500)  # 500 ms delay
                self.current_selected_text = selected_text.strip()

    def show_definition(self):
        word = self.current_selected_text
        definition = self.get_local_definition(word)
        
        if definition:
            # Find the QTextEdit that has the selected text
            for i in range(self.main_view.content_view.layout.count()):
                widget = self.main_view.content_view.layout.itemAt(i).widget()
                if isinstance(widget, QWidget):
                    text_edit = widget.findChild(QTextEdit)
                    if text_edit and text_edit.textCursor().hasSelection():
                        cursor_rect = text_edit.cursorRect()
                        cursor_pos = text_edit.mapToGlobal(cursor_rect.bottomRight())
                        
                        tooltip = TooltipWidget(word, definition, self)
                        tooltip.update_position(cursor_pos)
                        tooltip.show()
                        QTimer.singleShot(3000, tooltip.close)  # Auto close after 3 seconds
                        break
        else:
            QMessageBox.information(self, f"Definition Not Found", f"No definition found for the word: {word}")
            
    def get_local_definition(self, word):
        word = word.lower().strip()
        synsets = wordnet.synsets(word)
        if synsets:
            return synsets[0].definition()
        return None
        
    def get_langchain_definition(self, word):
        worker = self.definitions_manager.get_langchain_definition(word)
        worker.finished.connect(self.on_definition_finished)
        worker.run()
        
    def show_context_menu(self, position):
        context_menu = QMenu(self)
        
        define_action = context_menu.addAction("Define Selected Text")
        define_action.triggered.connect(lambda: self.show_definition())
        
        langchain_action = context_menu.addAction("Get AI-Powered Definition")
        langchain_action.triggered.connect(lambda: self.get_langchain_definition(self.current_selected_text))
        
        for prompt in self.prompts_manager.get_all_prompts():
            action = context_menu.addAction(prompt['title'])
            action.triggered.connect(lambda _, p=prompt: self.run_custom_prompt(p))
        
        context_menu.exec(self.main_view.content_view.mapToGlobal(position))

    def run_custom_prompt(self, prompt):
        selected_text = self.main_view.content_view.get_selected_text()
        if selected_text:
            worker = self.prompts_manager.run_prompt(self.prompts_manager.get_all_prompts().index(prompt), selected_text)
            worker.finished.connect(self.on_prompt_finished)
            worker.run()

    def on_prompt_finished(self, title, result):
        QMessageBox.information(self, title, result)

    def apply_settings(self):
        font = self.settings_manager.get_font()
        self.main_view.content_view.set_font(font)
        
        bg_color = self.settings_manager.get_background_color()
        self.main_view.setStyleSheet(f"background-color: {bg_color.name()};")

    def change_layout(self):
        layout_dialog = QDialog(self)
        layout_dialog.setWindowTitle("Change Layout")
        layout = QVBoxLayout(layout_dialog)

        layout_options = [
            "Thumbnails | Content | ToC",
            "ToC | Content | Thumbnails",
            "Content | ToC | Thumbnails",
            "Thumbnails | ToC | Content",
            "ToC | Thumbnails | Content",
            "Content | Thumbnails | ToC"
        ]
        layout_list = QListWidget()
        layout_list.addItems(layout_options)
        layout.addWidget(layout_list)

        apply_button = QPushButton("Apply")
        apply_button.clicked.connect(lambda: self.apply_layout(layout_options[layout_list.currentRow()]))
        layout.addWidget(apply_button)

        layout_dialog.exec()

    def apply_layout(self, layout_option):
        self.main_view.setOrientation(Qt.Orientation.Horizontal)
        self.main_view.clear()
        components = layout_option.split(" | ")
        for component in components:
            if component == "Thumbnails":
                self.main_view.addWidget(self.main_view.thumbnail_view)
            elif component == "Content":
                self.main_view.addWidget(self.main_view.content_view)
            elif component == "ToC":
                self.main_view.addWidget(self.main_view.toc_view)
        self.settings_manager.set_layout(layout_option)

    def change_font_settings(self):
        current_font = self.settings_manager.get_font()
        font, ok = QFontDialog.getFont(current_font, self, "Select Font")
        if ok:
            self.settings_manager.set_font(font)
            self.apply_font_settings()

    def apply_font_settings(self):
        font = self.settings_manager.get_font()
        self.main_view.content_view.set_font(font)

    def change_color_settings(self):
        color_dialog = QDialog(self)
        color_dialog.setWindowTitle("Color Settings")
        layout = QVBoxLayout(color_dialog)

        text_color_button = QPushButton("Change Text Color")
        text_color_button.clicked.connect(self.change_text_color)
        layout.addWidget(text_color_button)

        bg_color_button = QPushButton("Change Background Color")
        bg_color_button.clicked.connect(self.change_background_color)
        layout.addWidget(bg_color_button)

        color_dialog.exec()

    def change_text_color(self):
        color = QColorDialog.getColor(self.settings_manager.get_font_color(), self, "Select Text Color")
        if color.isValid():
            self.settings_manager.set_font_color(color)
            self.apply_color_settings()

    def change_background_color(self):
        color = QColorDialog.getColor(self.settings_manager.get_background_color(), self, "Select Background Color")
        if color.isValid():
            self.settings_manager.set_background_color(color)
            self.apply_color_settings()

    def apply_color_settings(self):
        text_color = self.settings_manager.get_font_color()
        bg_color = self.settings_manager.get_background_color()
        self.main_view.content_view.setStyleSheet(f"color: {text_color.name()}; background-color: {bg_color.name()};")

    def change_general_settings(self):
        settings_dialog = QDialog(self)
        settings_dialog.setWindowTitle("General Settings")
        layout = QVBoxLayout(settings_dialog)

        show_tooltips = QCheckBox("Show Definition Tooltips")
        show_tooltips.setChecked(self.settings_manager.get_show_definition_tooltips())
        layout.addWidget(show_tooltips)

        line_width_layout = QHBoxLayout()
        line_width_layout.addWidget(QLabel("Line Width:"))
        line_width_spin = QSpinBox()
        line_width_spin.setRange(10, 200)
        line_width_spin.setValue(self.settings_manager.get_line_width())
        line_width_layout.addWidget(line_width_spin)
        layout.addLayout(line_width_layout)

        apply_button = QPushButton("Apply")
        apply_button.clicked.connect(lambda: self.apply_general_settings(
            show_tooltips.isChecked(),
            line_width_spin.value()
        ))
        layout.addWidget(apply_button)

        settings_dialog.exec()

    def apply_general_settings(self, show_tooltips, line_width):
        self.settings_manager.set_show_definition_tooltips(show_tooltips)
        self.settings_manager.set_line_width(line_width)
        self.main_view.content_view.setLineWrapColumnOrWidth(line_width)
        self.main_view.content_view.setLineWrapMode(QTextEdit.LineWrapMode.FixedPixelWidth)

    def view_definitions(self):
        definitions = self.definitions_manager.get_all_definitions()
        definitions_dialog = QDialog(self)
        definitions_dialog.setWindowTitle("Definitions")
        layout = QVBoxLayout(definitions_dialog)

        definitions_list = QListWidget()
        for word, def_list in definitions.items():
            for def_info in def_list:
                item_text = f"{word}: {def_info['definition']} (Book: {def_info['book']}, Page: {def_info['page']})"
                definitions_list.addItem(item_text)
        layout.addWidget(definitions_list)

        close_button = QPushButton("Close")
        close_button.clicked.connect(definitions_dialog.close)
        layout.addWidget(close_button)

        definitions_dialog.exec()

    def clear_definitions(self):
        self.definitions_manager.clear_definitions()
        QMessageBox.information(self, "Definitions Cleared", "All definitions have been cleared.")

    def manage_prompts(self):
        prompts_dialog = QDialog(self)
        prompts_dialog.setWindowTitle("Manage Prompts")
        layout = QVBoxLayout(prompts_dialog)

        prompts_list = QListWidget()
        prompts_list.addItems(self.prompts_manager.get_prompt_titles())
        layout.addWidget(prompts_list)

        button_layout = QHBoxLayout()
        add_button = QPushButton("Add")
        add_button.clicked.connect(lambda: self.add_prompt(prompts_list))
        button_layout.addWidget(add_button)

        edit_button = QPushButton("Edit")
        edit_button.clicked.connect(lambda: self.edit_prompt(prompts_list))
        button_layout.addWidget(edit_button)

        delete_button = QPushButton("Delete")
        delete_button.clicked.connect(lambda: self.delete_prompt(prompts_list))
        button_layout.addWidget(delete_button)

        layout.addLayout(button_layout)

        prompts_dialog.exec()

    def add_prompt(self, prompts_list):
        title, ok = QInputDialog.getText(self, "Add Prompt", "Enter prompt title:")
        if ok and title:
            content, ok = QInputDialog.getMultiLineText(self, "Add Prompt", "Enter prompt content:")
            if ok and content:
                self.prompts_manager.add_prompt(title, content)
                prompts_list.clear()
                prompts_list.addItems(self.prompts_manager.get_prompt_titles())

    def edit_prompt(self, prompts_list):
        current_item = prompts_list.currentItem()
        if current_item:
            index = prompts_list.row(current_item)
            prompt = self.prompts_manager.get_prompt(index)
            if prompt:
                title, ok = QInputDialog.getText(self, "Edit Prompt", "Enter new title:", text=prompt['title'])
                if ok and title:
                    content, ok = QInputDialog.getMultiLineText(self, "Edit Prompt", "Enter new content:", text=prompt['content'])
                    if ok and content:
                        self.prompts_manager.edit_prompt(index, title, content)
                        prompts_list.clear()
                        prompts_list.addItems(self.prompts_manager.get_prompt_titles())

    def delete_prompt(self, prompts_list):
        current_item = prompts_list.currentItem()
        if current_item:
            index = prompts_list.row(current_item)
            self.prompts_manager.delete_prompt(index)
            prompts_list.clear()
            prompts_list.addItems(self.prompts_manager.get_prompt_titles())
            
    def import_prompts(self):
            file_name, _ = QFileDialog.getOpenFileName(self, 'Import Prompts', '', 'JSON Files (*.json)')
            if file_name:
                success = self.prompts_manager.import_prompts(file_name)
                if success:
                    QMessageBox.information(self, "Success", "Prompts imported successfully.")
                else:
                    QMessageBox.warning(self, "Error", "Failed to import prompts.")

    def export_prompts(self):
        file_name, _ = QFileDialog.getSaveFileName(self, 'Export Prompts', '', 'JSON Files (*.json)')
        if file_name:
            success = self.prompts_manager.export_prompts(file_name)
            if success:
                QMessageBox.information(self, "Success", "Prompts exported successfully.")
            else:
                QMessageBox.warning(self, "Error", "Failed to export prompts.")

    def on_definition_finished(self, word, definition):
        self.definitions_manager.on_langchain_definition_finished(word, definition)
        QMessageBox.information(self, f"Definition: {word}", definition)

    def go_to_page(self, page_number):
        self.main_view.content_view.scroll_to_page(page_number)

    def close_pdf(self):
        self.pdf_handler.close_current_book()
        self.main_view.clear()

    def closeEvent(self, event):
        # Override close event to show library window when main window is closed
        self.hide()
        self.show_library_window()
        event.ignore()
        
def setup_logging():
    log_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'pdf_reader.log')
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        filename=log_file,
        filemode='w'
    )
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    formatter = logging.Formatter('%(name)-12s: %(levelname)-8s %(message)s')
    console.setFormatter(formatter)
    logging.getLogger('').addHandler(console)

if __name__ == '__main__':
    # setup_logging()
    # logger = logging.getLogger(__name__)
    # logger.info("Starting PDF Reader application")

    load_dotenv()
    app = QApplication(sys.argv)
    
    pdf_handler = PDFHandler()
    settings_manager = SettingsManager()
    definitions_manager = DefinitionsManager()
    prompts_manager = PromptsManager()
    
    ex = PDFReaderApp(pdf_handler, settings_manager, definitions_manager, prompts_manager)
    ex.show()
    
    sys.exit(app.exec())
    
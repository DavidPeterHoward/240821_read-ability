import sys
import math
from PyQt5.QtWidgets import QApplication, QMainWindow, QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsEllipseItem, QGraphicsTextItem, QInputDialog
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QPen, QColor, QPainter
from langchain.llms import Ollama
from langchain.prompts import PromptTemplate

class Card(QGraphicsItem):
    def __init__(self, text, x, y):
        super().__init__()
        self.text = text
        self.rect = QGraphicsEllipseItem(0, 0, 100, 60, self)
        self.text_item = QGraphicsTextItem(text, self)
        self.text_item.setPos(10, 20)
        self.setPos(x, y)
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)

    def boundingRect(self):
        return self.rect.boundingRect()

    def paint(self, painter, option, widget):
        pen = QPen(Qt.black)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QColor(200, 200, 255))
        painter.drawEllipse(self.boundingRect())

class MindmapCanvas(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        try:
            self.llm = Ollama(model="llama3.1:8b-instruct-q4_0")
        except Exception as e:
            print(f"Error initializing Ollama: {e}")
            self.llm = None

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            pos = self.mapToScene(event.pos())
            self.create_card(pos.x(), pos.y())
        else:
            super().mousePressEvent(event)

    def create_card(self, x, y):
        text, ok = QInputDialog.getText(self, "Create Card", "Enter card text:")
        if ok and text:
            card = Card(text, x, y)
            self.scene.addItem(card)
            self.generate_related_cards(card)

    def generate_related_cards(self, parent_card):
        if not self.llm:
            print("Ollama is not initialized. Cannot generate related cards.")
            return

        prompt = PromptTemplate(
            input_variables=["word"],
            template="Define the word '{word}' and provide 3 closely related words.",
        )
        try:
            response = self.llm(prompt.format(word=parent_card.text))
            lines = response.strip().split('\n')
            definition = lines[0]
            related_words = lines[1:]

            # Update parent card with definition
            parent_card.text_item.setPlainText(f"{parent_card.text}\n{definition}")

            # Create related word cards
            for i, word in enumerate(related_words):
                angle = i * 120
                x = parent_card.pos().x() + 150 * math.cos(math.radians(angle))
                y = parent_card.pos().y() + 150 * math.sin(math.radians(angle))
                related_card = Card(word.strip(), x, y)
                self.scene.addItem(related_card)
                self.scene.addLine(parent_card.pos().x() + 50, parent_card.pos().y() + 30,
                                   related_card.pos().x() + 50, related_card.pos().y() + 30)
        except Exception as e:
            print(f"Error generating related cards: {e}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mindmap Canvas")
        self.setGeometry(100, 100, 800, 600)
        self.canvas = MindmapCanvas()
        self.setCentralWidget(self.canvas)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
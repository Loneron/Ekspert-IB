from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

class CriteriaChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.criteria = []
        self.setMinimumHeight(100)

    def set_data(self, criteria):
        self.criteria = criteria
        self.setMinimumHeight(70 + len(criteria) * 54)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = max(1, self.width() - 20)
        painter.setPen(QColor("#E5E7EB"))
        painter.drawText(10, 20, "Распределение показателей защищенности")
        if not self.criteria:
            return

        painter.fillRect(QRectF(10, 33, 12, 12), QColor("#34D399"))
        painter.drawText(28, 44, "Полученные баллы")
        painter.fillRect(QRectF(200, 33, 12, 12), QColor("#F87171"))
        painter.drawText(218, 44, "Дефицит")

        for index, item in enumerate(self.criteria):
            y = 65 + index * 54
            score, weight, deficit = item["score"], item["weight"], item["deficit"]
            name = f"{item['id']}. {item['name']}"
            value = f"{score:g} / {weight:g}"
            painter.setPen(QColor("#E5E7EB"))
            value_width = painter.fontMetrics().horizontalAdvance(value) + 15
            name = painter.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, max(0, int(width - value_width)))
            painter.drawText(10, y, name)
            painter.drawText(QRectF(10, y - 18, width, 22), Qt.AlignmentFlag.AlignRight, value)

            score_width = width * score / weight
            deficit_width = width * deficit / weight
            painter.fillRect(QRectF(10, y + 10, width, 12), QColor("#374151"))
            painter.fillRect(QRectF(10, y + 10, score_width, 12), QColor("#34D399"))
            painter.fillRect(QRectF(10 + score_width, y + 10, deficit_width, 12), QColor("#F87171"))

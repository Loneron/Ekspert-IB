from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame

class RecommendationsView(QWidget):
    PRIORITIES = {
        "critical": ("Критический", "#F87171"),
        "high": ("Высокий", "#FBBF24"),
        "medium": ("Средний", "#93C5FD")
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(10)

    def create_label(self, text, name=""):
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setObjectName(name)
        label.setWordWrap(True)
        return label

    def create_metric(self, title, value, color):
        card = QFrame()
        card.setObjectName("metric")
        layout = QVBoxLayout(card)
        number = self.create_label(str(value), "metricValue")
        number.setStyleSheet(f"color: {color};")
        layout.addWidget(number)
        layout.addWidget(self.create_label(title))
        return card

    def create_card(self, recommendation):
        card = QFrame()
        card.setObjectName("criterionCard")
        layout = QVBoxLayout(card)
        header = QHBoxLayout()
        priority, color = self.PRIORITIES[recommendation["priority"]]
        identifier = self.create_label(recommendation["id"], "criterionTitle")
        identifier.setStyleSheet(f"color: {color}; font-weight: bold;")
        priority_label = self.create_label(f"Приоритет: {priority}")
        priority_label.setStyleSheet(f"color: {color};")
        header.addWidget(identifier, 1)
        header.addWidget(priority_label)
        layout.addLayout(header)
        layout.addWidget(self.create_label(recommendation["title"], "criterionTitle"))
        layout.addWidget(self.create_label(recommendation["description"]))
        return card

    def set_data(self, result):
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        recommendations = result["recommendations"]
        self.layout.addWidget(self.create_label("Рекомендации по повышению защищенности", "heading"))
        self.layout.addWidget(self.create_label(f"Сформировано рекомендаций: {len(recommendations)}"))

        summary = QWidget()
        metrics = QHBoxLayout(summary)
        metrics.setContentsMargins(0, 0, 0, 0)
        titles = {"critical": "Критические", "high": "Высокие", "medium": "Средние"}

        for key, (_, color) in self.PRIORITIES.items():
            count = sum(item["priority"] == key for item in recommendations)
            metrics.addWidget(self.create_metric(titles[key], count, color), 1)

        self.layout.addWidget(summary)

        if not recommendations:
            self.layout.addWidget(self.create_label("По результатам оценки дополнительные рекомендации не сформированы.", "explanation"))

        for recommendation in recommendations:
            self.layout.addWidget(self.create_card(recommendation))

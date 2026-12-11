from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame

class RulesView(QWidget):
    SEVERITY = {
        "critical": ("Критическая", "#F87171"),
        "high": ("Высокая", "#FBBF24"),
        "medium": ("Средняя", "#93C5FD")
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

    def create_rule_card(self, rule):
        card = QFrame()
        card.setObjectName("criterionCard")
        layout = QVBoxLayout(card)
        header = QHBoxLayout()
        severity, color = self.SEVERITY[rule["severity"]]
        identifier = self.create_label(rule["id"], "criterionTitle")
        identifier.setStyleSheet(f"color: {color}; font-weight: bold;")
        severity_label = self.create_label(f"Серьезность: {severity}")
        severity_label.setStyleSheet(f"color: {color};")
        header.addWidget(identifier, 1)
        header.addWidget(severity_label)
        layout.addLayout(header)
        layout.addWidget(self.create_label(rule["name"], "criterionTitle"))
        layout.addWidget(self.create_label(rule["conclusion"]))
        if rule["severity"] == "critical":
            layout.addWidget(self.create_label("Влияние: итоговый уровень защищенности устанавливается как низкий.", "explanation"))
        return card

    def add_section(self, title, rules, total, empty_message):
        self.layout.addWidget(self.create_label(f"{title}: {len(rules)} из {total}", "criterionTitle"))
        if not rules:
            self.layout.addWidget(self.create_label(empty_message, "explanation"))
        for rule in rules:
            self.layout.addWidget(self.create_rule_card(rule))

    def set_data(self, result, knowledge_base):
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.layout.addWidget(self.create_label("Сработавшие экспертные правила", "heading"))
        self.add_section("Критические правила", result["triggered_critical_rules"], len(knowledge_base["critical_rules"]), "Критические недостатки не выявлены.")
        self.add_section("Продукционные правила", result["triggered_rules"], len(knowledge_base["rules"]), "Недостатки по оцениваемым критериям не выявлены.")

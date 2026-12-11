from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QFrame, QScrollArea, QTabWidget


class KnowledgeView(QWidget):
    def __init__(self, knowledge_base):
        super().__init__()
        self.knowledge_base = knowledge_base
        self.criteria = {item["id"]: item["name"] for item in knowledge_base["criteria"]}
        self.priorities = {"critical": "Критический", "high": "Высокий", "medium": "Средний"}
        self.init_ui()

    def create_label(self, text, name=""):
        label = QLabel(str(text))
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setObjectName(name)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return label

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(12)
        layout.addWidget(self.create_label("База знаний", "heading"))
        version = self.knowledge_base["metadata"]["version"]
        layout.addWidget(self.create_label(f"Версия базы знаний: {version}. Режим просмотра."))

        metrics = QGridLayout()
        items = [("Критерии", "criteria"), ("Продукционные правила", "rules"), ("Критические правила", "critical_rules"), ("Рекомендации", "recommendations")]
        for index, (name, key) in enumerate(items):
            card = QFrame()
            card.setObjectName("metric")
            card_layout = QVBoxLayout(card)
            card_layout.addWidget(self.create_label(len(self.knowledge_base[key]), "metricValue"))
            card_layout.addWidget(self.create_label(name))
            metrics.addWidget(card, index // 2, index % 2)
        layout.addLayout(metrics)

        tabs = QTabWidget()
        tabs.addTab(self.create_tab("criteria", self.create_criterion), "Критерии")
        tabs.addTab(self.create_tab("rules", self.create_rule), "Правила")
        tabs.addTab(self.create_tab("critical_rules", self.create_rule), "Критические правила")
        tabs.addTab(self.create_tab("recommendations", self.create_recommendation), "Рекомендации")
        tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #374151; border-radius: 6px; }
            QTabBar::tab { background: #1F2937; color: #E5E7EB; padding: 10px; margin-right: 2px; }
            QTabBar::tab:selected { background: #1D4ED8; color: white; }
            QTabBar::tab:hover { background: #374151; }
        """)
        layout.addWidget(tabs, 1)

    def create_tab(self, key, factory):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)
        for item in self.knowledge_base[key]:
            layout.addWidget(factory(item))
        layout.addStretch()
        scroll.setWidget(content)
        return scroll

    def create_card(self, title):
        card = QFrame()
        card.setObjectName("criterionCard")
        layout = QVBoxLayout(card)
        layout.setSpacing(8)
        layout.addWidget(self.create_label(title, "criterionTitle"))
        return card, layout

    def create_criterion(self, criterion):
        card, layout = self.create_card(f"{criterion['id']}. {criterion['name']}")
        layout.addWidget(self.create_label(f"Весовой коэффициент: {criterion['weight']:g}", "weightLabel"))
        layout.addWidget(self.create_label(criterion["description"]))
        states = [("0", "Не реализовано"), ("0.5", "Реализовано частично"), ("1", "Реализовано полностью")]
        for value, name in states:
            layout.addWidget(self.create_label(f"{name}: {criterion['conditions'][value]}", "explanation"))
        return card

    def format_condition(self, condition):
        criterion_id = condition["criterion_id"]
        states = {0: "Не реализовано", 0.5: "Реализовано частично", 1: "Реализовано полностью"}
        return f"{criterion_id}. {self.criteria[criterion_id]} - {states[condition['value']]}"

    def create_rule(self, rule):
        card, layout = self.create_card(f"{rule['id']}. {rule['name']}")
        severity = self.priorities[rule["severity"]]
        label = self.create_label(f"Серьезность: {severity}")
        colors = {"critical": "#F87171", "high": "#FB923C", "medium": "#FBBF24"}
        label.setStyleSheet(f"color: {colors[rule['severity']]}; font-weight: bold;")
        layout.addWidget(label)

        if "conditions" in rule:
            layout.addWidget(self.create_label("Условия срабатывания (одновременно):", "criterionTitle"))
            for condition in rule["conditions"]:
                layout.addWidget(self.create_label(self.format_condition(condition)))
            layout.addWidget(self.create_label("Итоговый уровень защищенности: низкий", "weightLabel"))
        else:
            layout.addWidget(self.create_label(f"Условие: {self.format_condition(rule['condition'])}"))

        layout.addWidget(self.create_label(rule["conclusion"]))
        layout.addWidget(self.create_label(f"Связанная рекомендация: {rule['recommendation_id']}", "explanation"))
        return card

    def create_recommendation(self, recommendation):
        card, layout = self.create_card(f"{recommendation['id']}. {recommendation['title']}")
        priority = self.priorities[recommendation["priority"]]
        colors = {"critical": "#F87171", "high": "#FB923C", "medium": "#FBBF24"}
        label = self.create_label(f"Приоритет: {priority}")
        label.setStyleSheet(f"color: {colors[recommendation['priority']]}; font-weight: bold;")
        layout.addWidget(label)
        layout.addWidget(self.create_label(recommendation["description"]))
        return card

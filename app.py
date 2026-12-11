import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QMessageBox, QListWidget, QStackedWidget, QFrame,
    QGridLayout, QScrollArea, QButtonGroup, QPushButton, QProgressBar, QFileDialog
)
from expert_system import load_knowledge_base, evaluate_system, KnowledgeBaseError, InputDataError
from charts import CriteriaChart
from rule_view import RulesView
from recommendation_view import RecommendationsView
from report import save_report

class MainWindow(QMainWindow):
    def __init__(self, knowledge_base):
        super().__init__()
        self.knowledge_base = knowledge_base
        self.answer_widgets = {}
        self.result = None
        self.setWindowTitle("Эксперт ИБ")
        self.resize(1100, 720)
        self.setMinimumSize(800, 600)
        self.init_ui()

    def init_ui(self):
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        self.navigation = QListWidget()
        self.navigation.setFixedWidth(220)
        self.navigation.addItems(["Главная", "Оценка защищенности", "База знаний", "О системе"])
        self.pages = QStackedWidget()
        self.pages.addWidget(self.create_home_page())
        self.pages.addWidget(self.create_assessment_section())
        self.pages.addWidget(self.create_page("База знаний", "Критерии оценки, экспертные правила и рекомендации."))
        self.pages.addWidget(self.create_page("О системе", "Экспертная система предварительной оценки информационной безопасности компьютерных систем."))
        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.navigation.setCurrentRow(0)
        layout.addWidget(self.navigation)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(central)
        self.statusBar().showMessage("База знаний успешно загружена")
        self.apply_styles()

    def create_label(self, text, name="", wrap=False):
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setObjectName(name)
        label.setWordWrap(wrap)
        return label

    def create_page(self, title, description):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.addWidget(self.create_label(title, "heading"))
        layout.addWidget(self.create_label(description, wrap=True))
        layout.addStretch()
        return page

    def create_home_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.addWidget(self.create_label("Эксперт ИБ", "heading"))
        layout.addWidget(self.create_label("Экспертная система оценки информационной безопасности компьютерных систем", wrap=True))
        metrics = QGridLayout()
        items = [
            ("Критерии оценки", "criteria"),
            ("Продукционные правила", "rules"),
            ("Критические правила", "critical_rules"),
            ("Рекомендации", "recommendations")
        ]
        for index, (name, key) in enumerate(items):
            metrics.addWidget(self.create_metric(name, len(self.knowledge_base[key])), index // 2, index % 2)
        layout.addLayout(metrics)
        start_button = QPushButton("Начать оценку")
        start_button.clicked.connect(self.open_assessment)
        layout.addWidget(start_button)
        layout.addStretch()
        return page

    def create_metric(self, name, value):
        card = QFrame()
        card.setObjectName("metric")
        layout = QVBoxLayout(card)
        layout.addWidget(self.create_label(str(value), "metricValue"))
        layout.addWidget(self.create_label(name, wrap=True))
        return card

    def create_assessment_section(self):
        self.assessment_pages = QStackedWidget()
        self.assessment_pages.addWidget(self.create_assessment_page())
        self.assessment_pages.addWidget(self.create_results_page())
        return self.assessment_pages

    def open_assessment(self):
        self.navigation.setCurrentRow(1)
        self.assessment_pages.setCurrentIndex(0)

    def create_assessment_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(12)
        layout.addWidget(self.create_label("Оценка защищенности", "heading"))
        layout.addWidget(self.create_label("Укажите степень реализации каждой меры информационной безопасности.", wrap=True))
        self.progress_label = QLabel()
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, len(self.knowledge_base["criteria"]))
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        layout.addWidget(self.progress_label)
        layout.addWidget(self.progress_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 10, 0)
        content_layout.setSpacing(10)
        for criterion in self.knowledge_base["criteria"]:
            content_layout.addWidget(self.create_criterion_card(criterion))
        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        buttons = QHBoxLayout()
        reset_button = QPushButton("Сбросить")
        reset_button.setObjectName("secondaryButton")
        reset_button.clicked.connect(self.reset_assessment)
        self.evaluate_button = QPushButton("Выполнить оценку")
        self.evaluate_button.clicked.connect(self.run_assessment)
        buttons.addWidget(reset_button, 1)
        buttons.addWidget(self.evaluate_button, 2)
        layout.addLayout(buttons)
        self.update_progress()
        return page

    def create_criterion_card(self, criterion):
        card = QFrame()
        card.setObjectName("criterionCard")
        layout = QVBoxLayout(card)
        layout.setSpacing(8)
        header = QHBoxLayout()
        header.addWidget(self.create_label(f"{criterion['id']}. {criterion['name']}", "criterionTitle", True), 1)
        header.addWidget(self.create_label(f"Вес: {criterion['weight']:g}", "weightLabel"))
        layout.addLayout(header)
        layout.addWidget(self.create_label(criterion["description"], wrap=True))

        group = QButtonGroup(card)
        group.setExclusive(True)
        buttons = QHBoxLayout()
        explanation = self.create_label("Выберите степень реализации меры защиты.", "explanation", True)
        states = [(0, "Не реализовано", "absent"), (1, "Частично", "partial"), (2, "Полностью", "complete")]

        for index, text, state in states:
            button = QPushButton(text)
            button.setCheckable(True)
            button.setObjectName("stateButton")
            button.setProperty("state", state)
            group.addButton(button, index)
            buttons.addWidget(button, 1)

        self.answer_widgets[criterion["id"]] = group
        group.idToggled.connect(lambda _, checked, c=criterion, g=group, e=explanation: self.update_criterion(c, g, e))
        layout.addLayout(buttons)
        layout.addWidget(explanation)
        return card

    def get_answer(self, group):
        index = group.checkedId()
        return None if index == -1 else index / 2

    def update_criterion(self, criterion, group, explanation):
        value = self.get_answer(group)
        text = "Выберите степень реализации меры защиты." if value is None else criterion["conditions"][f"{value:g}"]
        explanation.setText(text)
        self.result = None
        self.update_progress()
        self.statusBar().showMessage("Исходные данные изменены")

    def update_progress(self):
        total = len(self.answer_widgets)
        filled = sum(self.get_answer(group) is not None for group in self.answer_widgets.values())
        self.progress_label.setText(f"Заполнено критериев: {filled} из {total}")
        self.progress_bar.setValue(filled)
        self.evaluate_button.setEnabled(total > 0 and filled == total)

    def reset_assessment(self):
        for group in self.answer_widgets.values():
            group.setExclusive(False)
            for button in group.buttons():
                button.setChecked(False)
            group.setExclusive(True)
        self.result = None
        self.update_progress()
        self.statusBar().showMessage("Исходные данные сброшены")

    def run_assessment(self):
        answers = {criterion_id: self.get_answer(group) for criterion_id, group in self.answer_widgets.items()}
        self.result = None
        try:
            self.result = evaluate_system(answers, self.knowledge_base)
        except InputDataError as error:
            QMessageBox.warning(self, "Ошибка входных данных", str(error))
            return
        self.show_results()
        self.statusBar().showMessage("Экспертная оценка успешно выполнена")

    def create_results_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(12)
        layout.addWidget(self.create_label("Результаты экспертной оценки", "heading", True))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 10, 0)
        self.results_grid = QGridLayout()
        self.results_grid.setSpacing(10)
        content_layout.addLayout(self.results_grid)
        self.criteria_chart = CriteriaChart()
        content_layout.addWidget(self.criteria_chart)

        explanation = QFrame()
        explanation.setObjectName("criterionCard")
        explanation_layout = QVBoxLayout(explanation)
        explanation_layout.addWidget(self.create_label("Объяснение результата", "criterionTitle"))
        self.result_reason = self.create_label("", wrap=True)
        explanation_layout.addWidget(self.result_reason)
        content_layout.addWidget(explanation)
        self.rules_view = RulesView()
        content_layout.addWidget(self.rules_view)
        self.recommendations_view = RecommendationsView()
        content_layout.addWidget(self.recommendations_view)
        content_layout.addWidget(self.create_label("Результаты являются предварительной оценкой и не заменяют профессиональный аудит информационной безопасности.", "explanation", True))
        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        buttons = QHBoxLayout()
        back_button = QPushButton("Вернуться к исходным данным")
        back_button.setObjectName("secondaryButton")
        back_button.clicked.connect(self.open_assessment)
        save_button = QPushButton("Сохранить отчет PDF")
        save_button.clicked.connect(self.export_report)
        buttons.addWidget(back_button, 1)
        buttons.addWidget(save_button, 1)
        layout.addLayout(buttons)
        return page

    def show_results(self):
        if self.result is None:
            return
        while self.results_grid.count():
            item = self.results_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        result = self.result
        items = [
            ("Интегральный показатель", f"{result['score']:g} / 100"),
            ("Итоговый уровень", result["final_level"]),
            ("Базовый уровень", result["base_level"]),
            ("Дефицит защищенности", f"{result['deficit']:g}"),
            ("Выявленные недостатки", len(result["triggered_rules"])),
            ("Критические правила", len(result["triggered_critical_rules"])),
            ("Сформированные рекомендации", len(result["recommendations"]))
        ]
        colors = {"Высокий": "#34D399", "Средний": "#FBBF24", "Низкий": "#F87171"}
        for index, (name, value) in enumerate(items):
            card = self.create_metric(name, value)
            if index in (1, 2):
                label = card.findChild(QLabel, "metricValue")
                label.setStyleSheet(f"color: {colors.get(value, '#93C5FD')}; font-size: 28px; font-weight: bold;")
            self.results_grid.addWidget(card, index // 2, index % 2)
        self.criteria_chart.set_data(result["criteria"])
        self.result_reason.setText(result["reason"])
        self.rules_view.set_data(result, self.knowledge_base)
        self.recommendations_view.set_data(result)
        self.assessment_pages.setCurrentIndex(1)

    def export_report(self):
        if self.result is None:
            QMessageBox.warning(self, "Сохранение отчета", "Сначала выполните экспертную оценку.")
            return

        dialog = QFileDialog(self, "Сохранение отчета")
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setFileMode(QFileDialog.FileMode.AnyFile)
        dialog.setNameFilter("PDF (*.pdf)")
        dialog.setDefaultSuffix("pdf")
        dialog.setOption(QFileDialog.Option.DontConfirmOverwrite, False)
        dialog.selectFile("Отчет_Эксперт_ИБ.pdf")

        if not dialog.exec():
            return

        path = dialog.selectedFiles()[0]

        if not path.lower().endswith(".pdf"):
            QMessageBox.warning(self, "Сохранение отчета", "Укажите файл с расширением .pdf.")
            return

        try:
            save_report(path, self.result, self.knowledge_base)
        except Exception as error:
            QMessageBox.critical(self, "Ошибка сохранения", str(error))
            return

        self.statusBar().showMessage("Отчет успешно сохранен")
        QMessageBox.information(self, "Сохранение отчета", "PDF-отчет успешно сохранен.")

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #111827; color: #E5E7EB;
                font-family: "Segoe UI"; font-size: 14px;
            }
            QListWidget { background-color: #1F2937; border: none; padding: 10px; outline: none; }
            QListWidget::item { padding: 14px 8px; margin: 3px 0; border-radius: 6px; }
            QListWidget::item:hover { background-color: #374151; }
            QListWidget::item:selected { background-color: #1D4ED8; color: white; }
            QLabel#heading { font-size: 30px; font-weight: bold; }
            QFrame#metric, QFrame#criterionCard {
                background-color: #1F2937; border: 1px solid #374151;
                border-radius: 10px; padding: 12px;
            }
            QFrame#metric QLabel, QFrame#criterionCard QLabel { background-color: transparent; }
            QLabel#metricValue { color: #93C5FD; font-size: 32px; font-weight: bold; }
            QLabel#criterionTitle { font-size: 16px; font-weight: bold; }
            QLabel#weightLabel { color: #93C5FD; font-weight: bold; }
            QLabel#explanation { color: #9CA3AF; font-size: 13px; }
            QPushButton#stateButton { background-color: #111827; color: #E5E7EB; border: 1px solid #4B5563; border-radius: 6px; padding: 8px; font-weight: normal; }
            QPushButton#stateButton:hover { background-color: #374151; }
            QPushButton#stateButton:focus { border-color: #93C5FD; }
            QPushButton#stateButton[state="absent"]:checked { background-color: #991B1B; border-color: #F87171; color: white; }
            QPushButton#stateButton[state="partial"]:checked { background-color: #92400E; border-color: #FBBF24; color: white; }
            QPushButton#stateButton[state="complete"]:checked { background-color: #047857; border-color: #34D399; color: white; }
            QPushButton {
                background-color: #1D4ED8; color: white; border: none;
                border-radius: 6px; padding: 12px; font-weight: bold;
            }
            QPushButton:hover { background-color: #2563EB; }
            QPushButton:focus { border: 1px solid #93C5FD; }
            QPushButton:disabled { background-color: #374151; color: #9CA3AF; }
            QPushButton#secondaryButton { background-color: #374151; }
            QPushButton#secondaryButton:hover { background-color: #4B5563; }
            QProgressBar { background-color: #374151; border: none; border-radius: 4px; }
            QProgressBar::chunk { background-color: #60A5FA; border-radius: 4px; }
            QScrollArea { border: none; }
            QScrollBar:vertical { background-color: #111827; width: 10px; margin: 0; }
            QScrollBar::handle:vertical { background-color: #4B5563; border-radius: 5px; min-height: 30px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QStatusBar { background-color: #1F2937; color: #A7F3D0; }
        """)
        

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Эксперт ИБ")
    try:
        knowledge_base = load_knowledge_base()
    except KnowledgeBaseError as error:
        QMessageBox.critical(None, "Ошибка базы знаний", str(error))
        return 1
    window = MainWindow(knowledge_base)
    window.show()
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())

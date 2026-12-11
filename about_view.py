import sys
from PySide6 import __version__ as pyside_version
from PySide6.QtCore import Qt, qVersion
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QScrollArea

APP_VERSION = "1.0.0"


class AboutView(QWidget):
    def __init__(self, knowledge_base):
        super().__init__()
        self.knowledge_base = knowledge_base
        self.init_ui()

    def create_label(self, text, name=""):
        label = QLabel(str(text))
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setObjectName(name)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return label

    def create_card(self, title, paragraphs):
        card = QFrame()
        card.setObjectName("criterionCard")
        layout = QVBoxLayout(card)
        layout.setSpacing(8)
        layout.addWidget(self.create_label(title, "criterionTitle"))
        for paragraph in paragraphs:
            layout.addWidget(self.create_label(paragraph))
        return card

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(12)
        layout.addWidget(self.create_label("О системе", "heading"))
        layout.addWidget(self.create_label("Сведения об экспертной системе, методе оценки и технологиях разработки."))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 10, 0)
        content_layout.setSpacing(10)

        version = self.knowledge_base["metadata"]["version"]
        content_layout.addWidget(self.create_card("Эксперт ИБ", [
            f"Версия приложения: {APP_VERSION}",
            f"Версия базы знаний: {version}",
            "Экспертная система оценки информационной безопасности компьютерных систем."
        ]))

        content_layout.addWidget(self.create_card("Назначение", [
            "Предварительная оценка уровня защищенности компьютерных систем на основании характеристик реализованных мер информационной безопасности.",
            "Выявление недостатков защиты, формирование экспертных заключений и рекомендаций."
        ]))

        content_layout.addWidget(self.create_card("Метод оценки", [
            "Интегральный показатель рассчитывается как сумма произведений весовых коэффициентов критериев на значения их состояний.",
            "S = Σ(wᵢ × xᵢ)",
            "Сумма весовых коэффициентов составляет 100.",
            "Допустимые значения состояний критериев: 0; 0,5; 1.",
            "При срабатывании критического правила итоговый уровень защищенности устанавливается как низкий."
        ]))

        content_layout.addWidget(self.create_card("Информационная безопасность", [
            "Локальная обработка оценочных данных.",
            "Проверка корректности входных данных и структуры базы знаний.",
            "Ограничение размера загружаемой базы знаний до 5 МиБ.",
            "Атомарное сохранение PDF-отчетов.",
            "Для выполнения экспертной оценки не требуется подключение к интернету."
        ]))

        content_layout.addWidget(self.create_card("Технологии", [
            f"Python: {sys.version.split()[0]}",
            f"PySide6: {pyside_version}",
            f"Qt: {qVersion()}",
            "Графический интерфейс: Qt Widgets.",
            "Формат базы знаний: JSON.",
            "Формат отчетов: PDF."
        ]))

        content_layout.addWidget(self.create_card("Сведения о разработке", [
            "Автор: Loneron.",
            "Год разработки: 2026.",
            "Лицензия: MIT.",
            "Репозиторий: https://github.com/Loneron/Ekspert-IB"
        ]))

        content_layout.addWidget(self.create_card("Ограничения", [
            "Результаты оценки зависят от достоверности предоставленных пользователем данных.",
            "Весовые коэффициенты и пороговые значения определены в рамках авторской модели оценки.",
            "Приложение не выполняет автоматическое сканирование, поиск уязвимостей и тестирование на проникновение.",
            "PDF-отчеты не шифруются средствами приложения.",
            "Результаты оценки не заменяют профессиональный аудит информационной безопасности и не подтверждают соответствие нормативным требованиям."
        ]))

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

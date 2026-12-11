from datetime import datetime
from html import escape
from PySide6.QtCore import QSaveFile, QIODevice, QUrl
from PySide6.QtGui import QPdfWriter, QTextDocument, QPageSize, QFont, QImage, QPainter, QColor

PRIORITIES = {"critical": "Критический", "high": "Высокий", "medium": "Средний"}
STATES = {0: "Не реализовано", 0.5: "Реализовано частично", 1: "Реализовано полностью"}
COLORS = {"critical": "#B91C1C", "high": "#92400E", "medium": "#1D4ED8"}

def text(value):
    return escape(str(value))

def number(value):
    return f"{abs(value) if value == 0 else value:g}"

def create_bar(score, weight):
    """Формирует изображение распределения баллов."""
    width, height = 480, 16
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor("#D85C5C"))
    earned = round(width * max(0, min(1, score / weight)))
    painter = QPainter(image)
    try:
        if earned:
            painter.fillRect(0, 0, earned, height, QColor("#21865B"))
    finally:
        painter.end()
    return image

def build_report(result, knowledge_base):
    """Формирует HTML-представление отчета."""
    rows = [
        ("Интегральный показатель", f"{number(result['score'])} из 100"),
        ("Дефицит защищенности", number(result["deficit"])),
        ("Базовый уровень", result["base_level"]),
        ("Итоговый уровень", result["final_level"]),
        ("Выявленные недостатки", len(result["triggered_rules"])),
        ("Критические правила", len(result["triggered_critical_rules"])),
        ("Рекомендации", len(result["recommendations"]))
    ]
    parts = [
        """<html><head><style>
        body { font-family: 'Times New Roman'; font-size: 12pt; color: #111111; }
        h1 { font-size: 20pt; text-align: center; }
        h2 { font-size: 15pt; margin-top: 18px; }
        h3 { font-size: 12pt; }
        table { border-collapse: collapse; }
        td, th { border: 1px solid #888888; padding: 5px; }
        th { background-color: #EEEEEE; }
        </style></head><body>""",
        "<h1>Эксперт ИБ</h1>",
        "<p align='center'>Отчет по результатам оценки информационной безопасности компьютерной системы</p>",
        f"<p>Дата формирования отчета: {datetime.now():%d.%m.%Y %H:%M:%S}<br>",
        f"Версия базы знаний: {text(knowledge_base['metadata']['version'])}</p>",
        "<h2>1. Результаты экспертной оценки</h2>",
        "<table width='100%'>"
    ]

    for name, value in rows:
        parts.append(f"<tr><td>{text(name)}</td><td>{text(value)}</td></tr>")

    parts.extend(["</table>", f"<p>{text(result['reason'])}</p>"])
    parts.append("<h2>2. Результаты по критериям</h2>")
    parts.append("<table width='100%'><tr><th>Критерий</th><th>Состояние</th><th>Вес</th><th>Баллы</th><th>Дефицит</th></tr>")

    for item in result["criteria"]:
        parts.append(
            f"<tr><td>{text(item['id'])}. {text(item['name'])}</td>"
            f"<td>{STATES[item['value']]}</td><td>{number(item['weight'])}</td>"
            f"<td>{number(item['score'])}</td><td>{number(item['deficit'])}</td></tr>"
        )

    parts.append("</table>")
    parts.append("<h2 style='page-break-before: always;'>3. Распределение показателей защищенности</h2>")
    parts.append("<p>Зеленый цвет - полученные баллы. Красный цвет - дефицит.</p>")

    for index, item in enumerate(result["criteria"]):
        parts.append(
            f"<p>{text(item['id'])}. {text(item['name'])} - "
            f"{number(item['score'])}/{number(item['weight'])}<br>"
            f"<img src='report-bar-{index}' width='480' height='16'></p>"
        )

    parts.append("<h2 style='page-break-before: always;'>4. Сработавшие экспертные правила</h2>")

    sections = [
        ("Критические правила", result["triggered_critical_rules"], "Критические недостатки не выявлены."),
        ("Продукционные правила", result["triggered_rules"], "Недостатки не выявлены.")
    ]

    for title, rules, empty_message in sections:
        parts.append(f"<h3>{title}: {len(rules)}</h3>")
        if not rules:
            parts.append(f"<p>{empty_message}</p>")

        for rule in rules:
            severity = rule["severity"]
            parts.append(
                "<table width='100%' cellspacing='0' cellpadding='5'><tr><td>"
                f"<b>{text(rule['id'])}. {text(rule['name'])}</b><br>"
                f"<span style='color:{COLORS[severity]}'>Серьезность: {PRIORITIES[severity]}</span><br>"
                f"{text(rule['conclusion'])}"
                "</td></tr></table>"
            )

    parts.append("<h2 style='page-break-before: always;'>5. Рекомендации по повышению защищенности</h2>")
    recommendations = result["recommendations"]

    if not recommendations:
        parts.append("<p>Дополнительные рекомендации не сформированы.</p>")

    for item in recommendations:
        priority = item["priority"]
        parts.append(
            "<table width='100%' cellspacing='0' cellpadding='5'><tr><td>"
            f"<b>{text(item['id'])}. {text(item['title'])}</b><br>"
            f"<span style='color:{COLORS[priority]}'>Приоритет: {PRIORITIES[priority]}</span><br>"
            f"{text(item['description'])}"
            "</td></tr></table>"
        )

    parts.append("<h2>6. Ограничения экспертной оценки</h2>")
    parts.append(
        "<p>Результаты основаны на предоставленных пользователем данных "
        "и не заменяют профессиональный аудит информационной безопасности. "
        "Оценка не подтверждает соответствие нормативным требованиям.</p>"
    )
    parts.append("</body></html>")
    return "".join(parts)

def save_report(path, result, knowledge_base):
    """Выполняет атомарное сохранение PDF-отчета."""
    output = QSaveFile(str(path))

    if not output.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError(output.errorString())

    try:
        writer = QPdfWriter(output)
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        writer.setResolution(96)
        writer.setTitle("Отчет экспертной системы Эксперт ИБ")
        writer.setCreator("Эксперт ИБ")

        document = QTextDocument()
        document.setDefaultFont(QFont("Times New Roman", 12))
        document.setHtml(build_report(result, knowledge_base))

        for index, item in enumerate(result["criteria"]):
            image = create_bar(item["score"], item["weight"])
            document.addResource(
                QTextDocument.ResourceType.ImageResource,
                QUrl(f"report-bar-{index}"),
                image
            )

        document.markContentsDirty(0, document.characterCount())
        document.print_(writer)
        del writer

        if not output.commit():
            raise OSError(output.errorString())

    except Exception:
        output.cancelWriting()
        raise

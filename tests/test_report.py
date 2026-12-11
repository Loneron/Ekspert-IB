import pytest
from PySide6.QtWidgets import QApplication
from expert_system import evaluate_system
from report import build_report, save_report

@pytest.fixture(scope="module")
def qt_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app

def test_report_content(knowledge_base, critical_answers):
    result = evaluate_system(critical_answers, knowledge_base)
    content = build_report(result, knowledge_base)
    assert isinstance(content, str)
    assert "Эксперт ИБ" in content
    assert "CR04" in content
    assert "REC24" in content
    assert "85" in content

@pytest.mark.parametrize("value", [0, 0.5, 1])
def test_pdf_creation(qt_app, knowledge_base, full_answers, tmp_path, value):
    answers = {key: value for key in full_answers}
    result = evaluate_system(answers, knowledge_base)
    path = tmp_path / f"report_{value}.pdf"
    save_report(path, result, knowledge_base)
    assert path.is_file()
    assert path.stat().st_size > 0
    assert path.read_bytes().startswith(b"%PDF-")

def test_cyrillic_path(qt_app, knowledge_base, critical_answers, tmp_path):
    directory = tmp_path / "Проверка отчетов"
    directory.mkdir()
    path = directory / "Отчет по оценке защищенности.pdf"
    result = evaluate_system(critical_answers, knowledge_base)
    save_report(path, result, knowledge_base)
    assert path.is_file()
    assert path.read_bytes().startswith(b"%PDF-")

def test_missing_directory(qt_app, knowledge_base, full_answers, tmp_path):
    path = tmp_path / "missing_directory" / "report.pdf"
    result = evaluate_system(full_answers, knowledge_base)
    with pytest.raises(OSError):
        save_report(path, result, knowledge_base)
    assert not path.exists()

def test_report_replacement(qt_app, knowledge_base, full_answers, empty_answers, tmp_path):
    path = tmp_path / "report.pdf"
    first = evaluate_system(full_answers, knowledge_base)
    second = evaluate_system(empty_answers, knowledge_base)
    save_report(path, first, knowledge_base)
    original = path.read_bytes()
    save_report(path, second, knowledge_base)
    updated = path.read_bytes()
    assert updated.startswith(b"%PDF-")
    assert original != updated

def test_html_escaping(knowledge_base, full_answers):
    knowledge_base["criteria"][0]["name"] = "<script>test</script>"
    result = evaluate_system(full_answers, knowledge_base)
    content = build_report(result, knowledge_base)
    assert "<script>test</script>" not in content
    assert "&lt;script&gt;test&lt;/script&gt;" in content

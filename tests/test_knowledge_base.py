import json
import pytest
from expert_system import load_knowledge_base, KnowledgeBaseError

def test_knowledge_base_structure(knowledge_base):
    """Проверка основных разделов базы знаний."""
    expected = {"metadata", "scale", "criteria", "levels", "rules", "critical_rules", "recommendations"}
    assert expected.issubset(knowledge_base)

@pytest.mark.parametrize("section,count", [
    ("criteria", 10),
    ("scale", 3),
    ("levels", 3),
    ("rules", 20),
    ("critical_rules", 5),
    ("recommendations", 25)
])
def test_section_count(knowledge_base, section, count):
    """Проверка количества элементов разделов."""
    assert len(knowledge_base[section]) == count

def test_weights_sum(knowledge_base):
    """Проверка суммы весовых коэффициентов."""
    assert sum(item["weight"] for item in knowledge_base["criteria"]) == 100

@pytest.mark.parametrize("section", ["criteria", "rules", "critical_rules", "recommendations"])
def test_unique_ids(knowledge_base, section):
    """Проверка уникальности идентификаторов."""
    ids = [item["id"] for item in knowledge_base[section]]
    assert len(ids) == len(set(ids))

def test_recommendation_links(knowledge_base):
    """Проверка связей правил с рекомендациями."""
    ids = {item["id"] for item in knowledge_base["recommendations"]}
    rules = knowledge_base["rules"] + knowledge_base["critical_rules"]
    assert all(rule["recommendation_id"] in ids for rule in rules)

def test_missing_file(tmp_path):
    """Обработка отсутствующего файла."""
    with pytest.raises(KnowledgeBaseError):
        load_knowledge_base(tmp_path / "missing.json")

@pytest.mark.parametrize("content", [
    "",
    '{"metadata":',
    "{}",
    "[]",
    '{"metadata": {}, "metadata": {}}',
    '{"value": NaN}',
    '{"value": Infinity}'
])
def test_invalid_json(tmp_path, content):
    """Обработка некорректного содержимого файла."""
    path = tmp_path / "invalid.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(KnowledgeBaseError):
        load_knowledge_base(path)

def test_invalid_weights(knowledge_base, tmp_path):
    """Обработка нарушения суммы весовых коэффициентов."""
    knowledge_base["criteria"][0]["weight"] += 5
    path = tmp_path / "invalid_weights.json"
    path.write_text(json.dumps(knowledge_base, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError):
        load_knowledge_base(path)

def test_invalid_recommendation(knowledge_base, tmp_path):
    """Обработка ссылки на несуществующую рекомендацию."""
    knowledge_base["rules"][0]["recommendation_id"] = "REC999"
    path = tmp_path / "invalid_recommendation.json"
    path.write_text(json.dumps(knowledge_base, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError):
        load_knowledge_base(path)
def test_oversized_knowledge_base(tmp_path):
    from expert_system import MAX_KNOWLEDGE_BASE_SIZE

    path = tmp_path / "oversized.json"
    path.write_bytes(b" " * (MAX_KNOWLEDGE_BASE_SIZE + 1))

    with pytest.raises(KnowledgeBaseError, match="Размер файла базы знаний"):
        load_knowledge_base(path)
import pytest
from expert_system import calculate_score, determine_base_level, determine_level, apply_rules, InputDataError

@pytest.mark.parametrize("value,expected", [(0, 0), (0.5, 50), (1, 100)])
def test_uniform_score(knowledge_base, full_answers, value, expected):
    answers = {key: value for key in full_answers}
    assert calculate_score(answers, knowledge_base) == pytest.approx(expected)

@pytest.mark.parametrize("criterion,weight", [
    ("K01", 15), ("K02", 10), ("K03", 15),
    ("K04", 10), ("K05", 10), ("K06", 10),
    ("K07", 10), ("K08", 5), ("K09", 5), ("K10", 10)
])
def test_criterion_weight(knowledge_base, full_answers, criterion, weight):
    full_answers[criterion] = 0
    assert calculate_score(full_answers, knowledge_base) == pytest.approx(100 - weight)

def test_mixed_score(knowledge_base):
    values = [1, 1, 0.5, 1, 0, 1, 0.5, 0, 0.5, 1]
    answers = {f"K{index:02d}": value for index, value in enumerate(values, 1)}
    assert calculate_score(answers, knowledge_base) == pytest.approx(70)

@pytest.mark.parametrize("score,expected", [
    (0, "low"),
    (47.5, "low"),
    (49.99, "low"),
    (50, "medium"),
    (70, "medium"),
    (77.5, "medium"),
    (79.99, "medium"),
    (80, "high"),
    (85, "high"),
    (100, "high")
])
def test_level_boundaries(knowledge_base, score, expected):
    assert determine_base_level(score, knowledge_base) == expected

def test_critical_override(knowledge_base, critical_answers):
    score = calculate_score(critical_answers, knowledge_base)
    _, critical = apply_rules(critical_answers, knowledge_base)
    base, final = determine_level(score, critical, knowledge_base)
    assert score == pytest.approx(85)
    assert base == "high"
    assert final == "low"

def test_no_override(knowledge_base, full_answers):
    score = calculate_score(full_answers, knowledge_base)
    _, critical = apply_rules(full_answers, knowledge_base)
    base, final = determine_level(score, critical, knowledge_base)
    assert base == final == "high"

def test_invalid_score_input(knowledge_base):
    with pytest.raises(InputDataError):
        calculate_score({}, knowledge_base)

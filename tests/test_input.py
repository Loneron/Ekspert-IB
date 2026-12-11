import pytest
from expert_system import validate_input, InputDataError

@pytest.mark.parametrize("value", [0, 0.5, 1])
def test_valid_values(knowledge_base, full_answers, value):
    """Проверка допустимых значений."""
    full_answers["K01"] = value
    validate_input(full_answers, knowledge_base)

@pytest.mark.parametrize("value", [-1, 2, 0.25, 0.75, "1", None, True, False, float("nan"), float("inf"), [], {}])
def test_invalid_values(knowledge_base, full_answers, value):
    """Проверка недопустимых значений."""
    full_answers["K01"] = value
    with pytest.raises(InputDataError):
        validate_input(full_answers, knowledge_base)

def test_missing_criterion(knowledge_base, full_answers):
    """Проверка отсутствующего критерия."""
    del full_answers["K01"]
    with pytest.raises(InputDataError):
        validate_input(full_answers, knowledge_base)

def test_unknown_criterion(knowledge_base, full_answers):
    """Проверка неизвестного критерия."""
    full_answers["K99"] = 1
    with pytest.raises(InputDataError):
        validate_input(full_answers, knowledge_base)

def test_empty_input(knowledge_base):
    """Проверка пустого набора входных данных."""
    with pytest.raises(InputDataError):
        validate_input({}, knowledge_base)

@pytest.mark.parametrize("answers", [None, [], "invalid", 100])
def test_invalid_input_type(knowledge_base, answers):
    """Проверка некорректного типа входных данных."""
    with pytest.raises(InputDataError):
        validate_input(answers, knowledge_base)

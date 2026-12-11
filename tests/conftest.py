import pytest
from expert_system import load_knowledge_base

@pytest.fixture
def knowledge_base():
    """Загрузка базы знаний для тестирования."""
    return load_knowledge_base()

@pytest.fixture
def full_answers(knowledge_base):
    """Все меры защиты реализованы полностью."""
    return {criterion["id"]: 1 for criterion in knowledge_base["criteria"]}

@pytest.fixture
def partial_answers(knowledge_base):
    """Все меры защиты реализованы частично."""
    return {criterion["id"]: 0.5 for criterion in knowledge_base["criteria"]}

@pytest.fixture
def empty_answers(knowledge_base):
    """Все меры защиты отсутствуют."""
    return {criterion["id"]: 0 for criterion in knowledge_base["criteria"]}

@pytest.fixture
def critical_answers(full_answers):
    """Сценарий критического недостатка контроля доступа."""
    full_answers["K06"] = 0
    full_answers["K09"] = 0
    return full_answers

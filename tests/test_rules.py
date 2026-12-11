import pytest
from expert_system import apply_rules, InputDataError

def test_full_protection(knowledge_base, full_answers):
    rules, critical = apply_rules(full_answers, knowledge_base)
    assert len(rules) == 0
    assert len(critical) == 0

def test_partial_protection(knowledge_base, partial_answers):
    rules, critical = apply_rules(partial_answers, knowledge_base)
    assert len(rules) == 10
    assert len(critical) == 0
    assert all(rule["severity"] == "medium" for rule in rules)

def test_no_protection(knowledge_base, empty_answers):
    rules, critical = apply_rules(empty_answers, knowledge_base)
    assert len(rules) == 10
    assert len(critical) == 5
    assert all(rule["severity"] == "high" for rule in rules)
    assert all(rule["severity"] == "critical" for rule in critical)

@pytest.mark.parametrize("index", range(1, 11))
@pytest.mark.parametrize("value", [0, 0.5])
def test_individual_rule(knowledge_base, full_answers, index, value):
    criterion = f"K{index:02d}"
    expected = f"R{2 * index - (1 if value == 0 else 0):02d}"
    full_answers[criterion] = value
    rules, critical = apply_rules(full_answers, knowledge_base)
    assert [rule["id"] for rule in rules] == [expected]
    assert len(critical) == 0

@pytest.mark.parametrize("first,second,expected", [
    ("K01", "K10", "CR01"),
    ("K02", "K03", "CR02"),
    ("K04", "K05", "CR03"),
    ("K06", "K09", "CR04"),
    ("K02", "K07", "CR05")
])
def test_critical_rule(knowledge_base, full_answers, first, second, expected):
    full_answers[first] = 0
    full_answers[second] = 0
    rules, critical = apply_rules(full_answers, knowledge_base)
    assert len(rules) == 2
    assert [rule["id"] for rule in critical] == [expected]
    assert critical[0]["override_level"] == "low"

def test_multiple_critical_rules(knowledge_base, full_answers):
    for criterion in ("K01", "K10", "K06", "K09"):
        full_answers[criterion] = 0
    rules, critical = apply_rules(full_answers, knowledge_base)
    assert len(rules) == 4
    assert {rule["id"] for rule in critical} == {"CR01", "CR04"}

def test_incomplete_critical_condition(knowledge_base, full_answers):
    full_answers["K06"] = 0
    full_answers["K09"] = 0.5
    rules, critical = apply_rules(full_answers, knowledge_base)
    assert len(rules) == 2
    assert len(critical) == 0

def test_invalid_rule_input(knowledge_base):
    with pytest.raises(InputDataError):
        apply_rules({}, knowledge_base)

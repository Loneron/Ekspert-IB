import pytest
from itertools import product
from expert_system import evaluate_system, InputDataError

@pytest.mark.parametrize("value,score,level,rules,critical,recommendations", [
    (0, 0, "Низкий", 10, 5, 15),
    (0.5, 50, "Средний", 10, 0, 10),
    (1, 100, "Высокий", 0, 0, 0)
])
def test_uniform_evaluation(knowledge_base, full_answers, value, score, level, rules, critical, recommendations):
    answers = {key: value for key in full_answers}
    result = evaluate_system(answers, knowledge_base)
    assert result["score"] == pytest.approx(score)
    assert result["deficit"] == pytest.approx(100 - score)
    assert result["final_level"] == level
    assert len(result["triggered_rules"]) == rules
    assert len(result["triggered_critical_rules"]) == critical
    assert len(result["recommendations"]) == recommendations

def test_critical_evaluation(knowledge_base, critical_answers):
    result = evaluate_system(critical_answers, knowledge_base)
    assert result["score"] == pytest.approx(85)
    assert result["deficit"] == pytest.approx(15)
    assert result["base_level"] == "Высокий"
    assert result["final_level"] == "Низкий"
    assert len(result["triggered_rules"]) == 2
    assert len(result["triggered_critical_rules"]) == 1
    assert result["triggered_critical_rules"][0]["id"] == "CR04"
    assert len(result["recommendations"]) == 3

def test_criterion_explanations(knowledge_base, full_answers):
    full_answers["K01"] = 0.5
    result = evaluate_system(full_answers, knowledge_base)
    criterion = next(item for item in result["criteria"] if item["id"] == "K01")
    assert criterion["value"] == 0.5
    assert criterion["weight"] == 15
    assert criterion["score"] == pytest.approx(7.5)
    assert criterion["deficit"] == pytest.approx(7.5)
    assert criterion["description"].strip()

def test_score_consistency(knowledge_base, critical_answers):
    result = evaluate_system(critical_answers, knowledge_base)
    assert len(result["criteria"]) == 10
    assert sum(item["score"] for item in result["criteria"]) == pytest.approx(result["score"])
    assert sum(item["deficit"] for item in result["criteria"]) == pytest.approx(result["deficit"])
    assert result["score"] + result["deficit"] == pytest.approx(100)

def test_reproducibility(knowledge_base, critical_answers):
    first = evaluate_system(critical_answers, knowledge_base)
    second = evaluate_system(critical_answers, knowledge_base)
    assert first == second

def test_input_unchanged(knowledge_base, critical_answers):
    original = critical_answers.copy()
    evaluate_system(critical_answers, knowledge_base)
    assert critical_answers == original

def test_invalid_evaluation(knowledge_base):
    with pytest.raises(InputDataError):
        evaluate_system({}, knowledge_base)

def test_negative_zero(knowledge_base, full_answers):
    full_answers["K01"] = -0.0
    result = evaluate_system(full_answers, knowledge_base)
    assert result["score"] == pytest.approx(85)
    assert result["triggered_rules"][0]["id"] == "R01"

def test_exhaustive_evaluation(knowledge_base):
    weights = [15, 10, 15, 10, 10, 10, 10, 5, 5, 10]
    ids = [f"K{index:02d}" for index in range(1, 11)]
    critical_pairs = [(0, 9), (1, 2), (3, 4), (5, 8), (1, 6)]
    distribution = {"Низкий": 0, "Средний": 0, "Высокий": 0}
    count = 0

    for values in product((0, 0.5, 1), repeat=10):
        answers = dict(zip(ids, values))
        expected_score = sum(weight * value for weight, value in zip(weights, values))
        expected_base = "Низкий" if expected_score < 50 else "Средний" if expected_score < 80 else "Высокий"

        expected_critical = [
            f"CR{index:02d}" for index, (first, second) in enumerate(critical_pairs, 1)
            if values[first] == 0 and values[second] == 0
        ]

        expected_final = "Низкий" if expected_critical else expected_base

        expected_rules = [
            f"R{2 * index - (1 if value == 0 else 0):02d}"
            for index, value in enumerate(values, 1) if value != 1
        ]

        expected_recommendations = [
            f"REC{20 + int(rule[2:]):02d}" for rule in expected_critical
        ]

        expected_recommendations += [
            f"REC{rule[1:]}" for rule in expected_rules if int(rule[1:]) % 2 == 1
        ]

        expected_recommendations += [
            f"REC{rule[1:]}" for rule in expected_rules if int(rule[1:]) % 2 == 0
        ]

        result = evaluate_system(answers, knowledge_base)

        assert result["score"] == expected_score, answers
        assert result["deficit"] == 100 - expected_score, answers
        assert result["base_level"] == expected_base, answers
        assert result["final_level"] == expected_final, answers
        assert [rule["id"] for rule in result["triggered_rules"]] == expected_rules, answers
        assert [rule["id"] for rule in result["triggered_critical_rules"]] == expected_critical, answers
        assert [item["id"] for item in result["recommendations"]] == expected_recommendations, answers

        distribution[result["final_level"]] += 1
        count += 1

    assert count == 59049
    assert distribution == {"Низкий": 34498, "Средний": 23643, "Высокий": 908}

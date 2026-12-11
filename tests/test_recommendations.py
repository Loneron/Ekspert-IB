import pytest
from expert_system import generate_recommendations, InputDataError

def test_no_recommendations(knowledge_base, full_answers):
    assert generate_recommendations(full_answers, knowledge_base) == []

def test_partial_recommendations(knowledge_base, partial_answers):
    recommendations = generate_recommendations(partial_answers, knowledge_base)
    assert len(recommendations) == 10
    assert all(item["priority"] == "medium" for item in recommendations)
    assert [item["id"] for item in recommendations] == [f"REC{index:02d}" for index in range(2, 21, 2)]

def test_all_deficiencies(knowledge_base, empty_answers):
    recommendations = generate_recommendations(empty_answers, knowledge_base)
    expected = [f"REC{index:02d}" for index in range(21, 26)]
    expected += [f"REC{index:02d}" for index in range(1, 20, 2)]
    assert len(recommendations) == 15
    assert [item["id"] for item in recommendations] == expected

def test_critical_recommendations(knowledge_base, critical_answers):
    recommendations = generate_recommendations(critical_answers, knowledge_base)
    assert [item["id"] for item in recommendations] == ["REC24", "REC11", "REC17"]
    assert recommendations[0]["priority"] == "critical"

@pytest.mark.parametrize("index", range(1, 11))
@pytest.mark.parametrize("value", [0, 0.5])
def test_individual_recommendation(knowledge_base, full_answers, index, value):
    full_answers[f"K{index:02d}"] = value
    expected = f"REC{2 * index - (1 if value == 0 else 0):02d}"
    recommendations = generate_recommendations(full_answers, knowledge_base)
    assert [item["id"] for item in recommendations] == [expected]

def test_priority_order(knowledge_base, critical_answers):
    critical_answers["K03"] = 0.5
    recommendations = generate_recommendations(critical_answers, knowledge_base)
    priorities = {"critical": 3, "high": 2, "medium": 1}
    values = [priorities[item["priority"]] for item in recommendations]
    assert values == sorted(values, reverse=True)

def test_unique_recommendations(knowledge_base, empty_answers):
    recommendations = generate_recommendations(empty_answers, knowledge_base)
    ids = [item["id"] for item in recommendations]
    assert len(ids) == len(set(ids))

def test_recommendation_content(knowledge_base, empty_answers):
    recommendations = generate_recommendations(empty_answers, knowledge_base)
    for item in recommendations:
        assert item["title"].strip()
        assert item["description"].strip()
        assert item["priority"] in ("critical", "high", "medium")

def test_invalid_recommendation_input(knowledge_base):
    with pytest.raises(InputDataError):
        generate_recommendations({}, knowledge_base)

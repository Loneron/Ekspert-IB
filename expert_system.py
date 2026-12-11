import json
from pathlib import Path
from typing import Any

DEFAULT_KNOWLEDGE_BASE_PATH = Path(__file__).resolve().parent / "knowledge_base.json"
MAX_KNOWLEDGE_BASE_SIZE = 5 * 1024 * 1024

REQUIRED_SECTIONS = {
    "metadata": dict,
    "scale": list,
    "criteria": list,
    "levels": list,
    "rules": list,
    "critical_rules": list,
    "recommendations": list,
}

SCALE_VALUES = (0, 0.5, 1)
LEVEL_IDS = ("low", "medium", "high")
PRIORITIES = ("critical", "high", "medium")


class KnowledgeBaseError(Exception):
    """Ошибка загрузки или проверки базы знаний."""


def require(condition: bool, message: str) -> None:
    """Формирует исключение при нарушении условия."""
    if not condition:
        raise KnowledgeBaseError(message)


def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Запрещает повторяющиеся ключи JSON."""
    result = {}
    for key, value in pairs:
        require(key not in result, f"Повторяющийся ключ JSON: {key}")
        result[key] = value
    return result


def reject_invalid_constant(value: str) -> None:
    """Запрещает недопустимые числовые константы."""
    raise KnowledgeBaseError(f"Недопустимая числовая константа: {value}")


def validate_text(value: Any, field: str) -> None:
    """Проверяет непустое текстовое значение."""
    require(
        isinstance(value, str) and bool(value.strip()),
        f"Некорректное текстовое поле: {field}",
    )


def validate_text_fields(data: dict, prefix: str, *fields: str) -> None:
    """Проверяет группу обязательных текстовых полей."""
    for field in fields:
        validate_text(data.get(field), f"{prefix}.{field}")


def is_number(value: Any) -> bool:
    """Проверяет числовой тип, исключая логические значения."""
    return type(value) in (int, float)


def register_unique(value: Any, values: set, message: str) -> None:
    """Проверяет уникальность и регистрирует значение."""
    require(value not in values, message)
    values.add(value)


def validate_knowledge_base_structure(knowledge_base: Any) -> None:
    """Проверяет основную структуру базы знаний."""
    require(isinstance(knowledge_base, dict),
            "Корневой элемент базы знаний должен быть объектом JSON.")

    for section, expected_type in REQUIRED_SECTIONS.items():
        require(section in knowledge_base,
                f"Отсутствует обязательный раздел: {section}")
        require(isinstance(knowledge_base[section], expected_type),
                f"Некорректный тип раздела: {section}")
        require(bool(knowledge_base[section]),
                f"Раздел базы знаний пуст: {section}")


def validate_metadata(metadata: dict[str, Any]) -> None:
    """Проверяет метаданные базы знаний."""
    validate_text_fields(metadata, "metadata", "name", "version",
                         "description", "language")
    require(metadata["language"] == "ru",
            "Язык базы знаний должен быть русским.")


def validate_scale(scale: list[Any]) -> None:
    """Проверяет шкалу оценки критериев."""
    values = []
    for item in scale:
        require(isinstance(item, dict), "Некорректный элемент шкалы оценки.")
        value = item.get("value")
        require(is_number(value) and value in SCALE_VALUES,
                f"Недопустимое значение шкалы: {value}")
        validate_text(item.get("label"), "scale.label")
        values.append(value)

    require(sorted(values) == list(SCALE_VALUES),
            "Шкала должна содержать значения 0, 0.5 и 1.")


def validate_criteria(criteria: list[Any]) -> None:
    """Проверяет критерии, условия и весовые коэффициенты."""
    criterion_ids = set()
    total_weight = 0

    for criterion in criteria:
        require(isinstance(criterion, dict),
                "Некорректный элемент списка критериев.")
        criterion_id = criterion.get("id")
        validate_text(criterion_id, "criteria.id")
        register_unique(criterion_id, criterion_ids,
                        f"Повторяющийся критерий: {criterion_id}")
        validate_text_fields(criterion, criterion_id, "name", "description")

        weight = criterion.get("weight")
        require(is_number(weight) and 0 < weight <= 100,
                f"Некорректный вес критерия: {criterion_id}")
        total_weight += weight

        conditions = criterion.get("conditions")
        require(isinstance(conditions, dict),
                f"Некорректные условия: {criterion_id}")
        require(set(conditions) == {"0", "0.5", "1"},
                f"Неполный набор условий: {criterion_id}")

        for value, description in conditions.items():
            validate_text(description, f"{criterion_id}.conditions.{value}")

    require(abs(total_weight - 100) <= 1e-9,
            "Сумма весовых коэффициентов должна равняться 100.")


def validate_levels(levels: list[Any]) -> None:
    """Проверяет уровни и диапазоны защищенности."""
    level_ids = set()

    for level in levels:
        require(isinstance(level, dict),
                "Некорректный элемент списка уровней.")
        level_id = level.get("id")
        validate_text(level_id, "levels.id")
        require(level_id in LEVEL_IDS, f"Неизвестный уровень: {level_id}")
        register_unique(level_id, level_ids,
                        f"Повторяющийся уровень: {level_id}")
        validate_text(level.get("name"), f"{level_id}.name")

        minimum = level.get("min_score")
        maximum = level.get("max_score")

        require(is_number(minimum) and is_number(maximum),
                f"Некорректный тип границ: {level_id}")
        require(0 <= minimum < maximum <= 100,
                f"Некорректный диапазон: {level_id}")
        require(type(level.get("max_inclusive")) is bool,
                f"Некорректный параметр max_inclusive: {level_id}")

    require(level_ids == set(LEVEL_IDS),
            "Неполный набор уровней защищенности.")

    ordered = sorted(levels, key=lambda level: level["min_score"])
    require(tuple(level["id"] for level in ordered) == LEVEL_IDS,
            "Нарушен порядок уровней защищенности.")
    require(ordered[0]["min_score"] == 0,
            "Шкала защищенности должна начинаться с 0.")
    require(ordered[-1]["max_score"] == 100,
            "Шкала защищенности должна завершаться на 100.")

    for current, following in zip(ordered, ordered[1:]):
        require(current["max_score"] == following["min_score"],
                "Обнаружен разрыв или пересечение диапазонов.")
        require(not current["max_inclusive"],
                "Верхняя граница промежуточного диапазона не должна включаться.")

    require(ordered[-1]["max_inclusive"],
            "Последний диапазон должен включать 100 баллов.")


def validate_condition(condition: Any, criterion_ids: set[str],
                       rule_id: str) -> None:
    """Проверяет отдельное условие экспертного правила."""
    require(isinstance(condition, dict),
            f"Некорректное условие правила: {rule_id}")

    criterion_id = condition.get("criterion_id")
    validate_text(criterion_id, f"{rule_id}.criterion_id")
    require(criterion_id in criterion_ids,
            f"Неизвестный критерий в правиле {rule_id}: {criterion_id}")
    require(condition.get("operator") == "eq",
            f"Недопустимый оператор правила: {rule_id}")

    value = condition.get("value")
    require(is_number(value) and value in SCALE_VALUES,
            f"Недопустимое значение условия: {rule_id}")


def validate_rule_fields(rule: Any, rule_ids: set[str]) -> str:
    """Проверяет общие поля экспертного правила."""
    require(isinstance(rule, dict), "Некорректный элемент списка правил.")
    rule_id = rule.get("id")
    validate_text(rule_id, "rules.id")
    register_unique(rule_id, rule_ids,
                    f"Повторяющийся идентификатор правила: {rule_id}")
    validate_text_fields(rule, rule_id, "name", "conclusion", "recommendation_id")
    return rule_id


def validate_rules(rules: list[Any], critical_rules: list[Any],
                   criteria: list[Any]) -> None:
    """Проверяет обычные и критические экспертные правила."""
    criterion_ids = {criterion["id"] for criterion in criteria}
    rule_ids = set()
    ordinary_conditions = set()
    critical_conditions = set()

    for rule in rules:
        rule_id = validate_rule_fields(rule, rule_ids)
        condition = rule.get("condition")
        validate_condition(condition, criterion_ids, rule_id)
        value = condition["value"]

        require(value in (0, 0.5),
                f"Недопустимое условие обычного правила: {rule_id}")
        expected_severity = "high" if value == 0 else "medium"
        require(rule.get("severity") == expected_severity,
                f"Некорректная серьезность правила: {rule_id}")

        key = (condition["criterion_id"], value)
        register_unique(key, ordinary_conditions,
                        f"Повторяющееся условие правила: {rule_id}")

    expected = {(cid, value) for cid in criterion_ids for value in (0, 0.5)}
    require(ordinary_conditions == expected,
            "Неполный набор обычных экспертных правил.")

    for rule in critical_rules:
        rule_id = validate_rule_fields(rule, rule_ids)

        require(rule.get("severity") == "critical",
                f"Некорректная серьезность критического правила: {rule_id}")
        require(rule.get("logic") == "all",
                f"Недопустимая логическая операция: {rule_id}")
        require(rule.get("override_level") == "low",
                f"Некорректный итоговый уровень: {rule_id}")

        conditions = rule.get("conditions")
        require(isinstance(conditions, list) and len(conditions) == 2,
                f"Критическое правило должно содержать два условия: {rule_id}")

        used_criteria = set()
        for condition in conditions:
            validate_condition(condition, criterion_ids, rule_id)
            require(condition["value"] == 0,
                    f"Недопустимое значение критического условия: {rule_id}")
            register_unique(condition["criterion_id"], used_criteria,
                            f"Повторяющийся критерий в критическом правиле: {rule_id}")

        register_unique(frozenset(used_criteria), critical_conditions,
                        f"Повторяющееся критическое условие: {rule_id}")


def validate_recommendations(recommendations: list[Any], rules: list[Any],
                             critical_rules: list[Any]) -> None:
    """Проверяет рекомендации и их связи с правилами."""
    recommendation_index = {}

    for recommendation in recommendations:
        require(isinstance(recommendation, dict),
                "Некорректный элемент списка рекомендаций.")

        rec_id = recommendation.get("id")
        validate_text(rec_id, "recommendations.id")
        require(rec_id not in recommendation_index,
                f"Повторяющаяся рекомендация: {rec_id}")
        validate_text_fields(recommendation, rec_id, "title", "description", "priority")
        require(recommendation["priority"] in PRIORITIES,
                f"Недопустимый приоритет рекомендации: {rec_id}")
        recommendation_index[rec_id] = recommendation

    used_recommendations = set()

    for rule in rules + critical_rules:
        rule_id = rule["id"]
        rec_id = rule["recommendation_id"]

        require(rec_id in recommendation_index,
                f"Рекомендация для правила {rule_id} не найдена: {rec_id}")
        require(rec_id not in used_recommendations,
                f"Рекомендация используется несколькими правилами: {rec_id}")
        require(recommendation_index[rec_id]["priority"] == rule["severity"],
                f"Приоритет рекомендации не соответствует серьезности правила: {rule_id}")

        used_recommendations.add(rec_id)

    unused = set(recommendation_index) - used_recommendations
    require(not unused,
            f"Обнаружены неиспользуемые рекомендации: {', '.join(sorted(unused))}")

def load_knowledge_base(
    path: str | Path = DEFAULT_KNOWLEDGE_BASE_PATH,
) -> dict[str, Any]:
    """Загружает и проверяет базу знаний."""
    file_path = Path(path)

    try:
        with file_path.open("rb") as file:
            content = file.read(MAX_KNOWLEDGE_BASE_SIZE + 1)
            require(len(content) <= MAX_KNOWLEDGE_BASE_SIZE,
                    "Размер файла базы знаний превышает допустимые 5 МиБ.")
            kb = json.loads(content.decode("utf-8"), object_pairs_hook=reject_duplicate_keys,
                            parse_constant=reject_invalid_constant)
    except FileNotFoundError as error:
        raise KnowledgeBaseError(f"Файл базы знаний не найден: {file_path}") from error
    except json.JSONDecodeError as error:
        raise KnowledgeBaseError(f"Некорректный формат JSON: {error}") from error
    except UnicodeError as error:
        raise KnowledgeBaseError("Некорректная кодировка файла базы знаний.") from error
    except OSError as error:
        raise KnowledgeBaseError(f"Не удалось прочитать базу знаний: {error}") from error

    validate_knowledge_base_structure(kb)
    validate_metadata(kb["metadata"])
    validate_scale(kb["scale"])
    validate_criteria(kb["criteria"])
    validate_levels(kb["levels"])
    validate_rules(kb["rules"], kb["critical_rules"], kb["criteria"])
    validate_recommendations(kb["recommendations"], kb["rules"], kb["critical_rules"])
    return kb

class InputDataError(Exception):
    """Ошибка входных данных пользователя."""

def validate_input(answers: Any, kb: dict[str, Any]) -> None:
    """Проверяет полноту и корректность входных данных."""
    if not isinstance(answers, dict):
        raise InputDataError("Входные данные должны быть словарем.")

    expected = {criterion["id"] for criterion in kb["criteria"]}
    actual = set(answers)
    missing = expected - actual
    unknown = actual - expected

    if missing:
        raise InputDataError(f"Отсутствуют критерии: {', '.join(sorted(missing))}")

    if unknown:
        identifiers = ", ".join(sorted(map(repr, unknown)))
        raise InputDataError(f"Неизвестные критерии: {identifiers}")

    for criterion_id, value in answers.items():
        if not is_number(value) or value not in SCALE_VALUES:
            raise InputDataError(f"Недопустимое значение критерия {criterion_id}: {value}")

def check_condition(condition: dict[str, Any], answers: dict[str, float]) -> bool:
    """Проверяет выполнение условия экспертного правила."""
    return answers[condition["criterion_id"]] == condition["value"]

def apply_rules(answers: dict[str, float], kb: dict[str, Any]) -> tuple[list, list]:
    """Определяет сработавшие обычные и критические правила."""
    validate_input(answers, kb)
    triggered_rules = []
    triggered_critical = []

    for rule in kb["rules"]:
        if check_condition(rule["condition"], answers):
            triggered_rules.append(rule)

    for rule in kb["critical_rules"]:
        if all(check_condition(c, answers) for c in rule["conditions"]):
            triggered_critical.append(rule)

    return triggered_rules, triggered_critical

def calculate_score(answers: dict[str, float], kb: dict[str, Any]) -> float:
    """Рассчитывает интегральный показатель защищенности."""
    validate_input(answers, kb)
    score = sum(c["weight"] * answers[c["id"]] for c in kb["criteria"])
    return min(100.0, max(0.0, float(score)))

def determine_base_level(score: float, kb: dict[str, Any]) -> str:
    """Определяет базовый уровень защищенности."""
    if not is_number(score) or not 0 <= score <= 100:
        raise InputDataError(f"Недопустимый показатель защищенности: {score}")

    for level in kb["levels"]:
        minimum, maximum = level["min_score"], level["max_score"]
        if minimum <= score < maximum or (level["max_inclusive"] and score == maximum):
            return level["id"]

    raise KnowledgeBaseError("Не найден соответствующий уровень защищенности.")

def determine_level(score: float, critical_rules: list, kb: dict[str, Any]) -> tuple[str, str]:
    """Определяет базовый и итоговый уровни защищенности."""
    base_level = determine_base_level(score, kb)
    final_level = critical_rules[0]["override_level"] if critical_rules else base_level
    return base_level, final_level

def explain_criteria(answers: dict[str, float], kb: dict[str, Any]) -> list[dict[str, Any]]:
    """Формирует подробные результаты оценки критериев."""
    validate_input(answers, kb)
    results = []

    for c in kb["criteria"]:
        value = answers[c["id"]]
        score = c["weight"] * value
        results.append({
            "id": c["id"],
            "name": c["name"],
            "weight": c["weight"],
            "value": value,
            "score": score,
            "deficit": c["weight"] - score,
            "description": c["conditions"][f"{abs(value):g}"],
        })

    return results

def generate_explanations(answers: dict[str, float], kb: dict[str, Any], triggered: tuple[list, list] | None = None) -> dict[str, Any]:
    """Формирует объяснения результатов экспертной оценки."""
    score = calculate_score(answers, kb)
    rules, critical = triggered if triggered is not None else apply_rules(answers, kb)
    base, final = determine_level(score, critical, kb)
    names = {level["id"]: level["name"] for level in kb["levels"]}

    if base != final:
        reason = "Уровень защищенности снижен из-за срабатывания критических правил."
    elif critical:
        reason = "Выявлены критические недостатки. Уровень защищенности остается низким."
    else:
        reason = "Уровень защищенности определен по интегральному показателю."

    return {
        "score": score,
        "deficit": 100 - score,
        "base_level": names[base],
        "final_level": names[final],
        "reason": reason,
        "criteria": explain_criteria(answers, kb),
        "conclusions": [r["conclusion"] for r in rules],
        "critical_conclusions": [r["conclusion"] for r in critical],
    }

def generate_recommendations(answers: dict[str, float], kb: dict[str, Any], triggered: tuple[list, list] | None = None) -> list[dict[str, Any]]:
    """Формирует рекомендации по повышению защищенности."""
    rules, critical = triggered if triggered is not None else apply_rules(answers, kb)
    recommendations = {r["id"]: r for r in kb["recommendations"]}
    priorities = {"critical": 3, "high": 2, "medium": 1}

    ids = {r["recommendation_id"] for r in rules + critical}
    results = [recommendations[rid] for rid in ids]

    return sorted(results, key=lambda r: (-priorities[r["priority"]], r["id"]))

def evaluate_system(answers: dict[str, float], kb: dict[str, Any]) -> dict[str, Any]:
    """Выполняет комплексную оценку защищенности компьютерной системы."""
    triggered = apply_rules(answers, kb)
    result = generate_explanations(answers, kb, triggered)

    result["triggered_rules"], result["triggered_critical_rules"] = triggered
    result["recommendations"] = generate_recommendations(answers, kb, triggered)

    return result
"""Skill normalization behavior and manually labeled evaluation sample."""

from backend.services.skill_extractor import extract_skills


def names(text: str) -> list[str]:
    return [skill.name for skill in extract_skills(text)]


def test_aliases_normalize_to_canonical_skills() -> None:
    skills = extract_skills("JS, Postgres, PostgreSQL, and Postgre")
    assert [skill.name for skill in skills] == ["JavaScript", "PostgreSQL"]


def test_duplicate_mentions_and_case_differences_deduplicate() -> None:
    skills = extract_skills("PYTHON, Python and python; javascript and JS")
    assert [skill.name for skill in skills] == ["Python", "JavaScript"]
    assert skills[0].evidence == ["PYTHON, Python and python; javascript and JS"]


def test_categories_and_evidence_are_returned() -> None:
    skills = extract_skills("Used Docker. Collaborated with strong teamwork.")
    by_name = {skill.name: skill for skill in skills}
    assert by_name["Docker"].category == "tools"
    assert by_name["Docker"].evidence == ["Used Docker."]
    assert by_name["Teamwork"].category == "soft_skills"
    assert by_name["Teamwork"].evidence == ["Collaborated with strong teamwork."]


def test_missing_and_misleading_substring_matches_are_ignored() -> None:
    assert names("No listed skills here") == []
    assert names("JavaScriptian, pythonista, toolkit and notpython are unrelated words.") == []


def test_short_ambiguous_aliases_require_uppercase() -> None:
    assert names("we plan to go to the event and it will be fun") == []
    assert "C" not in names("I can see the results")
    assert names("Experience with C and Machine Learning (ML)") == ["C", "Machine Learning"]


def test_manual_labeled_set_precision_recall_f1() -> None:
    """Small fixed evaluation slice; labels reflect the resume's intended skills."""
    labeled = [
        ("Skills: JS, js; Postgres and PostgreSQL; PYTHON.", {"JavaScript", "PostgreSQL", "Python"}),
        ("Experience with JavaScript, Java and Node.js.", {"JavaScript", "Java", "Node.js"}),
        (
            "Built APIs with FastAPI and PostgreSQL; used GitHub and Docker.",
            {"FastAPI", "PostgreSQL", "GitHub", "Docker"},
        ),
        ("Strong communication, teamwork and leadership.", {"Communication", "Teamwork", "Leadership"}),
        # The phrase occurs but negates demonstrated competence: dictionary matching cannot infer this.
        ("A communication concern was noted; no teamwork observed.", set()),
        # SAP is intentionally absent from this small dictionary.
        ("Experience: SAP Basis administration.", {"SAP"}),
    ]
    true_positive = false_positive = false_negative = 0
    for text, expected in labeled:
        predicted = set(names(text))
        true_positive += len(predicted & expected)
        false_positive += len(predicted - expected)
        false_negative += len(expected - predicted)

    precision = true_positive / (true_positive + false_positive)
    recall = true_positive / (true_positive + false_negative)
    f1 = 2 * precision * recall / (precision + recall)
    assert (true_positive, false_positive, false_negative) == (13, 2, 1)
    assert round(precision, 3) == 0.867
    assert round(recall, 3) == 0.929
    assert round(f1, 3) == 0.897

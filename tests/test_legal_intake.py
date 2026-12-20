from datetime import date

from src.legal_intake import MatterIntake, decide_follow_up


def test_missing_signed_document_requires_follow_up() -> None:
    matter = MatterIntake("MAT-1042", "Northstar Labs", False, date(2026, 10, 28), "signed copy absent")
    decision = decide_follow_up(matter, date(2026, 10, 23))
    assert decision.follow_up is True
    assert decision.reason == "signed document is missing"


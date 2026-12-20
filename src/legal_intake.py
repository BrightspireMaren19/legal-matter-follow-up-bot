from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    client_name: str
    signed_document_received: bool
    delivery_deadline: date
    notes: str


@dataclass(frozen=True)
class FollowUpDecision:
    matter_id: str
    follow_up: bool
    reason: str
    deadline: date


def decide_follow_up(matter: MatterIntake, today: date) -> FollowUpDecision:
    days_remaining = (matter.delivery_deadline - today).days
    missing_document = not matter.signed_document_received
    deadline_near = 0 <= days_remaining <= 7
    follow_up = missing_document or deadline_near

    if missing_document:
        reason = "signed document is missing"
    elif deadline_near:
        reason = f"delivery deadline is in {days_remaining} days"
    else:
        reason = "no follow-up is due"

    return FollowUpDecision(
        matter_id=matter.matter_id,
        follow_up=follow_up,
        reason=reason,
        deadline=matter.delivery_deadline,
    )


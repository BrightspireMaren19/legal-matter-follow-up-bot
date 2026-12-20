import json
from datetime import date

from legal_intake import MatterIntake, decide_follow_up
from infrai_client import InfraiClient


def main() -> None:
    matter = MatterIntake(
        matter_id="MAT-1042",
        client_name="Northstar Labs",
        signed_document_received=False,
        delivery_deadline=date(2026, 10, 28),
        notes="Counterparty signed copy is still absent from the matter folder.",
    )
    decision = decide_follow_up(matter, date(2026, 10, 23))
    client = InfraiClient()
    question = f"{matter.client_name} {matter.notes} Deadline {matter.delivery_deadline.isoformat()}"
    embedding = client.embed(question)
    client.ensure_collection(len(embedding))
    client.upsert([{"id": "delivery-guidance", "values": embedding, "metadata": {"text": "Request the signed copy and record delivery before the stated deadline."}}])
    matches = client.query(embedding)
    snippets = [item.get("metadata", {}).get("text", "") for item in matches]
    ranked = client.rerank(question, snippets) if snippets else []
    answer = client.answer(question, ranked or [decision.reason])
    print(json.dumps({"matter_id": decision.matter_id, "follow_up": decision.follow_up, "reason": decision.reason, "answer": answer}, indent=2))


if __name__ == "__main__":
    main()


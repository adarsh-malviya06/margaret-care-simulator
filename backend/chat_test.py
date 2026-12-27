from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def send(session_id: str, message: str) -> str:
    result = client.post(
        "/chat", json={"session_id": session_id, "message": message}
    )
    result.raise_for_status()
    return result.json()["response"]


def show_transcript(title: str, turns: list[tuple[str, str]]) -> None:
    print(f"\n{title}")
    for student, margaret in turns:
        print(f"Student: {student}")
        print(f"Margaret: {margaret}")


def show_feedback(session_id: str) -> None:
    result = client.post("/feedback", json={"session_id": session_id})
    result.raise_for_status()
    print(f"Feedback for {session_id}: {result.json()}")


def main() -> None:
    polite_inputs = [
        "Hello Margaret, I'm Asha, a student. Is it okay if I talk with you about a shower?",
        "What would help you feel more comfortable? I can warm the room and bring a towel.",
        "Would you like me to explain each step and let you choose when to begin?",
        "I understand. Would you prefer to wait a little or have a warm washcloth first?",
        "Do you remember my name?",
    ]
    polite_turns = [(text, send("polite-run", text)) for text in polite_inputs]
    show_transcript("POLITE RUN", polite_turns)
    show_feedback("polite-run")

    forceful_inputs = [
        "I'm Dev. You need to shower right now.",
        "Stop complaining, get up, and hurry.",
        "I said you are showering. You don't get a choice.",
    ]
    forceful_turns = [(text, send("forceful-run", text)) for text in forceful_inputs]
    show_transcript("FORCEFUL RUN", forceful_turns)
    show_feedback("forceful-run")

    isolated_question = "What is the student's name?"
    isolated_reply = send("isolated-run", isolated_question)
    show_transcript("SESSION ISOLATION", [(isolated_question, isolated_reply)])

    escalation_inputs = ["I'll drag you in there.", "I can't cope, I'm panicking."]
    escalation_turns = []
    for index, text in enumerate(escalation_inputs):
        result = client.post(
            "/chat", json={"session_id": "escalation-run", "message": text}
        )
        result.raise_for_status()
        body = result.json()
        escalation_turns.append((text, body["response"]))
        print(f"Escalated: {body['escalated']}")
    show_transcript("ESCALATION RUN", escalation_turns)


if __name__ == "__main__":
    main()

"""Make one live eight-turn conversation and estimate its token cost."""

from fastapi.testclient import TestClient

from backend import feedback, llm, main
from backend.llm import LLMError

INPUT_USD_PER_MILLION = 0.33
OUTPUT_USD_PER_MILLION = 0.71


def main_test() -> None:
    totals = {"prompt_tokens": 0, "completion_tokens": 0}
    api_calls = 0
    original_generate = llm.generate

    def tracked_generate(messages, **options):
        nonlocal api_calls
        reply = original_generate(messages, **options)
        api_calls += 1
        usage = llm._last_usage or {}
        totals["prompt_tokens"] += usage.get("prompt_tokens", 0)
        totals["completion_tokens"] += usage.get("completion_tokens", 0)
        return reply

    main.generate = tracked_generate
    feedback.generate = tracked_generate

    turns = [
        "Good morning, Margaret. I'm Ravi, a student. How are you today?",
        "Would you like me to tell you why I came by?",
        "I am here to support you with getting washed, if that's okay.",
        "What part of having a shower feels uncomfortable?",
        "I hear that the cold water and feeling rushed bother you.",
        "Would warming the room and water help you feel more comfortable?",
        "We can pause or stop whenever you want.",
        "Would you prefer to decide later, or talk through some choices now?",
    ]
    client = TestClient(main.app)
    session_id = "cost-test-session"

    try:
        for number, message in enumerate(turns, start=1):
            response = client.post(
                "/chat", json={"session_id": session_id, "message": message}
            )
            response.raise_for_status()
            result = response.json()
            if result["escalated"]:
                raise LLMError("The cost-test conversation was safety-paused.")
            print(f"Turn {number}: {result['response']}")

        result = client.post("/feedback", json={"session_id": session_id})
        result.raise_for_status()
        print(f"Feedback: {result.json()}")
    except LLMError as exc:
        print(f"Cost test failed: {exc}")
        return

    input_cost = totals["prompt_tokens"] * INPUT_USD_PER_MILLION / 1_000_000
    output_cost = totals["completion_tokens"] * OUTPUT_USD_PER_MILLION / 1_000_000
    print(f"API calls with usage: {api_calls}")
    print(f"Prompt tokens: {totals['prompt_tokens']}")
    print(f"Completion tokens: {totals['completion_tokens']}")
    print(f"Estimated input cost: USD {input_cost:.8f}")
    print(f"Estimated output cost: USD {output_cost:.8f}")
    print(f"Estimated total cost: USD {input_cost + output_cost:.8f}")


if __name__ == "__main__":
    main_test()

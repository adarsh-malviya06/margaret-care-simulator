from backend import llm


def main() -> None:
    try:
        reply = llm.generate([{"role": "user", "content": "Say hello in one short sentence."}])
    except llm.LLMError as exc:
        print(f"Smoke test failed: {exc}")
        return

    print(f"Reply: {reply}")
    print(f"Token usage: {llm._last_usage or 'not reported'}")


if __name__ == "__main__":
    main()

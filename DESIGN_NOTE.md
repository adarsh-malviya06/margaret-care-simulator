# Design note: Margaret Care Conversation Simulator

## Objective

Give healthcare students a low-friction place to practise respectful communication with Margaret, a fictional older resident who is reluctant to shower. Students can type or use browser speech input, then review feedback about communication, consent, dignity, and empathy.

## Architecture and choices

FastAPI serves the JSON chat and feedback endpoints and mounts the static frontend at `/app/`, keeping browser requests same-origin. Vanilla HTML, CSS, and JavaScript keep the interface small and make its browser speech and accessibility behavior easy to inspect. Chat and feedback use Groq's `openai/gpt-oss-120b` by default; it produces Margaret's conversational replies and structured feedback. The model can be changed with `GROQ_MODEL`. The browser Web Speech API supplies speech recognition and speech synthesis without a separate audio service in this backend.

## Safety design

The backend checks student messages against a short set of regular expressions for physical threats or force, severe insults, and signs of distress or self-harm. A match stores the turn, returns a pause message, and pauses that session so later messages do not call the model. Feedback receives transcript roles labelled as student or Margaret, assesses only student lines, validates its JSON with Pydantic, and drops evidence items whose quote does not occur in a student line.

## Limitations

Sessions and pause state exist only in process memory and disappear when the server restarts. The model sees only the most recent 40 stored messages on each chat request. Regex safety checks can miss harmful language or misfire on harmless language. The API has no authentication. Browser speech support varies; Chrome's Web Speech recognition sends audio to Google's speech service. Groq availability and model responses depend on external service access. This simulator is for practice and does not replace trainer supervision.

## Cost estimate

`backend/cost_test.py` totals reported prompt and completion tokens for one eight-message session plus feedback, then estimates cost at USD 0.33 per 1 million input tokens and USD 0.71 per 1 million output tokens.

Measured figures (run `python -m backend.cost_test` with a working Groq key):

- Prompt tokens: **[fill with measured figure]**
- Completion tokens: **[fill with measured figure]**
- Estimated total: **USD [fill with measured figure]**

## Future improvements

- Store sessions in a durable database and add session expiry.
- Add authentication and operational access controls before deployment.
- Improve safety coverage with reviewed test cases and a human escalation workflow.
- Add browser compatibility checks and a clear privacy notice for speech recognition.
- Add repeatable automated tests for API validation, feedback evidence, and safety edge cases.

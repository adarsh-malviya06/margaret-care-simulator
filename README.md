# Margaret Care Conversation Simulator

A voice-enabled training simulator for healthcare students to practise respectful conversations with Margaret, a fictional 82-year-old care-home resident who is reluctant to shower. The simulator uses a Groq language model for Margaret's replies and session feedback.

## Features

- Same-origin FastAPI API and web app at `/app/`.
- Chat sessions remember the full conversation in server memory; each model request receives the system prompt, the latest 40 stored messages, and the new message.
- Safety phrase checks pause a session and direct the student to a trainer or supervisor.
- End-of-session feedback rates communication, consent, dignity, and empathy, with evidence quotes checked against student messages.
- Optional browser speech input and spoken replies. Text chat remains available when speech input is unsupported or denied.

## Setup in Windows PowerShell

Clone the repository, then run these commands from the project folder:

```powershell
git clone <repository-url>
cd margaret-care-simulator
py -3.14 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
notepad .env
```

Put these lines in `.env`, replacing the first value with your Groq API key:

```dotenv
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

`GROQ_MODEL` is optional; the backend uses `openai/gpt-oss-120b` when it is unset. Keep `.env` private; it is listed in `.gitignore`.

## Run

From the project root, start the server without reload:

```powershell
python -m uvicorn backend.main:app
```

Open <http://127.0.0.1:8000/app/>. The API status is at `/`, and `/health` reports whether a Groq key is configured without making a model request.

## Checks and live scripts

Run the dependency check:

```powershell
python -m pip check
```

These scripts make live Groq requests and need a working key and network connection:

```powershell
python -m backend.smoke_test
python -m backend.chat_test
python -m backend.cost_test
```

`smoke_test` requests one short reply. `chat_test` runs polite, forceful, isolated, escalation, and feedback scenarios. `cost_test` runs eight chat turns and feedback, then estimates token cost using the rates in that script. There is no separate automated test suite in the repository.

## Project structure

```text
backend/
  main.py          FastAPI routes and static frontend mount
  conversation.py  Margaret's system prompt
  llm.py           Groq client wrapper and token usage
  memory.py        In-memory session histories and pause state
  safety.py        Safety phrase checks
  feedback.py      Feedback prompt, validation, and evidence filtering
  smoke_test.py    One-request Groq check
  chat_test.py     Live conversation scenarios
  cost_test.py     Live eight-turn token and cost estimate
frontend/
  index.html       Chat interface
  style.css        Responsive warm-neutral styling
  script.js        Chat, feedback, speech recognition, and speech output
requirements.txt   Python dependencies
```

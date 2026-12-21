# AI résumé assistant

Ask a question about a candidate and get a streamed answer grounded in a configured PDF. A recruiter can ask about a project, then follow up about the tools used in it.

[**Open the assistant**](https://aipowered-resume-platform-1.onrender.com/) · [Portfolio integration](https://hrshvrdhn26.github.io/) · [API](backend/main.py)

[![Ask AI in the portfolio, with example recruiter questions](assistant.jpg)](https://hrshvrdhn26.github.io/)

*The portfolio uses this service and displays its own current profile notes separately.*

## Request flow

```mermaid
flowchart TD
  A[PDF] --> B[Extract text with pypdf]
  B --> C[Groq extraction and Pydantic validation]
  D[Question and conversation ID] --> E[FastAPI chat endpoint]
  E --> F[Groq question router]
  F -->|Factual| G[Structured profile]
  C --> G
  F -->|Detailed or follow-up| H[Text and profile]
  C --> H
  B --> H
  G --> I[Stream answer]
  H --> I
  F -->|Unrelated| J[Scope message]
```

The [backend](backend/portfolio.py) extracts the PDF during startup. For each request, a smaller model identifies the question type. The answer model uses structured fields for short factual questions and the full text for detailed questions. The conversation ID connects follow-ups in server memory.

## Run locally

1. Create a Python virtual environment. In `backend/.env`, set `GROQ_API_KEY` without committing the file.
2. Check the PDF selected by `RESUME_PATH` in [portfolio.py](backend/portfolio.py). Use only material you have permission to send to Groq. Startup makes a model request.
3. Start the API from the repository root.

```sh
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Test in the [API docs](http://127.0.0.1:8000/docs) or use a second terminal.

```sh
curl -N http://127.0.0.1:8000/chat -H "Content-Type: application/json" -d '{"question":"Which projects use Python?","conversation_id":"local-demo-01"}'
```

Reuse the ID to ask “What did he build in the first one?” Use a new ID for a separate conversation. The response is streamed plain text. The [web client](frontend/script.js) targets Render by default. Change its chat URL when testing a local server.

## Scope and limitations

- The current API serves one configured résumé. Updating a portfolio download does not replace that file. Restart the service after changing the backend PDF.
- Conversation history is local to a running process. Avoid confidential information in the public demo.
- Verify important claims against the original document. The model can misread a field or return incomplete information.

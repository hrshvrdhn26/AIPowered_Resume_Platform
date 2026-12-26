# AI resume assistant

Ask follow-up questions about a configured resume or check whether it supports specific skills. The skill checker returns a source line for each mention so a reviewer can see the difference between a tools list and practical use.

[Open the assistant](https://aipowered-resume-platform-1.onrender.com/) · [Portfolio](https://hrshvrdhn26.github.io/) · [API](backend/main.py) · [Evaluation cases](backend/cases.csv)

## Try it

- **Check skills: Python, FastAPI, Django** checks these names locally. It works without a model key.
- **JD: We need Python, SQL and Django.** asks Groq to extract explicit technical requirements. The same local checker then looks for supporting lines.
- **Which project used FastAPI?** uses the conversational model. Ask a follow-up in the same chat.

Use the prefixes exactly as shown for the structured checks. The public demo uses one PDF. Do not paste private candidate data or confidential job descriptions.

| Skill | Example from the configured PDF | Label |
|---|---|---|
| Python | Performed data cleaning and feature engineering using Python, Pandas, and NumPy. | Demonstrated |
| FastAPI | Used Qdrant and FastAPI for knowledge retrieval and AI application development. | Demonstrated |
| Django | No explicit mention found | Unverified |

A label describes the text. It does not establish proficiency or determine who should be hired.

## Evaluation

The [offline benchmark](backend/evaluate.py) uses 40 synthetic, manually specified examples. Development uses 24 examples. The separate test split contains 16. Each case asks about one technology. The five labels are demonstrated, listed, learning, negated and unverified.

| Method | Development correct | Test correct | Test precision for demonstrated use | Test recall for demonstrated use |
|---|---:|---:|---:|---:|
| Case-insensitive substring lookup, returning listed or unverified | 3/24 | 4/16 | Undefined | 0/4 |
| Match names and aliases, then check context | 24/24 | 15/16 | 3/3 | 3/4 |

These are offline, rule-based results on small synthetic examples. The baseline cannot predict three of the five labels. This comparison does not measure LLM quality or real hiring accuracy.

**Failure analysis.** In test case 39, “The fraud detection service runs on Flask” describes real use. The rules returned listed because the sentence lacks a recognized action before the skill. The quote was correct, but its interpretation was incomplete. A next experiment would compare deployment wording against near misses such as a plan to migrate, using a fresh test set.

The report includes case IDs for failures, invalid outputs, mean runtime, exact-quote agreement and precision, recall and F1 for demonstrated use. Exact quotation checks copying, not whether the evidence supports the conclusion. An undefined metric is JSON null.

## Run locally

Use Python 3.11 or 3.12. From the repository root, create and activate a virtual environment. Run the following inside it.

```sh
cd backend
python -m pip install -r requirements.txt
python -m unittest -v
python evaluate.py --split dev
python evaluate.py --split test
python -m uvicorn main:app --reload
```

From a second terminal in the repository root, run `python -m http.server 8080 --directory frontend`. Open [the local UI](http://127.0.0.1:8080) or [API docs](http://127.0.0.1:8000/docs). The UI uses the local API on localhost and 127.0.0.1, and the Render backend elsewhere.

```sh
curl http://127.0.0.1:8000/match -H "Content-Type: application/json" -d '{"skills":["Python","FastAPI","Django"]}'
curl -N http://127.0.0.1:8000/chat -H "Content-Type: application/json" -d '{"question":"Check skills: FastAPI, SQL","conversation_id":"local-demo-01"}'
```

### Optional live prompt comparison

Set `GROQ_API_KEY` in a private `backend/.env` or in your shell. Never commit the key. Run these commands inside backend only when you intend to use API quota.

```sh
python evaluate.py --live --split dev
python evaluate.py --live --split test
```

This compares two evidence-classification prompts on the same synthetic cases with the same model at temperature zero. It sends two requests per case, 80 in total for both commands. It does not send the configured PDF during evaluation. Treat these as separate experiments from ordinary chat. No live model score is claimed here.

## Design and limits

- [FastAPI](backend/main.py) serves a status message on GET /, streaming plain text on POST /chat, and JSON evidence on POST /match. The latter accepts up to 20 explicit skills.
- [Evidence matching](backend/evidence.py) uses technology boundaries, a small alias list and context rules. PDF line breaks, ambiguous phrases, conflicting statements and unrecognized aliases can change the result. Line numbers refer to extracted text. The checker favors evidence of practical use when several mentions exist.
- [Chat](backend/portfolio.py) extracts text with pypdf. Groq routes general questions. Factual questions can use a cached Pydantic profile alongside the original text. The chat path uses PDF context directly. There is no vector database in this implementation.
- Ordinary AI questions send résumé context to Groq. The JD command sends its description for skill extraction. Verify generated answers against the PDF. The skill checker has a narrow filter for instruction-like lines and does not guarantee immunity to misleading wording.
- History retains up to four recent turns per conversation and 128 conversations per process. Old entries are removed on access after 30 minutes of inactivity. Restarting clears them. The browser also keeps local chat history. Use unique conversation IDs and public demo data.
- The backend PDF and portfolio download are separate. Restart the backend after replacing its configured source. The portfolio and the assistant should describe the same verified experience.

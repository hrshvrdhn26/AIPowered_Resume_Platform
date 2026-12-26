from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, ConfigDict

from evidence import Finding, Requirements, compare
from portfolio import ask_resume_question, resume_text

app = FastAPI(title="Résumé evidence assistant")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=False,
    allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=8000)
    conversation_id: str = Field(min_length=1, max_length=128)


@app.get("/")
def home():
    return {"message": "Resume AI Backend is running"}


@app.post("/chat")
def chat(request: ChatRequest):
    return StreamingResponse(
        ask_resume_question(request.question, request.conversation_id),
        media_type="text/plain",
    )


@app.post("/match", response_model=list[Finding])
def match(request: Requirements):
    """Check specific skill names against the configured PDF without an LLM call."""
    try:
        text = resume_text()
    except Exception:
        raise HTTPException(status_code=503, detail="Résumé unavailable") from None
    return compare(text, request)

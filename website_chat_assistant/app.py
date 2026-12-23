"""The web server: this is what the chat widget talks to."""

import os
import time
from pathlib import Path
from threading import Lock

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")

from shared.config import load_config  # noqa: E402
from shared.gemini_agent import run_agent  # noqa: E402
from shared.rate_limit import RateLimiter  # noqa: E402

from .prompts import build_system_prompt  # noqa: E402
from .tools import make_tools  # noqa: E402

config = load_config(os.getenv("CLIENT_CONFIG", HERE / "client_config.yaml"))
SYSTEM_PROMPT = build_system_prompt(config)
TOOLS = make_tools(config)

MAX_MESSAGE_CHARS = 1000
MAX_TURNS_PER_CHAT = 30
limiter = RateLimiter(max_requests=int(os.getenv("RATE_LIMIT_PER_5_MIN", "20")), per_seconds=300)

sessions: dict[str, dict] = {}
sessions_lock = Lock()

app = FastAPI(title=f"{config['business']['name']} chat assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.get("allowed_origins", []),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatIn(BaseModel):
    session_id: str = Field(min_length=8, max_length=64)
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)


class ChatOut(BaseModel):
    reply: str


@app.get("/")
def demo_page():
    return FileResponse(HERE / "static" / "demo.html")


@app.get("/widget.js")
def widget_script():
    return FileResponse(HERE / "static" / "widget.js", media_type="application/javascript")


@app.get("/config")
def public_config():
    bot = config.get("assistant", {})
    return {
        "business_name": config["business"]["name"],
        "assistant_name": bot.get("name", "Assistant"),
        "greeting": bot.get("greeting", "Hi! How can I help?"),
        "brand_color": bot.get("brand_color", "#111827"),
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn, request: Request):
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0]
    if not limiter.allow(ip):
        raise HTTPException(429, "You're sending messages too fast. Please wait a minute.")

    with sessions_lock:
        _forget_old_sessions()
        session = sessions.setdefault(body.session_id, {"history": [], "turns": 0, "seen": time.time()})
        session["seen"] = time.time()

    if session["turns"] >= MAX_TURNS_PER_CHAT:
        phone = config["business"].get("phone", "")
        return ChatOut(reply=f"This chat has gotten long! For anything else, please call us at {phone}.")

    user_turn = types.Content(role="user", parts=[types.Part.from_text(text=body.message)])
    history = session["history"] + [user_turn]

    try:
        reply, new_history = run_agent(SYSTEM_PROMPT, history, TOOLS)
    except genai_errors.APIError as e:
        print(f"[chat] Gemini API error ({e.code}): {e.message}")
        if e.code in (401, 403):
            raise HTTPException(503, "The assistant isn't set up yet. Please try again later.")
        if e.code == 429:
            raise HTTPException(503, "The assistant is busy right now. Please try again in a moment.")
        raise HTTPException(503, "Something went wrong. Please try again.")

    session["history"] = new_history
    session["turns"] += 1
    return ChatOut(reply=reply)


def _forget_old_sessions(max_age_seconds: int = 2 * 60 * 60) -> None:
    cutoff = time.time() - max_age_seconds
    for sid in [sid for sid, s in sessions.items() if s["seen"] < cutoff]:
        del sessions[sid]
